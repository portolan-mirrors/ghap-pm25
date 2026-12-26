#!/usr/bin/env python3
"""Build each collection's overview COG and its framed 3:2 thumbnail.

The overview is the newest item's WHO-class picture (who-class.tif) on the
zoom-6 Web Mercator grid (2.4 km), MODE resampling, paletted, written to
<GHAP_DATA>/<collection>/overview.tif with its facts in
state/overviews/<collection>.json. The thumbnail is that overview (or the derived picture that
ghap.DEFAULT_VIEW names, from tools/make_change.py) over the
Esri World Light Gray canvas, 1024 x 683 px, the land between about 60 S and
84 N; it fails (keeping the old thumbnail) when less than MIN_COVER of the
frame is coloured.

    python tools/make_overview.py                     # every collection
    python tools/make_overview.py --collection pm25-yearly
    python tools/make_overview.py --collection pm25-monthly --thumbnail-only
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from osgeo import gdal
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ghap  # noqa: E402
from convert import grid_of, sha256_multihash, visual_grid  # noqa: E402

gdal.UseExceptions()
W, H = 1024, 683
CENTRE_Y = 5.19e6  # metres: midway between 60 S and 84 N in Web Mercator
MIN_COVER = 0.2
BASEMAP = """<GDAL_WMS><Service name="TMS"><ServerUrl>https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/${z}/${y}/${x}</ServerUrl></Service>
<DataWindow><UpperLeftX>-20037508.34</UpperLeftX><UpperLeftY>20037508.34</UpperLeftY><LowerRightX>20037508.34</LowerRightX><LowerRightY>-20037508.34</LowerRightY><TileLevel>15</TileLevel><TileCountX>1</TileCountX><TileCountY>1</TileCountY><YOrigin>top</YOrigin></DataWindow>
<Projection>EPSG:3857</Projection><BlockSizeX>256</BlockSizeX><BlockSizeY>256</BlockSizeY><BandsCount>3</BandsCount><Cache><Path>{cache}</Path></Cache></GDAL_WMS>"""


def newest(collection: str) -> dict:
    states = [json.loads(p.read_text()) for p in (ghap.STATE / "items").glob("*.json")]
    states = [s for s in states if s["collection"] == collection]
    if not states:
        raise SystemExit(f"{collection}: no item states")
    return max(states, key=lambda s: (s["year"], s["month"] or 0))


def build_overview(collection: str) -> Path:
    st = newest(collection)
    src = ghap.DATA / ghap.item_rel(st["product"], st["year"], st["month"]) / ghap.VISUAL_NAME
    out = ghap.DATA / collection / "overview.tif"
    out.parent.mkdir(parents=True, exist_ok=True)
    res, bounds = visual_grid(ghap.OVERVIEW_ZOOM)
    part = out.with_suffix(".part.tif")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        cls = Path(tmp) / "classes.tif"
        gdal.Warp(str(cls), str(src), options=gdal.WarpOptions(
            format="GTiff", outputBounds=bounds, xRes=res, yRes=res, resampleAlg="mode",
            srcNodata=ghap.CLASS_NODATA, dstNodata=ghap.CLASS_NODATA,
            creationOptions=["COMPRESS=DEFLATE", "TILED=YES"]))
        # 8-bit RGBA: alpha 0 where the class is 0 (no data).
        rgba = Path(tmp) / "rgba.vrt"
        gdal.Translate(str(rgba), str(cls), options="-of VRT -expand rgba -a_nodata none")
        gdal.Translate(str(part), str(rgba), options=gdal.TranslateOptions(
            format="COG", creationOptions=["COMPRESS=DEFLATE", "BLOCKSIZE=512",
                                           "OVERVIEW_RESAMPLING=NEAREST", "STATISTICS=YES"]))
    part.rename(out)
    state = {"collection": collection, "item": st["id"], "size": out.stat().st_size,
             "checksum": sha256_multihash(out), **grid_of(out)}
    p = ghap.STATE / "overviews" / f"{collection}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, indent=1) + "\n")
    print(f"{collection}: overview from {st['id']}, {state['size'] / 1e6:.1f} MB")
    return out


def warp(src: str, b: list[float], alg: str, bands: int) -> np.ndarray:
    ds = gdal.Warp("", src, options=gdal.WarpOptions(
        format="MEM", dstSRS="EPSG:3857", outputBounds=b, width=W, height=H, resampleAlg=alg))
    a = ds.ReadAsArray()
    return a.reshape(bands, H, W) if a.ndim == 2 else a


def thumbnail_label(collection: str, view: str) -> dict:
    """The title and description of what the thumbnail is drawn from, as of now."""
    if view == "who-class":
        st = json.loads((ghap.STATE / "overviews" / f"{collection}.json").read_text())
        items = {json.loads(p.read_text())["id"]: json.loads(p.read_text())
                 for p in (ghap.STATE / "items").glob(f"{collection}-*.json")}
        it = items[st["item"]]
        when = str(it["year"]) if it["month"] is None else f"{it['year']}-{it['month']:02d}"
        return {"view": view, "source_checksum": st["checksum"],
                "title": f"PM2.5 in WHO guideline classes, {when}",
                "description": "The collection overview over Esri World Light Gray, 1024 x 683 "
                               "px, about 60 S to 84 N, made by tools/make_overview.py."}
    d = json.loads((ghap.STATE / "derived" / f"{collection}.json").read_text())
    return {"view": view, "source_checksum": d["checksum"],
            "title": f"{d['title']}, {d['note']}",
            "description": f"The {d['name']} picture over Esri World Light Gray, 1024 x 683 px, "
                           "about 60 S to 84 N, made by tools/make_overview.py."}


def thumbnail(collection: str, overview: Path, view: str = "who-class") -> None:
    # Check the source before drawing: a mismatch leaves the PNG and its record as they were.
    label = thumbnail_label(collection, view)
    if sha256_multihash(overview) != label["source_checksum"]:
        raise SystemExit(f"{collection}: {overview} is not the picture its state describes")
    half_h = ghap.HALF * H / W
    b = [-ghap.HALF, CENTRE_Y - half_h, ghap.HALF, CENTRE_Y + half_h]
    with tempfile.TemporaryDirectory() as tmp:
        wms = Path(tmp) / "basemap.xml"
        wms.write_text(BASEMAP.replace("{cache}", str(Path(tmp) / "cache")))
        base = warp(str(wms), b, "bilinear", 3).transpose(1, 2, 0).astype(np.float32)
        rgba = warp(str(overview), b, "near", 4).transpose(1, 2, 0).astype(np.float32)
    alpha = rgba[..., 3:4] / 255
    img = base[..., :3] * (1 - alpha) + rgba[..., :3] * alpha
    cover = float((alpha[..., 0] > 0).mean())
    if cover < MIN_COVER:
        raise SystemExit(f"{collection}: only {cover:.0%} of the frame is coloured")
    out = ghap.CATALOG / collection / "thumbnail.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out, optimize=True)
    # Record what the picture shows, so its label follows the picture.
    rec = ghap.STATE / "thumbnails" / f"{collection}.json"
    rec.parent.mkdir(parents=True, exist_ok=True)
    rec.write_text(json.dumps(label, indent=1, ensure_ascii=False) + "\n")
    print(f"{out.relative_to(ghap.ROOT)}: {cover:.0%} coloured")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--collection", action="append", default=[])
    ap.add_argument("--no-thumbnail", action="store_true")
    ap.add_argument("--thumbnail-only", action="store_true",
                    help="redraw the thumbnail from the existing overview or derived picture")
    ap.add_argument("--who-class", action="store_true",
                    help="draw the thumbnail from the WHO-class overview whatever DEFAULT_VIEW says")
    args = ap.parse_args()
    for coll in ghap.COLLECTIONS:
        if args.collection and coll not in args.collection:
            continue
        ov = ghap.DATA / coll / "overview.tif" if args.thumbnail_only else build_overview(coll)
        if not args.no_thumbnail:
            view = "who-class" if args.who_class else ghap.DEFAULT_VIEW[coll]
            pic = ov if view == "who-class" else ghap.DATA / coll / f"{view}.tif"
            if not pic.exists():
                raise SystemExit(f"{coll}: {pic} is missing; run tools/make_change.py first")
            thumbnail(coll, pic, view)
    return 0


if __name__ == "__main__":
    sys.exit(main())
