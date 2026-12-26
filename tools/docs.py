"""Prose for every README.md and AGENTS.md, generated from state/.

Every number printed here is computed from the item states or from the
recipe outputs in state/queries.json; nothing is typed by hand. Facts about
the dataset quote the Zenodo record (21975240) or the paper.
"""
from __future__ import annotations

import ghap
import recipes

ROOT_TITLE = "GlobalHighPM2.5 (GHAP): 1 km ground-level PM2.5 over global land"
ZENODO_MAIN = "https://zenodo.org/records/21975240"
# The open-access PubMed Central copy: doi.org and nature.com answer automated
# link checks with 503. The DOI is 10.1038/s41467-023-43862-3.
PAPER = "https://pmc.ncbi.nlm.nih.gov/articles/PMC10724144/"
PRODUCT_PAGE = "https://weijing-rs.github.io/product.html"
CODE_ZIP = "https://zenodo.org/records/21975240/files/nc2geotiff_codes.zip"
BROWSER = "https://browser.portolan-sdi.org/#/external/"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
CADENCE = {"pm25-yearly": "annual", "pm25-monthly": "monthly"}


def lossless(states: list[dict]) -> str:
    """The measured lossless claim for these items, from state/lossless.json."""
    import json
    path = ghap.STATE / "lossless.json"
    done = json.loads(path.read_text()) if path.exists() else {}
    got = [done[s["id"]] for s in states if s["id"] in done
           and done[s["id"]]["source_md5"] == s["source"]["md5"]
           and done[s["id"]].get("data_checksum") == s["data"]["checksum"]]
    equal = sum(1 for v in got if v["equal"])
    return (f"`tools/verify_lossless.py` compared every pixel of {len(got)} of these "
            f"{len(states)} data COGs with their NetCDF; {equal} are identical.")


def browser(rel_json: str) -> str:
    return BROWSER + f"{ghap.PUBLIC_BASE}/{rel_json}".removeprefix("https://")


def nav(rel_json: str) -> str:
    return (f"[Open in data browser]({browser(rel_json)}) · [Source repository]({ghap.REPO}) · "
            f"[Report a problem]({ghap.REPO}/issues) · [Hosting repository]({ghap.HUMAN_BASE})")


def label(st: dict) -> str:
    return str(st["year"]) if st["month"] is None else f"{MONTHS[st['month'] - 1]} {st['year']}"


def span(states: list[dict]) -> str:
    return f"{label(states[0])} to {label(states[-1])}"


def years(states: list[dict]) -> str:
    ys = sorted({s["year"] for s in states})
    return f"{ys[0]}-{ys[-1]}" if len(ys) > 1 else str(ys[0])


def ug(raw: float) -> str:
    return f"{raw * ghap.SCALE:.1f}"


def code(lang: str, text: str) -> str:
    return f"```{lang}\n{text}\n```"


def output(queries: dict, key: str) -> str:
    q = queries.get(key)
    if not q:
        return "_Output not recorded yet: run tools/run_queries.py._"
    return "Output:\n\n" + code("text", q["stdout"].rstrip())


def class_table() -> str:
    rows = ["| Class | PM2.5 (µg/m³) | Reference value at the upper edge | Colour |",
            "|---|---|---|---|"]
    lo = 0
    for hi, value, text, colour in ghap.CLASSES:
        rng = f"over {lo:g}" if hi is None else f"{lo:g} to {hi:g}"
        rows.append(f"| {value} | {rng} | {text.split(': ', 1)[1]} | `{colour}` |")
        lo = hi
    return "\n".join(rows)


ACCURACY = (
    "The Zenodo record reports cross-validation coefficients of determination (CV-R²) of 0.91, "
    "0.97 and 0.98 and root-mean-square errors of 9.20, 4.15 and 2.77 µg/m³ for the daily, "
    "monthly and annual estimates ([record 21975240](" + ZENODO_MAIN + ")).")

LIMITS = [
    "**Modelled, not measured.** Each pixel is a machine-learning estimate from ground "
    "measurements, satellite products, reanalysis and model simulations "
    f"([record]({ZENODO_MAIN})). The error figures above are global cross-validation "
    "statistics; the upstream publishes no per-pixel uncertainty layer, so error in a "
    "region with few monitors is not quantified here.",
    "**Georeferencing.** The NetCDF `lat`/`lon` arrays are labelled \"center of grid cells\" "
    "yet start at exactly 90 and -180 and, in the version-2 files this mirror converted "
    "(record 21975240 and its per-year records), drift in float32 to -90.028 and 179.792. "
    "This mirror "
    f"places the grid as the publisher's own converter does ([nc2geotiff.py]({CODE_ZIP})): "
    "upper-left corner (-180, 90), 0.01 degree cells. If the arrays were meant as centres "
    "of a regular 0.01 degree grid, this places every cell half a cell (0.005 degree, about "
    "550 m) south-east of its true place, and the correction is a shift north-west. The "
    "float32 arrays themselves drift further from a regular grid.",
    "**Units.** Values are stored as uint16 tenths of a µg/m³ (scale 0.1, offset 0, fill "
    "65535), as upstream. GDAL and rasterio return the stored integers unless you apply the "
    "scale.",
    "**Times are UTC.** The record notes that \"the data are recorded in UTC time\".",
    "**The bands are concentration ranges, not compliance.** Their edges up to 35 µg/m³ are "
    f"the WHO 2021 *annual-mean* guideline and interim-target levels ([WHO 2021]({ghap.WHO_URL}), "
    "Table 0.1), used as reference values. WHO sets no monthly guideline, so on the monthly "
    "maps a band only says how high the concentration is; even for an annual mean, a modelled "
    "1 km value is not a compliance test. The 50 and 75 µg/m³ breaks are this mirror's, not "
    "WHO annual levels (WHO uses them as 24-hour interim targets).",
    "**Pixel shares are not area shares.** `ghap:pm25_le5_pixel_percent` counts 0.01 degree "
    "pixels, which shrink towards the poles, so high latitudes weigh more than their area.",
    "**Not for site compliance.** A 1 km modelled mean is not a regulatory monitor reading.",
]

GRID_POINTER = (
    "**Grid placement.** Cells are placed by their upper-left corner as the publisher's converter does, which may differ by half a cell from the NetCDF's \"center\" label. Details in the [root agent guide](../AGENTS.md#quirks).")


def quickstart(coll: str) -> list[str]:
    """Links to the collection's recipes, which live once, in its AGENTS.md."""
    if coll == "pm25-yearly":
        return ["Read one year at three city centres with rasterio: "
                "[one year at a point](AGENTS.md#recipe-one-year-at-a-point). For a series "
                "over every year, driven by the DuckDB item index: "
                "[a time series from the item index](AGENTS.md#recipe-a-time-series-from-the-item-index).",
                ""]
    return ["Read the twelve months of 2022 at one point with rasterio: "
            "[twelve months at a point](AGENTS.md#recipe-twelve-months-at-a-point). The "
            "DuckDB item-index recipes in the [yearly guide](../pm25-yearly/AGENTS.md) work on "
            "this collection's `items.parquet` too.", ""]


def background_shift() -> str:
    """The measured rise in clean-air pixels between the first and last annual means."""
    import json
    paths = sorted((ghap.STATE / "items").glob("pm25-yearly-*.json"))
    if len(paths) < 2:
        return ""
    first, last = (json.loads(p.read_text()) for p in (paths[0], paths[-1]))

    def share(st):
        return 100 * st["class_pixels"].get("1", 0) / st["valid_pixels"]
    return (
        "**Early years read higher in remote regions.** Land pixels at or below 5 µg/m³ go "
        f"from {share(first):.1f}% in {first['year']} to {share(last):.1f}% in {last['year']} "
        "(annual means). "
        + regional(first, last)
        + "Part of that trend may come from the model and its inputs rather than the air, so "
        "treat long-term trends in remote regions with care.")


def regional(first: dict, last: dict) -> str:
    """The north-of-50 N figures from state/regional.json, while they describe these COGs."""
    import json
    path = ghap.STATE / "regional.json"
    got = json.loads(path.read_text()) if path.exists() else {}
    a, b = got.get(first["id"]), got.get(last["id"])
    if not (a and b and a["data_checksum"] == first["data"]["checksum"]
            and b["data_checksum"] == last["data"]["checksum"]):
        return ""
    return (f"Most of the change is in sparsely monitored land north of 50° N: counted at "
            f"full resolution (`tools/regional.py`), {a['north_clean_percent']}% of the land "
            f"pixels there are at or below 5 µg/m³ in {first['year']} and "
            f"{b['north_clean_percent']}% in {last['year']}. ")


def related(coll: str) -> str:
    other = "pm25-monthly" if coll == "pm25-yearly" else "pm25-yearly"
    return (f"[{other}](../{other}/README.md) holds the "
            f"{'monthly' if other == 'pm25-monthly' else 'annual'} means on the same grid; a "
            "pixel's row and column are the same in both, so they join by position. "
            + mask_note())


# ---------------------------------------------------------------- root

def root_description(states: list[dict]) -> str:
    return (
        "A Portolan mirror of GlobalHighPM2.5, the PM2.5 product of Wei et al.'s "
        "GlobalHighAirPollutants (GHAP) series: gap-free ground-level fine particulate matter "
        f"over all land except Antarctica at 0.01 degree (about 1 km), as yearly and monthly means for {years(states)}, "
        "converted from the Zenodo NetCDF to COGs that keep the stored values, each with a "
        "picture in concentration bands at the WHO 2021 annual reference levels. CC BY 4.0. Read the [agent guide](AGENTS.md) before you "
        "script reads.")


def root_readme(collections: list, up: dict, queries: dict) -> str:
    rows = ["| Collection | Items | Period | Docs |", "|---|---|---|---|"]
    for coll, cj, cst in collections:
        rows.append(f"| [{cj['title']}]({browser(f'{coll}/collection.json')}) | {len(cst)} | "
                    f"{span(cst)} | [README]({coll}/README.md) · [AGENTS.md]({coll}/AGENTS.md) |")
    daily_n = sum(r.get("daily_files", 0) for r in up["year_records"].values())
    daily_gb = sum(r.get("daily_bytes", 0) for r in up["year_records"].values()) / 1e9
    return "\n".join([
        f"# {ROOT_TITLE}",
        "",
        nav("catalog.json"),
        "",
        "GlobalHighPM2.5 estimates fine particulate matter (PM2.5) at ground level everywhere on land except "
        "Antarctica, with "
        "no gaps from clouds or missing monitors, by fusing ground measurements, satellite "
        "remote sensing, atmospheric reanalysis and model simulations with machine learning "
        f"([Zenodo record]({ZENODO_MAIN}); [Wei et al. 2023, Nature Communications]({PAPER})). "
        "Jing Wei at Peking University leads the GHAP series, which also covers other "
        f"pollutants ([product page]({PRODUCT_PAGE})); this catalog holds PM2.5 only, with "
        "collection ids prefixed `pm25-` so other pollutants can sit beside them.",
        "",
        "## Collections",
        "",
        *rows,
        "",
        "Each item carries the 1 km PM2.5 COG (`data`), a full-resolution picture in "
        "concentration bands (`who-class`) and a link to the upstream NetCDF (`source`). "
        "Read the [agent guide](AGENTS.md) before scripting reads.",
        "",
        "## What is not mirrored",
        "",
        f"The daily grids: the per-year Zenodo records hold {daily_n} monthly zip archives of "
        f"daily NetCDF, {daily_gb:.0f} GB compressed, which is past this mirror's size limit for "
        "a copy without approval. They stay on Zenodo, linked from each year's record.",
        "",
        "## Accuracy",
        "",
        "The upstream cross-validation figures, and the limitations that go with them, are in "
        "each collection's README: [yearly](pm25-yearly/README.md#accuracy) and "
        "[monthly](pm25-monthly/README.md#accuracy).",
        "",
        "## Licence and citation",
        "",
        "CC BY 4.0, as each Zenodo record states. Cite: Wei, J., Li, Z., Lyapustin, A., et al. "
        f"(2023) [First close insight into global daily gapless 1 km PM2.5 pollution, "
        f"variability, and health impact]({PAPER}). Nature Communications 14, 8349, doi:10.1038/s41467-023-43862-3.",
        "",
        "## Provenance",
        "",
        f"Converted from Zenodo record {up['main']['record']} (yearly files) and the per-year "
        "records it links to (monthly files), each at its newest version, by the tools in the "
        f"[source repository]({ghap.REPO}). A scheduled job checks Zenodo weekly and publishes "
        "new or changed files.",
    ])


def root_agents(collections: list, up: dict, queries: dict) -> str:
    return "\n".join([
        f"# Agent guide: {ROOT_TITLE}",
        "",
        "Read the collection guides for recipes: "
        + ", ".join(f"[{c}]({c}/AGENTS.md)" for c, _, _ in collections) + ".",
        "",
        "## Layout",
        "",
        "`<collection>/<group>/<item>/` holds `pm25.tif` and `who-class.tif`. Groups are "
        "decades for the yearly collection (`2000s`) and calendar years for the monthly one "
        "(`2022`). Item ids are `pm25-yearly-YYYY` and `pm25-monthly-YYYY-MM`. Each collection's "
        "`items.parquet` lists every item with absolute hrefs: start there instead of walking "
        "the JSON.",
        "",
        "## Reading values",
        "",
        "- `pm25.tif` is uint16 in EPSG:4326. Multiply by the band scale (0.1) for µg/m³; "
        "65535 is no data (sea, Antarctica).",
        "- Yearly and monthly grids are identical (36000 x 18000, 0.01 degree), so a pixel "
        "index works across every item.",
        "- `who-class.tif` is a Web Mercator picture with classes 1 to 8; do not sample it for "
        "values.",
        "- Read windows or points by HTTP range request; there is no need to download whole files.",
        "",
        "## Quick check",
        "",
        "Read 2022 values at three city centres with rasterio: the recipe and its recorded "
        "output are in the yearly guide, "
        "[one year at a point](pm25-yearly/AGENTS.md#recipe-one-year-at-a-point). The "
        "[monthly guide](pm25-monthly/AGENTS.md#recipe-twelve-months-at-a-point) reads the "
        "twelve months at one point.",
        "",
        "## Quirks",
        "",
        *[f"- {x}" for x in LIMITS[1:4]],
        "",
        "## Provenance",
        "",
        f"Zenodo record {up['main']['record']} and the per-year records it links to. "
        + lossless([s for c in collections for s in c[2]]),
    ])


# ---------------------------------------------------------------- collections

def collection_description(coll: str, cst: list[dict]) -> str:
    cad = CADENCE[coll]
    return (
        f"{cad.capitalize()} mean ground-level PM2.5 from GlobalHighPM2.5 (Wei et al., 2023) at "
        f"0.01 degree (about 1 km) over all land except Antarctica, {span(cst)}: one item per "
        f"{'year' if cad == 'annual' else 'month'}, each with the uint16 COG (tenths of "
        "a µg/m³) and a full-resolution picture in concentration bands. Grouped by "
        f"{'decade' if cad == 'annual' else 'year'}. Read the [agent guide](AGENTS.md) before "
        "you script reads.")


def stats_table(cst: list[dict], every: int = 1) -> str:
    rows = ["| Period | Land pixel mean (µg/m³) | Max (µg/m³) | Pixels at or below 5 µg/m³ |",
            "|---|---|---|---|"]
    for s in cst[::every]:
        st = s["data"]["stats_raw"]
        share = s["class_pixels"]["1"] / s["valid_pixels"] * 100
        rows.append(f"| {label(s)} | {ug(st['mean'])} | {ug(st['maximum'])} | {share:.1f}% |")
    return "\n".join(rows)


def mask_note() -> str:
    """How the yearly and monthly valid masks differ, from the item states."""
    import json
    counts: dict[str, set] = {"pm25-yearly": set(), "pm25-monthly": set()}
    for p in (ghap.STATE / "items").glob("*.json"):
        st = json.loads(p.read_text())
        counts[st["collection"]].add(st["valid_pixels"])
    if not all(counts.values()):
        return ""
    y, m = counts["pm25-yearly"], counts["pm25-monthly"]
    if len(y) == 1 and m == y:
        return "Both share one valid-pixel mask."
    return (f"The masks differ: yearly items have {', '.join(f'{v:,}' for v in sorted(y))} "
            f"valid pixels, monthly items {min(m):,} to {max(m):,}, so a pixel can hold a value "
            "in one and 65535 in the other: mask 65535 in both rasters before a join.")


def claim_checks(coll: str, cst: list[dict]) -> list[str]:
    """DuckDB queries, in HTML comments, that return rows when a stated claim is false.

    tests/test_doc_queries.py runs every such comment under catalog/ against the
    published item index.
    """
    idx = f"{ghap.PUBLIC_BASE}/{coll}/items.parquet"
    first, last = cst[0], cst[-1]
    lines = [
        f"<!-- Claim: {len(cst)} items. SELECT count(*) AS items FROM '{idx}' "
        f"HAVING count(*) <> {len(cst)} -->",
        f"<!-- Claim: the items run from {first['id']} to {last['id']}. "
        f"SELECT min(id) AS first, max(id) AS last FROM '{idx}' "
        f"HAVING min(id) <> '{first['id']}' OR max(id) <> '{last['id']}' -->",
    ]
    if coll == "pm25-yearly":
        def share(st):
            return round(100 * st["class_pixels"].get("1", 0) / st["valid_pixels"], 1)
        lines.append(
            f"<!-- Claim: pixels at or below 5 µg/m³ are {share(first)}% in {first['year']} and "
            f"{share(last)}% in {last['year']}. SELECT id, \"ghap:pm25_le5_pixel_percent\" FROM '{idx}' "
            f"WHERE (id = '{first['id']}' AND round(\"ghap:pm25_le5_pixel_percent\", 1) <> {share(first)}) "
            f"OR (id = '{last['id']}' AND round(\"ghap:pm25_le5_pixel_percent\", 1) <> {share(last)}) "
            "-->")
    return [*lines, ""]


def derived_md(d: dict | None) -> list[str]:
    """The collection's derived picture (tools/make_change.py); None when it is not current."""
    if not d:
        return []
    rows = ["| Class | µg/m³ | Colour | Share of land pixels |", "|---|---|---|---|"]
    for c in d["classes"]:
        share = 100 * d["class_pixels"][str(c["value"])] / d["valid_pixels"]
        rows.append(f"| {c['value']} | {c['description']} | `{c['color']}` | {share:.1f}% |")
    return [
        f"## {d['title']}",
        "",
        f"The collection asset `{d['name']}` (`{d['name']}.tif`, style "
        f"`styles/{d['name']}.json`) maps the {d['note']}, from the items' `pm25.tif` "
        f"averaged onto a 2.4 km Web Mercator grid, as an RGBA picture "
        "(`tools/make_change.py`). Shares count 2.4 km pixels, not area:",
        "",
        *rows,
        "",
    ]


def collection_readme(coll: str, cst: list[dict], groups: dict, up: dict, queries: dict,
                      dv: dict | None = None) -> str:
    cad = CADENCE[coll]
    unit = "year" if cad == "annual" else "month"
    newest = cst[-1]
    first = cst[0]
    nst, fst = newest["data"]["stats_raw"], first["data"]["stats_raw"]
    group_rows = ["| Group | Items | Period |", "|---|---|---|"]
    for g, gst in sorted(groups.items()):
        group_rows.append(f"| [{g}]({browser(f'{coll}/{g}/catalog.json')}) | {len(gst)} | "
                          f"{span(gst)} |")
    if cad == "annual":
        trend = (f"The land pixel mean was {ug(fst['mean'])} µg/m³ in {label(first)} and "
                 f"{ug(nst['mean'])} µg/m³ in {label(newest)}; the table below gives every year.")
        table = stats_table(cst)
    else:
        trend = ("The table below gives the land pixel mean of each January and July, which "
                 "shows the seasonal swing; every month's figures are in its item description.")
        table = stats_table([s for s in cst if s["month"] in (1, 7)])
    return "\n".join([
        f"# {ghap.COLLECTIONS[coll]['title']}",
        "",
        nav(f"{coll}/collection.json"),
        "",
        f"How much fine particulate matter people breathe near the ground, as the {cad} mean of "
        f"each {unit} from {span(cst)}, on a 0.01 degree grid (about 1.1 km at the equator) "
        "covering all land except Antarctica. Jing Wei (Peking University) and co-authors "
        "estimate it by machine learning from ground monitors, satellite aerosol products, "
        f"reanalysis and model simulations, with no gaps ([Wei et al. 2023]({PAPER})). "
        f"The collection holds {len(cst)} items, one per {unit}, in {len(groups)} "
        f"{'decade' if cad == 'annual' else 'year'} groups. {trend}",
        "",
        *claim_checks(coll, cst),
        "## Suggested uses",
        "",
        "- Population exposure and health-burden studies, as the paper itself does with this "
        f"dataset ([Wei et al. 2023]({PAPER})).",
        *(["- Comparing places and years against the WHO 2021 guideline levels."]
          if cad == "annual" else
          ["- Seasonal patterns that the annual mean hides, and comparing months between "
           "places (the WHO guideline is an annual mean: compare against it with "
           "[pm25-yearly](../pm25-yearly/README.md))."]),
        "",
        "Not suited to: regulatory compliance at a site, street-scale (sub-kilometre) "
        "contrasts, or single pollution episodes (use the upstream daily grids).",
        "",
        "## Groups",
        "",
        *group_rows,
        "",
        "## Each item",
        "",
        "| Asset | What it is |",
        "|---|---|",
        "| `data` (`pm25.tif`) | One uint16 band, PM2.5 in tenths of a µg/m³ (scale 0.1), 65535 "
        "= no data, EPSG:4326, 36000 x 18000 pixels, the NetCDF's stored values (see Licence and provenance for the pixel check). |",
        "| `who-class` (`who-class.tif`) | The data in the eight classes below, reprojected by "
        "nearest neighbour to a 611 m Web Mercator grid, paletted, for maps at full resolution; "
        "its pixel indices differ from `pm25.tif`'s. |",
        "| `source` | The upstream NetCDF on Zenodo, with its size and md5. |",
        "",
        *derived_md(dv),
        "## Concentration bands",
        "",
        class_table(),
        "",
        "## Measured per period",
        "",
        "Pixel statistics over land, from the COGs' embedded statistics and the class counts "
        "made at conversion (unweighted pixels, not area):",
        "",
        table,
        "",
        "## Quickstart",
        "",
        *quickstart(coll),
        "## Accuracy",
        "",
        ACCURACY,
        "",
        "## Known limitations",
        "",
        *[f"- {x}" for x in [LIMITS[0], GRID_POINTER, *LIMITS[3:]]
          + ([background_shift()] if background_shift() else [])],
        "",
        "## Licence and provenance",
        "",
        f"CC BY 4.0 ([Zenodo record]({ZENODO_MAIN})). Converted from the files named in each "
        f"item's `source` asset by `tools/convert.py` in the [source repository]({ghap.REPO}). "
        + lossless(cst),
    ])


def collection_agents(coll: str, cst: list[dict], groups: dict, up: dict, queries: dict) -> str:
    cad = CADENCE[coll]
    if cad == "annual":
        recipes_md = [
            "## Recipe: one year at a point",
            "",
            code("python", recipes.POINT_2022),
            "",
            output(queries, "point_2022"),
            "",
            "## Recipe: a time series from the item index",
            "",
            code("python", recipes.TIMESERIES),
            "",
            output(queries, "timeseries"),
            "",
            "## Recipe: the share at or below 5 µg/m³ without reading rasters",
            "",
            "`ghap:pm25_le5_pixel_percent` on each item is the percentage of land pixels at or below "
            "5 µg/m³, counted at conversion.",
            "",
            code("python", recipes.WHO_SHARE),
            "",
            output(queries, "who_share"),
        ]
    else:
        recipes_md = [
            "## Recipe: twelve months at a point",
            "",
            code("python", recipes.MONTHLY),
            "",
            output(queries, "monthly"),
            "",
            "To list months from the index instead of building URLs, read "
            f"`{ghap.PUBLIC_BASE}/{coll}/items.parquet` with DuckDB (`id` and "
            "`assets.data.href` columns), as the yearly guide's time-series recipe does.",
        ]
    return "\n".join([
        f"# Agent guide: {ghap.COLLECTIONS[coll]['title']}",
        "",
        "## Where things are",
        "",
        f"- Items: `{coll}/<group>/<item-id>/`, item ids `"
        + ("pm25-yearly-YYYY" if cad == "annual" else "pm25-monthly-YYYY-MM")
        + f"`, groups `{'2000s, 2010s, ...' if cad == 'annual' else 'YYYY'}`.",
        f"- Index: `{ghap.PUBLIC_BASE}/{coll}/items.parquet` (stac-geoparquet; asset hrefs are "
        "absolute).",
        "- Values: the `data` asset, `pm25.tif`.",
        "",
        "## CRS and grid",
        "",
        "EPSG:4326, 0.01 degree cells, upper-left corner (-180, 90), 36000 x 18000. Distances "
        "and areas need a projection: a cell is about 1.1 x 1.1 km at the equator and 0.55 x "
        "1.1 km at 60 degrees. Every item shares the grid, so pixel (row, col) is the same place "
        "in every period and in the "
        + ("monthly" if cad == "annual" else "yearly") + " collection. The `who-class` picture "
        "is EPSG:3857 and is not on this grid.",
        "",
        "## Quirks",
        "",
        "- Stored values are tenths of a µg/m³; apply `src.scales[0]` (0.1). 65535 is no data.",
        "- rasterio's `sample` returns the nodata value (65535) for sea points, not a mask: "
        "check it before scaling.",
        *(["- The monthly NetCDF's global attribute `GranuleID` reads `..._D1K_...` (daily) "
           "upstream; the file name and contents are monthly. The COG keeps the attribute as "
           "found."] if cad == "monthly" else []),
        f"- {GRID_POINTER}",
        "",
        *recipes_md,
        "",
        "## Related",
        "",
        related(coll),
        "",
        "## Provenance",
        "",
        "Each item's `source` asset names the NetCDF and its md5; `ghap:zenodo_record` names "
        "the record version it came from.",
    ])


# ---------------------------------------------------------------- groups

def group_title(coll: str, g: str, gst: list[dict]) -> str:
    cad = CADENCE[coll]
    return f"PM2.5 {cad} means, {years(gst)}"


def group_description(coll: str, g: str, gst: list[dict]) -> str:
    cad = CADENCE[coll]
    return (f"The {len(gst)} {cad} PM2.5 items for {span(gst)}. See the collection's "
            "[agent guide](../AGENTS.md).")


def group_readme(coll: str, g: str, gst: list[dict], up: dict) -> str:
    rows = ["| Item | Land pixel mean (µg/m³) | Pixels at or below 5 µg/m³ |", "|---|---|---|"]
    for s in gst:
        share = s["class_pixels"]["1"] / s["valid_pixels"] * 100
        rel = f"{coll}/{g}/{s['id']}/{s['id']}.json"
        rows.append(f"| [{s['id']}]({browser(rel)}) | {ug(s['data']['stats_raw']['mean'])} | "
                    f"{share:.1f}% |")
    return "\n".join([
        f"# {group_title(coll, g, gst)}",
        "",
        nav(f"{coll}/{g}/catalog.json"),
        "",
        group_description(coll, g, gst),
        "",
        *rows,
        "",
        "This group's [AGENTS.md](AGENTS.md) lists its item ids. Collection docs: "
        "[README](../README.md) · [AGENTS.md](../AGENTS.md). Licence CC BY 4.0.",
    ])


def group_agents(coll: str, g: str, gst: list[dict]) -> str:
    return "\n".join([
        f"# Agent guide: {group_title(coll, g, gst)}",
        "",
        "This catalog only groups items. The recipes, grid and quirks are in the collection's "
        "[agent guide](../AGENTS.md); its `items.parquet` indexes these items with the others.",
        "",
        "Item ids here: " + ", ".join(f"`{s['id']}`" for s in gst) + ".",
    ])
