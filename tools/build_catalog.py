#!/usr/bin/env python3
"""Build the published STAC tree under catalog/ from state/ alone.

Inputs (all tracked in git):

* state/upstream.json: the Zenodo records and files at the last sync
  (written by tools/fetch.py --manifest-only or tools/sync.py);
* state/items/<item>.json: one per converted NetCDF (tools/convert.py);
* state/overviews/<collection>.json: each collection's overview COG;
* state/queries.json: the results of the documented recipes
  (tools/run_queries.py), printed in the docs so they never drift by hand.

Outputs: catalog.json, each collection.json, the year or decade subcatalogs,
item JSON, styles, README.md and AGENTS.md at every level, and each
collection's items.parquet (stac-geoparquet, not tracked). With --link-data
the converted COGs under GHAP_DATA are symlinked into the tree so that
tools/publish.py uploads them and rashid can read them.

    python tools/build_catalog.py
    python tools/build_catalog.py --link-data
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import urljoin

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs  # noqa: E402
import make_change  # noqa: E402
import ghap  # noqa: E402

COG = "image/tiff; application=geotiff; profile=cloud-optimized"
NETCDF = "application/x-netcdf"
PORTOLAN_EXT = "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json"
EXT = {
    "file": "https://stac-extensions.github.io/file/v2.1.0/schema.json",
    "proj": "https://stac-extensions.github.io/projection/v2.0.0/schema.json",
    "raster": "https://stac-extensions.github.io/raster/v2.0.0/schema.json",
    "render": "https://stac-extensions.github.io/render/v2.0.0/schema.json",
    "class": "https://stac-extensions.github.io/classification/v2.0.0/schema.json",
    "sci": "https://stac-extensions.github.io/scientific/v1.0.0/schema.json",
    "item_assets": "https://stac-extensions.github.io/item-assets/v1.0.0/schema.json",
}
LICENSE_LINK = {"rel": "license", "href": "https://creativecommons.org/licenses/by/4.0/",
                "type": "text/html",
                "title": "Creative Commons Attribution 4.0 International (CC BY 4.0)"}
PAPER_DOI = "10.1038/s41467-023-43862-3"
PAPER_URL = f"https://doi.org/{PAPER_DOI}"
# doi.org and nature.com answer automated link checks with 503; the cite-as
# links point at the open-access PubMed Central copy of the same article.
PAPER_OPEN = "https://pmc.ncbi.nlm.nih.gov/articles/PMC10724144/"
CITATION = ("Wei, J., Li, Z., Lyapustin, A., Wang, J., Dubovik, O., Schwartz, J., Sun, L., Li, C., "
            "Liu, S., and Zhu, T. (2023). First close insight into global daily gapless 1 km PM2.5 "
            "pollution, variability, and health impact. Nature Communications 14, 8349. "
            f"{PAPER_URL}")
PRODUCT_PAGE = "https://weijing-rs.github.io/product.html"
BROWSER = "https://browser.portolan-sdi.org/#/external/"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


# ---------------------------------------------------------------- helpers

def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n")


def public_url(rel: str) -> str:
    return f"{ghap.PUBLIC_BASE}/{rel}"


def nav_links(rel_json: str) -> list[dict]:
    """The four navigation links for an object published at rel_json."""
    return [
        {"rel": "alternate", "href": BROWSER + public_url(rel_json).removeprefix("https://"),
         "type": "text/html", "title": "Open in the Portolan data browser"},
        {"rel": "vcs", "href": ghap.REPO, "type": "text/html", "title": "Source repository"},
        {"rel": "issues", "href": f"{ghap.REPO}/issues", "type": "text/html",
         "title": "Report a problem with this mirror"},
        {"rel": "about", "href": ghap.HUMAN_BASE, "type": "text/html",
         "title": "Hosting page on Source Cooperative"},
    ]


def multihash_md5(hex_md5: str) -> str:
    return "d50110" + hex_md5


def period(st: dict) -> tuple[str, str, str]:
    """(start, end, label) of an item's averaging period, in UTC."""
    y, m = st["year"], st["month"]
    if m is None:
        return f"{y}-01-01T00:00:00Z", f"{y}-12-31T23:59:59Z", str(y)
    import calendar
    last = calendar.monthrange(y, m)[1]
    return (f"{y}-{m:02d}-01T00:00:00Z", f"{y}-{m:02d}-{last:02d}T23:59:59Z",
            f"{MONTHS[m - 1]} {y}")


def to_ug(raw: float) -> float:
    return round(raw * ghap.SCALE, 1)


def classes_json() -> list[dict]:
    out = []
    for _, value, label, colour in ghap.CLASSES:
        out.append({"value": value, "name": ghap.CLASS_NAMES[value],
                    "title": label.split(": ", 1)[0], "description": label,
                    "color_hint": colour.lstrip("#").upper()})
    return out


def colormap() -> dict:
    return {str(v): [*ghap.rgb(c), 255] for _, v, _, c in ghap.CLASSES}


def load_states() -> tuple[dict, list[dict], dict, dict]:
    up = json.loads((ghap.STATE / "upstream.json").read_text())
    items = [json.loads(p.read_text()) for p in sorted((ghap.STATE / "items").glob("*.json"))]
    items.sort(key=lambda s: (s["product"], s["year"], s["month"] or 0))
    ovs = {p.stem: json.loads(p.read_text()) for p in (ghap.STATE / "overviews").glob("*.json")}
    qp = ghap.STATE / "queries.json"
    queries = json.loads(qp.read_text()) if qp.exists() else {}
    return up, items, ovs, queries


def record_of(up: dict, st: dict) -> dict:
    """The Zenodo record (main or per-year) an item's NetCDF comes from: the
    record id and DOI are the item state's own (tools/sync.py keeps them
    current); title and timestamps come from upstream.json."""
    r = _record_meta(up, st)
    return {**r, "record": st["source"]["record"], "doi": st["source"]["doi"]}


def _record_meta(up: dict, st: dict) -> dict:
    if st["product"] == "Y1K":
        return up["main"]
    r = up["year_records"][str(st["year"])]
    return {**r, "record": r["latest"]}


def zenodo_record_url(record: str) -> str:
    return f"https://zenodo.org/records/{record}"


def updated_of(up: dict, records: list[dict]) -> str:
    stamps = [r.get("updated") for r in records if r.get("updated")]
    stamp = max(stamps) if stamps else up["main"]["publication_date"] + "T00:00:00+00:00"
    return stamp.split(".")[0].replace("+00:00", "") + "Z"


def bbox_union(states: list[dict]) -> list[float]:
    bs = [s["valid_bbox"] for s in states]
    return [min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs),
            max(b[3] for b in bs)]


def polygon(b: list[float]) -> dict:
    w, s, e, n = b
    return {"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}


def providers() -> list[dict]:
    return [
        {"name": "Jing Wei (Peking University) and co-authors, GlobalHighAirPollutants (GHAP)",
         "roles": ["producer", "licensor"], "url": PRODUCT_PAGE,
         "description": "Wei, Li, Lyapustin, Wang, Dubovik, Schwartz, Sun, Li, Liu and Zhu made "
                        "GlobalHighPM2.5 by machine learning from ground measurements, satellite "
                        "products, reanalysis and model simulations, and publish it on Zenodo "
                        "under CC BY 4.0."},
        {"name": "Portolan Mirrors", "roles": ["host"], "url": ghap.HUMAN_BASE,
         "email": "nissim@radiant.earth",
         "description": "Converts the NetCDF files to COGs and hosts them on Source Cooperative "
                        "with the STAC metadata, concentration-band pictures and documentation."},
    ]


CONTACTS = [{"name": "Portolan Mirrors", "organization": "Portolan Mirrors",
             "roles": ["maintainer"], "emails": [{"value": "nissim@radiant.earth"}]}]


# ---------------------------------------------------------------- items

def build_item(st: dict, up: dict, group_rel: str) -> dict:
    coll = st["collection"]
    start, end, label = period(st)
    rec = record_of(up, st)
    cadence = "annual" if st["product"] == "Y1K" else "monthly"
    stats = st["data"]["stats_raw"]
    d, v = st["data"], st["visual"]
    shares = {k: n / st["valid_pixels"] for k, n in st["class_pixels"].items()}
    aqg_share = round(shares["1"] * 100, 1)
    props = {
        "title": f"PM2.5, {cadence} mean, {label}",
        "description": (
            f"GlobalHighPM2.5 {cadence} mean ground-level PM2.5 for {label} at 0.01 degree "
            f"(about 1 km), from `{st['source']['key']}` in Zenodo record {rec['record']}. "
            f"Land pixels range from {to_ug(stats['minimum'])} to {to_ug(stats['maximum'])} µg/m³ "
            f"(pixel mean {to_ug(stats['mean'])}); {aqg_share}% of land pixels are at or below "
            "5 µg/m³"
            + (" (the WHO 2021 annual AQG level, a reference value)." if cadence == "annual"
               else ".")),
        "datetime": None,
        "start_datetime": start,
        "end_datetime": end,
        "proj:code": "EPSG:4326",
        "proj:shape": d["shape"],
        "proj:transform": d["transform"],
        "gsd": 1113,
        "ghap:product": st["product"],
        "ghap:zenodo_record": rec["record"],
        "ghap:pm25_le5_pixel_percent": aqg_share,
        "sci:doi": rec["doi"],
        "renders": {
            "who-class": {
                "title": "PM2.5 concentration bands (WHO 2021 annual reference levels)",
                "assets": ["who-class"],
                "colormap": colormap(),
                "nodata": ghap.CLASS_NODATA,
                "resampling": "nearest",
            },
            "pm25": {
                "title": "PM2.5, 0 to 75 µg/m³ (magma; rescale in stored units 0 to 750)",
                "assets": ["data"],
                "colormap_name": "magma",
                "rescale": [[0, 750]],
                "nodata": ghap.NODATA,
                "resampling": "bilinear",
            },
        },
        "updated": updated_of(up, [rec]),
    }
    item_rel = ghap.item_rel(st["product"], st["year"], st["month"]).as_posix()
    depth = "../../../"
    assets = {
        "data": {
            "href": f"./{ghap.DATA_NAME}", "type": COG, "roles": ["data"],
            "title": f"PM2.5 {cadence} mean, {label}, 1 km (COG)",
            "description": (
                "The upstream grid as stored: one uint16 band of PM2.5 in tenths of a µg/m³ "
                f"(multiply by the 0.1 scale), fill value {ghap.NODATA} over sea and Antarctica "
                "as the nodata tag, EPSG:4326, 0.01 degree cells from (-180, 90). DEFLATE with "
                "predictor 2, 512 px tiles, AVERAGE overviews, embedded statistics (in stored "
                "units)."),
            "file:size": d["size"], "file:checksum": d["checksum"],
            "data_type": "uint16", "nodata": ghap.NODATA,
            "raster:spatial_resolution": 1113, "raster:sampling": "area",
            "bands": [{
                "name": "pm25", "description": f"{cadence.capitalize()} mean PM2.5 concentration",
                "data_type": "uint16", "nodata": ghap.NODATA, "unit": ghap.UPSTREAM_UNIT,
                "raster:scale": ghap.SCALE, "raster:offset": ghap.OFFSET,
                "statistics": {"minimum": stats["minimum"], "maximum": stats["maximum"],
                               "mean": stats["mean"], "stddev": stats["stddev"],
                               "valid_percent": stats["valid_percent"]},
            }],
        },
        "who-class": {
            "href": f"./{ghap.VISUAL_NAME}", "type": COG, "roles": ["visual"],
            "title": f"PM2.5 {cadence} mean, {label}, in concentration bands (Web Mercator)",
            "description": (
                "The data grid in eight PM2.5 concentration bands (classes 1 to 8; 0 is no "
                "data), whose edges up to 35 µg/m³ are the WHO 2021 annual-mean reference "
                "levels, given as reference values only, with an embedded palette, "
                "warped by nearest neighbour to the zoom-8 Web Mercator grid (611 m pixels, "
                "finer than the source cells) so maps draw it at full resolution. A picture: "
                "use the data asset for values."),
            "file:size": v["size"], "file:checksum": v["checksum"],
            "proj:code": "EPSG:3857", "proj:shape": v["shape"], "proj:transform": v["transform"],
            "data_type": "uint8", "nodata": ghap.CLASS_NODATA,
            "classification:classes": classes_json(),
        },
        "source": {
            "href": st["source"]["url"], "type": NETCDF, "roles": ["source"],
            "title": f"Upstream NetCDF `{st['source']['key']}` (Zenodo record {rec['record']})",
            "description": "The file this item was converted from, linked in place on Zenodo.",
            "file:size": st["source"]["size"],
            "file:checksum": multihash_md5(st["source"]["md5"]),
        },
    }
    links = [
        {"rel": "root", "href": f"{depth}catalog.json", "type": "application/json",
         "title": docs.ROOT_TITLE},
        {"rel": "parent", "href": "../catalog.json", "type": "application/json"},
        {"rel": "collection", "href": "../../collection.json", "type": "application/json",
         "title": ghap.COLLECTIONS[coll]["title"]},
        {"rel": "self", "href": public_url(f"{item_rel}/{st['id']}.json"),
         "type": "application/geo+json"},
        LICENSE_LINK,
        {"rel": "via", "href": zenodo_record_url(rec["record"]), "type": "text/html",
         "title": f"Zenodo record {rec['record']}: {rec.get('title') or 'GlobalHighPM2.5'}"},
        {"rel": "cite-as", "href": PAPER_OPEN, "type": "text/html",
         "title": f"Wei et al. (2023), Nature Communications 14, 8349, doi:{PAPER_DOI} (PubMed Central copy)"},
    ]
    return {
        "type": "Feature", "stac_version": "1.1.0",
        "stac_extensions": [EXT["file"], EXT["proj"], EXT["raster"], EXT["render"], EXT["class"],
                            EXT["sci"]],
        "id": st["id"], "collection": coll,
        "geometry": polygon(st["valid_bbox"]), "bbox": st["valid_bbox"],
        "properties": props, "links": links, "assets": assets,
    }


# ---------------------------------------------------------------- styles

def style(coll: str, st: dict, ov_rel: str | None, label: str) -> dict:
    """The WHO-class style for one period. With ov_rel (the collection overview,
    made from this period) zooms 0 to OVERVIEW_ZOOM draw the overview; without
    it the item's own picture, which carries its MODE overviews, draws every zoom."""
    item_rel = ghap.item_rel(st["product"], st["year"], st["month"]).as_posix()
    attribution = "Wei et al. (2023), GlobalHighPM2.5, CC BY 4.0"
    full_from = ghap.OVERVIEW_ZOOM + 1
    basemap = {"type": "raster", "tileSize": 256,
               "attribution": "Esri, HERE, Garmin, (c) OpenStreetMap contributors",
               "tiles": ["https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/"
                         "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"]}
    full = {"type": "raster", "tileSize": 256,
            "url": "cog://" + public_url(f"{item_rel}/{ghap.VISUAL_NAME}"),
            "attribution": attribution}
    paint = {"raster-resampling": "nearest", "raster-opacity": 0.85}
    if ov_rel:
        how = (f"Zooms 0 to {ghap.OVERVIEW_ZOOM} draw the collection's 2.4 km overview (made "
               f"from this period); from zoom {full_from} the item's full-resolution class "
               "picture.")
        sources = {"basemap": basemap,
                   "overview": {"type": "raster", "tileSize": 256,
                                "url": "cog://" + public_url(ov_rel),
                                "maxzoom": ghap.OVERVIEW_ZOOM, "attribution": attribution},
                   "full": full}
        layers = [{"id": "basemap", "type": "raster", "source": "basemap"},
                  {"id": "overview", "type": "raster", "source": "overview",
                   "maxzoom": full_from, "paint": paint},
                  {"id": "full", "type": "raster", "source": "full", "minzoom": full_from,
                   "paint": paint}]
    else:
        how = ("Every zoom draws the item's own class picture (its MODE overviews at low "
               "zoom, full resolution when zoomed in).")
        sources = {"basemap": basemap, "full": full}
        layers = [{"id": "basemap", "type": "raster", "source": "basemap"},
                  {"id": "full", "type": "raster", "source": "full", "paint": paint}]
    return {
        "version": 8,
        "name": f"PM2.5 concentration bands, {label}",
        "metadata": {"portolan:description": (
            f"PM2.5 for {label} in eight concentration bands over Esri World Light Gray. The "
            "band edges up to 35 µg/m³ are the WHO 2021 annual-mean reference levels (AQG 5, "
            "interim targets 10, 15, 25, 35), shown as reference values only: a band says how "
            "high the modelled concentration is, not whether a place complies with a guideline"
            f"{'; WHO sets no monthly guideline at all' if st['month'] else ''}. "
            f"{how} Colours come from the COGs' own palettes; no data is transparent. Needs "
            "maplibre-cog-protocol for cog:// sources.")},
        "sources": sources,
        "layers": layers,
    }


def derived(coll: str, states: dict[str, dict]) -> dict | None:
    """state/derived/<coll>.json while every input still matches its item state."""
    return make_change.current(coll, states)


def derived_style(coll: str, d: dict) -> dict:
    attribution = "Wei et al. (2023), GlobalHighPM2.5, CC BY 4.0"
    legend = "; ".join(f"{c['color']} {c['description']} µg/m³" for c in d["classes"])
    return {
        "version": 8,
        "name": f"{d['title']} ({d['note']})",
        "metadata": {"portolan:description": (
            f"{d['title']}: {d['note']}, from the items' pm25.tif averaged onto the "
            f"zoom-{ghap.OVERVIEW_ZOOM} Web Mercator grid (2.4 km), over Esri World Light Gray. "
            f"Classes: {legend}. Made by tools/make_change.py; no data is transparent. Needs "
            "maplibre-cog-protocol for cog:// sources.")},
        "sources": {
            "basemap": {"type": "raster", "tileSize": 256,
                        "attribution": "Esri, HERE, Garmin, (c) OpenStreetMap contributors",
                        "tiles": ["https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/"
                                  "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"]},
            "derived": {"type": "raster", "tileSize": 256,
                        "url": "cog://" + public_url(f"{coll}/{d['name']}.tif"),
                        "maxzoom": ghap.OVERVIEW_ZOOM, "attribution": attribution},
        },
        "layers": [
            {"id": "basemap", "type": "raster", "source": "basemap"},
            {"id": "derived", "type": "raster", "source": "derived",
             "paint": {"raster-resampling": "nearest", "raster-opacity": 0.85}},
        ],
    }


# ---------------------------------------------------------------- build

def write_items_parquet(items: list[tuple[dict, str]], out: Path) -> None:
    import rustac
    absolute = []
    for item, rel_dir in items:
        item = json.loads(json.dumps(item))
        base = f"{ghap.PUBLIC_BASE}/{rel_dir}/"
        for obj in [*item["assets"].values(), *item["links"]]:
            obj["href"] = urljoin(base, obj["href"])
        absolute.append(item)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "items.parquet"
        rustac.write_sync(str(path), absolute)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out)


def link(src: Path, dst: Path) -> None:
    if dst.is_symlink() or dst.exists():
        if dst.is_symlink() and dst.resolve() == src.resolve():
            return
        dst.unlink()
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.symlink_to(src)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--link-data", action="store_true",
                    help="symlink the COGs under GHAP_DATA into the tree (local publish)")
    ap.add_argument("--no-parquet", action="store_true")
    args = ap.parse_args()
    up, states, ovs, queries = load_states()
    base = ghap.CATALOG
    # Item and subcatalog JSON and docs are regenerated from scratch each run.
    for coll in ghap.COLLECTIONS:
        for p in sorted((base / coll).glob("*/catalog.json")):
            for q in p.parent.rglob("*"):
                if q.is_file() and not q.is_symlink() and q.suffix in (".json", ".md"):
                    q.unlink()
        if (base / coll / "styles").exists():
            shutil.rmtree(base / coll / "styles")

    collections = []
    for coll, meta in ghap.COLLECTIONS.items():
        cst = [s for s in states if s["collection"] == coll]
        if not cst:
            continue
        groups: dict[str, list[dict]] = {}
        for s in cst:
            groups.setdefault(ghap.group_of(s["product"], s["year"]), []).append(s)
        records = [record_of(up, s) for s in cst]
        updated = updated_of(up, records)
        cdir = base / coll
        parquet_rows = []
        group_links = []
        for g, gst in sorted(groups.items()):
            gdir = cdir / g
            item_links = []
            for s in gst:
                item = build_item(s, up, f"{coll}/{g}")
                idir = gdir / s["id"]
                dump(idir / f"{s['id']}.json", item)
                parquet_rows.append((item, f"{coll}/{g}/{s['id']}"))
                item_links.append({"rel": "item", "href": f"./{s['id']}/{s['id']}.json",
                                   "type": "application/geo+json",
                                   "title": item["properties"]["title"]})
                if args.link_data:
                    src = ghap.DATA / ghap.item_rel(s["product"], s["year"], s["month"])
                    for name in (ghap.DATA_NAME, ghap.VISUAL_NAME):
                        if (src / name).exists():
                            link(src / name, idir / name)
            gb = bbox_union(gst)
            first, last = period(gst[0]), period(gst[-1])
            sub = {
                "type": "Catalog", "stac_version": "1.1.0", "stac_extensions": [PORTOLAN_EXT],
                "id": f"{coll}-{g}",
                "title": docs.group_title(coll, g, gst),
                "description": docs.group_description(coll, g, gst),
                "updated": updated_of(up, [record_of(up, s) for s in gst]),
                "links": [
                    {"rel": "root", "href": "../../catalog.json", "type": "application/json",
                     "title": docs.ROOT_TITLE},
                    {"rel": "parent", "href": "../collection.json", "type": "application/json",
                     "title": meta["title"]},
                    {"rel": "self", "href": public_url(f"{coll}/{g}/catalog.json"),
                     "type": "application/json"},
                    {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
                     "title": "README"},
                    {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
                     "title": "Agent guide"},
                    *nav_links(f"{coll}/{g}/catalog.json"),
                    *item_links,
                ],
            }
            dump(gdir / "catalog.json", sub)
            write_text(gdir / "README.md", docs.group_readme(coll, g, gst, up))
            write_text(gdir / "AGENTS.md", docs.group_agents(coll, g, gst))
            group_links.append({"rel": "child", "href": f"./{g}/catalog.json",
                                "type": "application/json", "title": sub["title"],
                                "_bbox": gb, "_period": (first[0], last[1])})

        ov = ovs[coll]
        newest = cst[-1]
        oldest = cst[0]
        styles = {}
        who_default = ghap.DEFAULT_VIEW[coll] == "who-class" or not derived(
            coll, {s["id"]: s for s in cst})
        for key, s, role in (("newest", newest, ["style", "default"] if who_default
                              else ["style"]),
                             ("oldest", oldest, ["style"])):
            label = period(s)[2]
            sname = f"who-class-{s['id'].split('-', 2)[2]}"
            st_json = style(coll, s, f"{coll}/overview.tif" if s["id"] == ov["item"] else None,
                            label)
            dump(cdir / "styles" / f"{sname}.json", st_json)
            p = cdir / "styles" / f"{sname}.json"
            styles[f"style-{sname}"] = {
                "href": f"./styles/{sname}.json", "type": "application/vnd.mapbox.style+json",
                "roles": role, "title": st_json["name"] + (" (newest period)" if key == "newest"
                                                           else " (first period)"),
                "description": st_json["metadata"]["portolan:description"],
                "file:size": p.stat().st_size,
                "file:checksum": "1220" + hashlib.sha256(p.read_bytes()).hexdigest(),
            }
        dv = derived(coll, {s["id"]: s for s in cst})
        derived_assets = {}
        if dv:
            sname = dv["name"]
            st_json = derived_style(coll, dv)
            dump(cdir / "styles" / f"{sname}.json", st_json)
            p = cdir / "styles" / f"{sname}.json"
            styles[f"style-{sname}"] = {
                "href": f"./styles/{sname}.json", "type": "application/vnd.mapbox.style+json",
                "roles": ["style"] if who_default else ["style", "default"],
                "title": st_json["name"],
                "description": st_json["metadata"]["portolan:description"],
                "file:size": p.stat().st_size,
                "file:checksum": "1220" + hashlib.sha256(p.read_bytes()).hexdigest(),
            }
            ins = [next(s for s in cst if s["id"] == i["id"]) for i in dv["inputs"]]
            derived_assets[sname] = {
                "href": f"./{sname}.tif", "type": COG, "roles": ["visual"],
                "title": f"{dv['title']}, {dv['note']} (2.4 km)",
                "description": (
                    f"{dv['title']}: {dv['note']}. Each input pm25.tif averaged onto the "
                    f"zoom-{ghap.OVERVIEW_ZOOM} Web Mercator grid (2.4 km), then classed and "
                    "written as 8-bit RGBA in the class colours (alpha 0 where any input has "
                    "no data). Classes: "
                    + "; ".join(f"{c['color']} {c['description']} µg/m³" for c in dv["classes"])
                    + ". A picture, not data: read the items' pm25.tif for values. Inputs: "
                    + ", ".join(i["id"] for i in dv["inputs"]) + "."),
                "file:size": dv["size"], "file:checksum": dv["checksum"],
                "proj:code": "EPSG:3857", "proj:shape": dv["shape"],
                "proj:transform": dv["transform"], "data_type": "uint8",
                "bands": [{"name": n, "data_type": "uint8"} for n in ("red", "green", "blue")]
                + [{"name": "alpha", "data_type": "uint8",
                    "description": "255 where every input has a value, 0 elsewhere"}],
                "start_datetime": period(ins[0])[0], "end_datetime": period(ins[-1])[1],
            }
            if args.link_data and (ghap.DATA / coll / f"{sname}.tif").exists():
                link(ghap.DATA / coll / f"{sname}.tif", cdir / f"{sname}.tif")
        if args.link_data and (ghap.DATA / coll / "overview.tif").exists():
            link(ghap.DATA / coll / "overview.tif", cdir / "overview.tif")
        if not args.no_parquet:
            write_items_parquet(parquet_rows, cdir / "items.parquet")
        pq = cdir / "items.parquet"
        thumb = cdir / "thumbnail.png"
        # The thumbnail's label is recorded when it is drawn (make_overview.py).
        thumb_label = json.loads((ghap.STATE / "thumbnails" / f"{coll}.json").read_text())

        def facts(p: Path) -> dict:
            if not p.exists():
                return {}
            return {"file:size": p.stat().st_size,
                    "file:checksum": "1220" + hashlib.sha256(p.read_bytes()).hexdigest()}
        bbox = bbox_union(cst)
        ov_item = next(s for s in cst if s["id"] == ov["item"])
        ov_label = period(ov_item)[2]
        cjson = {
            "type": "Collection", "stac_version": "1.1.0",
            "stac_extensions": [PORTOLAN_EXT, EXT["item_assets"], EXT["file"], EXT["proj"],
                                EXT["class"], EXT["sci"]],
            "id": coll, "title": meta["title"],
            "description": docs.collection_description(coll, cst),
            "keywords": ["PM2.5", "fine particulate matter", "air pollution", "air quality",
                         "GHAP", "GlobalHighAirPollutants", "WHO air quality guidelines",
                         "exposure", "1 km", "global", meta["cadence"]],
            "license": "CC-BY-4.0",
            "providers": providers(),
            "contacts": CONTACTS,
            "extent": {"spatial": {"bbox": [bbox]},
                       "temporal": {"interval": [[period(oldest)[0], period(newest)[1]]]}},
            "updated": updated,
            "sci:citation": CITATION, "sci:doi": PAPER_DOI,
            "summaries": {"gsd": [1113], "proj:code": ["EPSG:4326"]},
            "item_assets": {
                "data": {"type": COG, "roles": ["data"], "title": "PM2.5, 1 km (uint16 COG)",
                         "data_type": "uint16", "nodata": ghap.NODATA},
                "who-class": {"type": COG, "roles": ["visual"],
                              "title": "PM2.5 concentration bands (paletted COG, EPSG:3857)",
                              "data_type": "uint8", "nodata": ghap.CLASS_NODATA,
                              "classification:classes": classes_json()},
                "source": {"type": NETCDF, "roles": ["source"], "title": "Upstream NetCDF"},
            },
            "links": [
                {"rel": "root", "href": "../catalog.json", "type": "application/json",
                 "title": docs.ROOT_TITLE},
                {"rel": "parent", "href": "../catalog.json", "type": "application/json",
                 "title": docs.ROOT_TITLE},
                {"rel": "self", "href": public_url(f"{coll}/collection.json"),
                 "type": "application/json"},
                {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
                 "title": "Collection README"},
                {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
                 "title": "Collection agent guide"},
                LICENSE_LINK,
                *[{"rel": "via", "href": zenodo_record_url(r), "type": "text/html",
                   "title": f"Zenodo record {r}"} for r in sorted({x["record"] for x in records})],
                {"rel": "cite-as", "href": PAPER_OPEN, "type": "text/html",
                 "title": f"Wei et al. (2023), Nature Communications 14, 8349, doi:{PAPER_DOI} (PubMed Central copy)"},
                {"rel": "related", "href": PRODUCT_PAGE, "type": "text/html",
                 "title": "The GHAP products page (all pollutants)"},
                *nav_links(f"{coll}/collection.json"),
                *[{k: v for k, v in g.items() if not k.startswith("_")} for g in group_links],
            ],
            "assets": {
                "items": {"href": "./items.parquet", "type": "application/vnd.apache.parquet",
                          "roles": ["collection-mirror"], "title": "Item index (stac-geoparquet)",
                          "description": f"Every item of this collection, one row per "
                                         f"{'year' if meta['cadence'] == 'yearly' else 'month'}, "
                                         "with absolute asset hrefs.",
                          **facts(pq)},
                "overview": {
                    "href": "./overview.tif", "type": COG, "roles": ["overview", "visual"],
                    "title": f"Concentration-band overview, {ov_label} (newest period), 2.4 km",
                    "description": (f"The {ov_label} class picture on the zoom-{ghap.OVERVIEW_ZOOM} "
                                    "Web Mercator grid (2.4 km), MODE resampling, as 8-bit RGBA "
                                    "in the class colours (alpha 0 where there is no data). For "
                                    "the whole-world view; items carry full resolution."),
                    "file:size": ov["size"], "file:checksum": ov["checksum"],
                    "proj:code": "EPSG:3857", "proj:shape": ov["shape"],
                    "proj:transform": ov["transform"], "data_type": "uint8",
                    "bands": [{"name": n, "data_type": "uint8"} for n in ("red", "green", "blue")]
                    + [{"name": "alpha", "data_type": "uint8",
                        "description": "255 where PM2.5 has a value, 0 elsewhere"}],
                    "start_datetime": period(ov_item)[0], "end_datetime": period(ov_item)[1],
                },
                **derived_assets,
                "thumbnail": {"href": "./thumbnail.png", "type": "image/png",
                              "roles": ["thumbnail"],
                              "title": thumb_label["title"],
                              "description": thumb_label["description"],
                              **facts(thumb)},
                **styles,
            },
        }
        dump(cdir / "collection.json", cjson)
        write_text(cdir / "README.md", docs.collection_readme(coll, cst, groups, up, queries, dv))
        write_text(cdir / "AGENTS.md", docs.collection_agents(coll, cst, groups, up, queries))
        collections.append((coll, cjson, cst))

    all_records = [record_of(up, s) for s in states]
    root = {
        "type": "Catalog", "stac_version": "1.1.0", "stac_extensions": [PORTOLAN_EXT],
        "id": "ghap-pm25", "title": docs.ROOT_TITLE,
        "description": docs.root_description(states),
        "updated": updated_of(up, all_records),
        "ghap:zenodo_main_record": up["main"]["record"],
        "links": [
            {"rel": "root", "href": "./catalog.json", "type": "application/json",
             "title": docs.ROOT_TITLE},
            {"rel": "self", "href": public_url("catalog.json"), "type": "application/json"},
            {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
             "title": "Catalog README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
             "title": "Catalog agent guide"},
            LICENSE_LINK,
            {"rel": "via", "href": zenodo_record_url(up["main"]["record"]), "type": "text/html",
             "title": f"Zenodo record {up['main']['record']}: GlobalHighPM2.5 (yearly files and "
                      "links to each year's record)"},
            {"rel": "cite-as", "href": PAPER_OPEN, "type": "text/html",
             "title": f"Wei et al. (2023), Nature Communications 14, 8349, doi:{PAPER_DOI} (PubMed Central copy)"},
            {"rel": "related", "href": PRODUCT_PAGE, "type": "text/html",
             "title": "The GHAP products page (all pollutants)"},
            *[{"rel": "child", "href": f"./{c}/collection.json", "type": "application/json",
               "title": cj["title"]} for c, cj, _ in collections],
            *nav_links("catalog.json"),
            {"rel": "icon", "href": "./_assets/icon.png", "type": "image/png",
             "title": "Catalog icon (the eight concentration-band colours; not a publisher logo)"},
        ],
    }
    dump(base / "catalog.json", root)
    write_text(base / "README.md", docs.root_readme(collections, up, queries))
    write_text(base / "AGENTS.md", docs.root_agents(collections, up, queries))
    print(f"built {len(states)} items in {len(collections)} collections")
    return 0


if __name__ == "__main__":
    sys.exit(main())
