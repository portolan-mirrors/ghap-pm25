#!/usr/bin/env python3
"""Build the two derived pictures: long-term change and seasonal range.

* pm25-yearly ``change.tif``: the last annual mean minus the first, in nine
  diverging classes (blue = cleaner, red = dirtier).
* pm25-monthly ``seasonal-range.tif``: in the newest complete year, the
  highest monthly mean minus the lowest, in six sequential classes.

Each input pm25.tif is averaged onto the zoom-6 Web Mercator grid (2.4 km,
the collection overview's grid), the difference is classed, and the result
is written as an 8-bit RGBA COG with statistics to
<GHAP_DATA>/<collection>/<name>.tif, its facts in
state/derived/<collection>.json (inputs and their checksums, class pixel
counts, size, sha256). build_catalog.py adds it as a collection asset with
its own style, while the input checksums match the item states.

    python tools/make_change.py                          # both collections
    python tools/make_change.py --collection pm25-monthly

Exit code 1 when a collection was skipped because an input COG is missing
or stale; nothing is written for that collection.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from osgeo import gdal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ghap  # noqa: E402
from convert import grid_of, sha256_multihash, visual_grid  # noqa: E402

gdal.UseExceptions()

# Upper bounds in µg/m³, inclusive (the last class is open), with colours.
CHANGE = {
    "name": "change", "title": "Change in annual mean PM2.5",
    "breaks": [-20, -10, -5, -2, 2, 5, 10, 20],
    "labels": ["fell by 20 or more", "fell by 10 to 20", "fell by 5 to 10", "fell by 2 to 5",
               "changed by up to 2", "rose by 2 to 5", "rose by 5 to 10",
               "rose by 10 to 20", "rose by more than 20"],
    "colors": ["#053061", "#2166ac", "#4393c3", "#92c5de", "#f7f7f7", "#f4a582", "#d6604d",
               "#b2182b", "#67001f"],
}
SEASONAL = {
    "name": "seasonal-range", "title": "Seasonal range of monthly mean PM2.5",
    "breaks": [5, 10, 20, 40, 80],
    "labels": ["5 or less", "5 to 10", "10 to 20", "20 to 40", "40 to 80", "over 80"],
    "colors": ["#f2f0f7", "#cbc9e2", "#9e9ac8", "#756bb1", "#54278f", "#2d004b"],
}


def states(collection: str) -> list[dict]:
    out = [json.loads(p.read_text()) for p in (ghap.STATE / "items").glob("*.json")]
    return sorted((s for s in out if s["collection"] == collection),
                  key=lambda s: (s["year"], s["month"] or 0))


def cog_path(st: dict) -> Path:
    return ghap.DATA / ghap.item_rel(st["product"], st["year"], st["month"]) / ghap.DATA_NAME


class MissingInput(Exception):
    pass


def on_grid(st: dict) -> np.ndarray:
    """The item's PM2.5 in µg/m³, averaged onto the zoom-6 grid; NaN where no data."""
    path = cog_path(st)
    if not path.exists() or sha256_multihash(path) != st["data"]["checksum"]:
        raise MissingInput(f"{st['id']}: {path} is missing or not the COG its state describes")
    res, bounds = visual_grid(ghap.OVERVIEW_ZOOM)
    ds = gdal.Warp("", str(path), options=gdal.WarpOptions(
        format="MEM", dstSRS="EPSG:3857", outputBounds=bounds, xRes=res, yRes=res,
        resampleAlg="average", srcNodata=ghap.NODATA, dstNodata=ghap.NODATA,
        outputType=gdal.GDT_Float32))
    a = ds.GetRasterBand(1).ReadAsArray().astype(np.float32)
    return np.where(a == ghap.NODATA, np.nan, a * ghap.SCALE)


def write(collection: str, spec: dict, values: np.ndarray, inputs: list[dict],
          note: str) -> None:
    valid = ~np.isnan(values)
    cls = np.zeros(values.shape, np.uint8)
    cls[valid] = np.digitize(values[valid], spec["breaks"], right=True) + 1
    rgba = np.zeros((4, *values.shape), np.uint8)
    for i, hexc in enumerate(spec["colors"], start=1):
        rgb = [int(hexc[k:k + 2], 16) for k in (1, 3, 5)]
        m = cls == i
        for b in range(3):
            rgba[b][m] = rgb[b]
    rgba[3][valid] = 255
    res, bounds = visual_grid(ghap.OVERVIEW_ZOOM)
    out = ghap.DATA / collection / f"{spec['name']}.tif"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        mem = gdal.GetDriverByName("GTiff").Create(
            str(Path(tmp) / "rgba.tif"), values.shape[1], values.shape[0], 4, gdal.GDT_Byte,
            options=["COMPRESS=DEFLATE", "TILED=YES", "PHOTOMETRIC=RGB", "ALPHA=YES"])
        mem.SetGeoTransform([bounds[0], res, 0, bounds[3], 0, -res])
        mem.SetProjection("EPSG:3857")
        for b in range(4):
            mem.GetRasterBand(b + 1).WriteArray(rgba[b])
        mem.FlushCache()
        part = out.with_suffix(".part.tif")
        gdal.Translate(str(part), mem, options=gdal.TranslateOptions(
            format="COG", creationOptions=["COMPRESS=DEFLATE", "BLOCKSIZE=512",
                                           "OVERVIEW_RESAMPLING=NEAREST", "STATISTICS=YES"]))
        mem = None
    part.rename(out)
    counts = {str(i): int((cls == i).sum()) for i in range(1, len(spec["colors"]) + 1)}
    state = {
        "collection": collection, "name": spec["name"], "title": spec["title"], "note": note,
        "inputs": [{"id": s["id"], "data_checksum": s["data"]["checksum"]} for s in inputs],
        "classes": [{"value": i, "description": lab, "color": col}
                    for i, (lab, col) in enumerate(zip(spec["labels"], spec["colors"]), 1)],
        "class_pixels": counts, "valid_pixels": int(valid.sum()),
        "size": out.stat().st_size, "checksum": sha256_multihash(out), **grid_of(out),
    }
    p = ghap.STATE / "derived" / f"{collection}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n")
    print(f"{collection}: {spec['name']}.tif from {len(inputs)} items, {state['size'] / 1e6:.1f} MB")


def select(collection: str, states_by_id: dict[str, dict] | None = None) -> tuple[list[dict], str]:
    """The inputs the collection's picture should have now, and its note."""
    if states_by_id is None:
        cst = states(collection)
    else:
        cst = sorted((s for s in states_by_id.values() if s["collection"] == collection),
                     key=lambda s: (s["year"], s["month"] or 0))
    if collection == "pm25-yearly":
        if len(cst) < 2:
            return [], ""
        first, last = cst[0], cst[-1]
        return [first, last], f"{last['year']} annual mean minus {first['year']} annual mean"
    full = sorted({s["year"] for s in cst if sum(t["year"] == s["year"] for t in cst) == 12})
    if not full:
        return [], ""
    return ([s for s in cst if s["year"] == full[-1]],
            f"highest minus lowest monthly mean in {full[-1]}")


def recorded(collection: str) -> dict | None:
    p = ghap.STATE / "derived" / f"{collection}.json"
    return json.loads(p.read_text()) if p.exists() else None


def current(collection: str, states_by_id: dict[str, dict]) -> dict | None:
    """The recorded picture while every input still matches its item state."""
    d = recorded(collection)
    if d is None:
        return None
    if any(states_by_id.get(i["id"], {}).get("data", {}).get("checksum") != i["data_checksum"]
           for i in d["inputs"]):
        return None
    return d


def due(collection: str, states_by_id: dict[str, dict]) -> bool:
    """True when the inputs the picture should have differ from the recorded ones."""
    inputs, _ = select(collection, states_by_id)
    d = recorded(collection)
    want = [(s["id"], s["data"]["checksum"]) for s in inputs]
    have = [(i["id"], i["data_checksum"]) for i in d["inputs"]] if d else []
    return bool(inputs) and want != have


def build(collection: str) -> None:
    inputs, note = select(collection)
    if not inputs:
        raise MissingInput(f"{collection}: not enough items for the picture")
    if collection == "pm25-yearly":
        write(collection, CHANGE, on_grid(inputs[1]) - on_grid(inputs[0]), inputs, note)
        return
    # A running minimum and maximum keeps two grids in memory, not twelve.
    lo = hi = None
    gap = None
    for st in inputs:
        a = on_grid(st)
        if lo is None:
            lo, hi, gap = a.copy(), a.copy(), np.isnan(a)
        else:
            lo, hi, gap = np.fmin(lo, a), np.fmax(hi, a), gap | np.isnan(a)
    rng = hi - lo
    rng[gap] = np.nan
    write(collection, SEASONAL, rng, inputs, note)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--collection", action="append", default=[])
    args = ap.parse_args()
    skipped = 0
    for coll in ghap.COLLECTIONS:
        if args.collection and coll not in args.collection:
            continue
        try:
            build(coll)
        except MissingInput as e:
            print(f"skipped: {e}", flush=True)
            skipped += 1
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main())
