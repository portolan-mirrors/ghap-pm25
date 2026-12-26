#!/usr/bin/env python3
"""Convert GHAP PM2.5 NetCDF files to the two COGs each item publishes.

For each NetCDF (one month or one year):

* ``pm25.tif``: the PM2.5 grid itself, its stored values unchanged (checked by
  tools/verify_lossless.py). uint16 as stored upstream,
  fill value 65535 as the nodata tag, scale 0.1 and offset 0 as band
  metadata, unit ug/m3. EPSG:4326 on the publisher's own georeferencing
  (upper-left corner -180, 90; 0.01 degree cells; see nc2geotiff.py in the
  Zenodo record). DEFLATE with the horizontal predictor, 512 px tiles,
  AVERAGE overviews, embedded statistics.
* ``who-class.tif``: the same grid in concentration bands whose edges are the
  WHO 2021 annual-mean reference levels (tools/ghap.py CLASSES), uint8 with an
  embedded palette,
  warped by nearest neighbour onto the zoom-8 Web Mercator grid (611 m),
  MODE overviews. A picture for maps; analysis reads pm25.tif.

Each conversion writes state/items/<item>.json with the upstream file's
identity and the measured facts the catalog prints (sizes, checksums,
statistics, the share of land pixels in each class). tools/build_catalog.py
builds the tree from these states alone.

    python tools/convert.py                       # every downloaded file not yet converted
    python tools/convert.py --only pm25-yearly-2022 --force
    python tools/convert.py --workers 6
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from osgeo import gdal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ghap  # noqa: E402

gdal.UseExceptions()
FORMAT = 2  # bump when the COG recipe changes, so states know they are stale


def sha256_multihash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return "1220" + h.hexdigest()


def md5_hex(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def check_grid(nc: Path) -> None:
    """Refuse a file whose grid is not the one the georeferencing assumes."""
    ds = gdal.Open(f'NETCDF:"{nc}":PM2.5')
    if (ds.RasterXSize, ds.RasterYSize) != (ghap.WIDTH, ghap.HEIGHT):
        raise SystemExit(f"{nc.name}: grid {ds.RasterXSize}x{ds.RasterYSize}, expected "
                         f"{ghap.WIDTH}x{ghap.HEIGHT}")
    band = ds.GetRasterBand(1)
    md = band.GetMetadata()
    if band.DataType != gdal.GDT_UInt16 or float(md.get("scale_factor", "nan")) != ghap.SCALE \
            or int(md.get("_FillValue", -1)) != ghap.NODATA or md.get("units") != ghap.UPSTREAM_UNIT:
        raise SystemExit(f"{nc.name}: encoding changed upstream: {md}")
    lat = gdal.Open(f'NETCDF:"{nc}":lat').ReadAsArray().ravel()
    lon = gdal.Open(f'NETCDF:"{nc}":lon').ReadAsArray().ravel()
    if not (abs(lat[0] - 90) < 1e-4 and abs(lon[0] + 180) < 1e-4 and lat[1] < lat[0]):
        raise SystemExit(f"{nc.name}: coordinates start at lat {lat[0]}, lon {lon[0]}")


def write_data_cog(nc: Path, out: Path, threads: int) -> None:
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        vrt = Path(tmp) / "src.vrt"
        gdal.Translate(str(vrt), f'NETCDF:"{nc}":PM2.5', options=(
            f"-of VRT -a_srs EPSG:4326 -a_ullr {ghap.BOUNDS[0]} {ghap.BOUNDS[3]} "
            f"{ghap.BOUNDS[2]} {ghap.BOUNDS[1]} -a_nodata {ghap.NODATA} "
            f"-a_scale {ghap.SCALE} -a_offset {ghap.OFFSET}"))
        ds = gdal.Open(str(vrt), gdal.GA_Update)
        band = ds.GetRasterBand(1)
        band.SetUnitType(ghap.UPSTREAM_UNIT)
        band.SetDescription("PM2.5")
        # Keep the variable's and the file's own attributes; drop the
        # coordinate variables' (lat#, lon#), which describe arrays the COG
        # does not carry.
        md = {k: v for k, v in ds.GetMetadata().items() if not k.startswith(("lat#", "lon#"))}
        ds.SetMetadata(md)
        ds = None
        part = out.with_suffix(".part.tif")
        gdal.Translate(str(part), str(vrt), options=gdal.TranslateOptions(
            format="COG", creationOptions=[
                "COMPRESS=DEFLATE", "PREDICTOR=2", "LEVEL=9", "BLOCKSIZE=512",
                "OVERVIEW_RESAMPLING=AVERAGE", f"NUM_THREADS={threads}",
                "STATISTICS=YES", "BIGTIFF=NO"]))
        part.rename(out)


def classify(data_cog: Path, out: Path) -> tuple[dict[int, int], list[float]]:
    """WHO classes on the native grid, strip by strip.

    Returns the pixel count of each class and the bounding box of the valid
    pixels [west, south, east, north] in degrees."""
    src = gdal.Open(str(data_cog))
    sb = src.GetRasterBand(1)
    drv = gdal.GetDriverByName("GTiff")
    dst = drv.Create(str(out), ghap.WIDTH, ghap.HEIGHT, 1, gdal.GDT_Byte,
                     options=["COMPRESS=DEFLATE", "TILED=YES", "BIGTIFF=NO"])
    dst.SetGeoTransform(src.GetGeoTransform())
    dst.SetProjection(src.GetProjection())
    db = dst.GetRasterBand(1)
    db.SetNoDataValue(ghap.CLASS_NODATA)
    ct = gdal.ColorTable()
    ct.SetColorEntry(0, (0, 0, 0, 0))
    for _, value, _, colour in ghap.CLASSES:
        ct.SetColorEntry(value, (*ghap.rgb(colour), 255))
    db.SetRasterColorTable(ct)
    db.SetRasterColorInterpretation(gdal.GCI_PaletteIndex)
    breaks = np.array(ghap.raw_breaks())
    counts = np.zeros(len(ghap.CLASSES) + 1, dtype=np.int64)
    any_col = np.zeros(ghap.WIDTH, dtype=bool)
    first_row = last_row = None
    step = 1024
    for y in range(0, ghap.HEIGHT, step):
        rows = min(step, ghap.HEIGHT - y)
        a = sb.ReadAsArray(0, y, ghap.WIDTH, rows)
        cls = (np.digitize(a, breaks, right=True) + 1).astype(np.uint8)
        nod = a == ghap.NODATA
        cls[nod] = ghap.CLASS_NODATA
        valid_rows = np.flatnonzero(~nod.all(axis=1))
        if valid_rows.size:
            first_row = y + int(valid_rows[0]) if first_row is None else first_row
            last_row = y + int(valid_rows[-1])
        any_col |= ~nod.all(axis=0)
        counts += np.bincount(cls.ravel(), minlength=counts.size)
        db.WriteArray(cls, 0, y)
    dst.FlushCache()
    dst = None
    cols = np.flatnonzero(any_col)
    west, north = ghap.BOUNDS[0], ghap.BOUNDS[3]
    bbox = [round(west + cols[0] * ghap.RES, 2), round(north - (last_row + 1) * ghap.RES, 2),
            round(west + (cols[-1] + 1) * ghap.RES, 2), round(north - first_row * ghap.RES, 2)]
    return {v: int(counts[v]) for _, v, _, _ in ghap.CLASSES}, bbox


def mercator_y(lat: float) -> float:
    return ghap.HALF / math.pi * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def visual_grid(zoom: int) -> tuple[float, list[float]]:
    """(pixel size, [xmin, ymin, xmax, ymax]) snapped to the zoom's pixel grid."""
    res = 2 * ghap.HALF / (256 * 2 ** zoom)
    north = ghap.HALF - math.floor((ghap.HALF - mercator_y(ghap.LAT_NORTH)) / res) * res
    south = ghap.HALF - math.ceil((ghap.HALF - mercator_y(ghap.LAT_SOUTH)) / res) * res
    return res, [-ghap.HALF, south, ghap.HALF, north]


def write_visual_cog(classes_tif: Path, out: Path, threads: int, zoom: int = ghap.VISUAL_ZOOM) -> None:
    res, bounds = visual_grid(zoom)
    part = out.with_suffix(".part.tif")
    gdal.Warp(str(part), str(classes_tif), options=gdal.WarpOptions(
        format="COG", dstSRS="EPSG:3857", outputBounds=bounds, xRes=res, yRes=res,
        resampleAlg="near", srcNodata=ghap.CLASS_NODATA, dstNodata=ghap.CLASS_NODATA,
        multithread=True, warpOptions=[f"NUM_THREADS={threads}"],
        creationOptions=["COMPRESS=DEFLATE", "LEVEL=9", "BLOCKSIZE=512",
                         "OVERVIEW_RESAMPLING=MODE", f"NUM_THREADS={threads}",
                         "STATISTICS=YES", "BIGTIFF=IF_SAFER"]))
    part.rename(out)


def band_stats(path: Path) -> dict:
    ds = gdal.Open(str(path))  # keep a reference: a band outlives no dataset
    md = ds.GetRasterBand(1).GetMetadata()
    return {
        "minimum": float(md["STATISTICS_MINIMUM"]), "maximum": float(md["STATISTICS_MAXIMUM"]),
        "mean": round(float(md["STATISTICS_MEAN"]), 4), "stddev": round(float(md["STATISTICS_STDDEV"]), 4),
        "valid_percent": round(float(md["STATISTICS_VALID_PERCENT"]), 4),
    }


def grid_of(path: Path) -> dict:
    ds = gdal.Open(str(path))
    gt = ds.GetGeoTransform()
    return {"shape": [ds.RasterYSize, ds.RasterXSize],
            "transform": [gt[1], gt[2], gt[0], gt[4], gt[5], gt[3]],
            "overviews": ds.GetRasterBand(1).GetOverviewCount()}


def convert(entry: dict, threads: int, force: bool) -> str:
    iid = ghap.item_id(entry["product"], entry["year"], entry["month"])
    state_path = ghap.STATE / "items" / f"{iid}.json"
    reuse_data = False
    if state_path.exists() and not force:
        st = json.loads(state_path.read_text())
        if st["source"]["md5"] == entry["md5"]:
            out = ghap.DATA / ghap.item_rel(entry["product"], entry["year"], entry["month"])
            local = all((out / name).exists() and (out / name).stat().st_size == st[key]["size"]
                        for name, key in ((ghap.DATA_NAME, "data"), (ghap.VISUAL_NAME, "visual")))
            if st.get("format") == FORMAT and local:
                return f"{iid}: up to date"
            # Only the class picture changed between formats 1 and 2.
            old = ghap.DATA / ghap.item_rel(entry["product"], entry["year"], entry["month"])
            reuse_data = (old / ghap.DATA_NAME).exists() and \
                (old / ghap.DATA_NAME).stat().st_size == st["data"]["size"]
    sub = "yearly" if entry["product"] == "Y1K" else "monthly"
    nc = ghap.SRC / sub / entry["key"]
    if reuse_data:
        pass
    elif not nc.exists() or nc.stat().st_size != entry["size"]:
        raise SystemExit(f"{iid}: {nc} is not downloaded (run tools/fetch.py)")
    elif md5_hex(nc) != entry["md5"]:
        raise SystemExit(f"{iid}: {nc} does not match its Zenodo md5")
    t0 = time.monotonic()
    if not reuse_data:
        check_grid(nc)
    out_dir = ghap.DATA / ghap.item_rel(entry["product"], entry["year"], entry["month"])
    out_dir.mkdir(parents=True, exist_ok=True)
    data = out_dir / ghap.DATA_NAME
    visual = out_dir / ghap.VISUAL_NAME
    if not reuse_data:
        write_data_cog(nc, data, threads)
    with tempfile.TemporaryDirectory(dir=out_dir) as tmp:
        cls_tif = Path(tmp) / "classes.tif"
        counts, bbox = classify(data, cls_tif)
        write_visual_cog(cls_tif, visual, threads)
    valid = sum(counts.values())
    stats = band_stats(data)
    expected_valid = round(valid / (ghap.WIDTH * ghap.HEIGHT) * 100, 4)
    if abs(stats["valid_percent"] - expected_valid) > 0.01:
        raise SystemExit(f"{iid}: valid share {stats['valid_percent']} != classified {expected_valid}")
    state = {
        "format": FORMAT,
        "id": iid,
        "collection": ghap.collection_of(entry["product"]),
        "product": entry["product"],
        "year": entry["year"],
        "month": entry["month"],
        "source": {k: entry[k] for k in ("key", "size", "md5", "record", "doi", "url")},
        "data": {"size": data.stat().st_size, "checksum": sha256_multihash(data),
                 "stats_raw": stats, **grid_of(data)},
        "visual": {"size": visual.stat().st_size, "checksum": sha256_multihash(visual),
                   **grid_of(visual)},
        "class_pixels": {str(k): v for k, v in counts.items()},
        "valid_pixels": valid,
        "valid_bbox": bbox,
    }
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n")
    return f"{iid}: converted in {time.monotonic() - t0:.0f}s ({data.stat().st_size/1e6:.0f} + " \
           f"{visual.stat().st_size/1e6:.0f} MB)"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", type=Path, default=None,
                    help="fetch.py manifest (default: <GHAP_SRC>/manifest.json)")
    ap.add_argument("--only", action="append", default=[], help="item id(s)")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--threads", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    man = json.loads((args.manifest or ghap.SRC / "manifest.json").read_text())
    todo = []
    for e in man["files"]:
        iid = ghap.item_id(e["product"], e["year"], e["month"])
        if args.only and iid not in args.only:
            continue
        sub = "yearly" if e["product"] == "Y1K" else "monthly"
        if not (ghap.SRC / sub / e["key"]).exists():
            continue
        todo.append(e)
    print(f"{len(todo)} file(s) to check", flush=True)
    failed = 0
    if args.workers <= 1:
        for e in todo:
            print(convert(e, args.threads, args.force), flush=True)
        return 0
    with ProcessPoolExecutor(args.workers) as pool:
        futs = {pool.submit(convert, e, args.threads, args.force): e for e in todo}
        for f in as_completed(futs):
            try:
                print(f.result(), flush=True)
            except BaseException as exc:  # noqa: BLE001 - report every failure
                failed += 1
                print(f"FAILED {futs[f]['key']}: {exc}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
