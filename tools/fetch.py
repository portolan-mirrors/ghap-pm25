#!/usr/bin/env python3
"""Download the GHAP PM2.5 yearly (Y1K) and monthly (M1K) NetCDF files from Zenodo.

Zenodo is a shared, fragile host: one worker, at most one request per second,
exponential back-off on 429/5xx, and no attempt to route around a block.

The yearly files come from the concept record (main record, newest version).
The monthly files come from the per-year records that the main record's
description links to (each resolved to its newest version).

Writes <out>/manifest.json: one entry per file with record id, key, size, md5.
Files already present with the right md5 are skipped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import requests

MAIN_CONCEPT = "6449740"  # concept record id of GlobalHighPM2.5 (yearly record 21975240)
API = "https://zenodo.org/api"
UA = "portolan-mirrors-ghap-pm25/1.0 (+https://github.com/portolan-mirrors/ghap-pm25)"
FILE_RE = re.compile(r"^GHAP_PM2\.5_(Y1K|M1K)_(\d{4})(\d{2})?_V(\d+)\.nc$")

_last = [0.0]
S = requests.Session()
S.headers["User-Agent"] = UA


def _pace() -> None:
    wait = 1.1 - (time.monotonic() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.monotonic()


def get(url: str, stream: bool = False, tries: int = 8) -> requests.Response:
    delay = 30.0
    for attempt in range(tries):
        _pace()
        try:
            r = S.get(url, stream=stream, timeout=(30, 300), allow_redirects=True)
        except requests.RequestException as e:
            print(f"  network error {e!r}; sleeping {delay:.0f}s", file=sys.stderr)
            time.sleep(delay)
            delay = min(delay * 2, 1800)
            continue
        if r.status_code == 200:
            return r
        if r.status_code in (429, 500, 502, 503, 504):
            ra = r.headers.get("Retry-After")
            sleep = float(ra) if ra and ra.isdigit() else delay
            print(f"  HTTP {r.status_code} on {url}; backing off {sleep:.0f}s", file=sys.stderr)
            r.close()
            time.sleep(sleep)
            delay = min(delay * 2, 1800)
            continue
        r.raise_for_status()
    raise SystemExit(f"giving up on {url} after {tries} tries (host may be blocking; not routing around it)")


def latest(record_or_concept: str) -> dict:
    return get(f"{API}/records/{record_or_concept}/versions/latest").json()


def year_records(main: dict) -> dict[int, str]:
    """Map year -> record id from the main record's description links."""
    desc = main["metadata"]["description"]
    out: dict[int, str] = {}
    pm = r"(?:PM<sub>2\.5</sub>|PM₂\.₅|PM2\.5)"
    pat = r'href="([^"]+)"[^>]*>(?:<[^>]+>)*GlobalHigh' + pm + r" \((\d{4})\)"
    for m in re.finditer(pat, desc):
        rid = re.sub(r"^.*?(?:zenodo\.|records/)", "", m.group(1)).strip("/")
        out[int(m.group(2))] = rid
    if not out:
        raise SystemExit("found no per-year record links in the main record's description; "
                         "its format changed: update fetch.year_records")
    return out


def md5sum(p: Path) -> str:
    h = hashlib.md5()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest() -> dict:
    main = latest(MAIN_CONCEPT)
    entries = []

    def add(rec: dict, want: str) -> None:
        for f in rec["files"]:
            m = FILE_RE.match(f["key"])
            if not m or m.group(1) != want:
                continue
            entries.append({
                "product": m.group(1),
                "year": int(m.group(2)),
                "month": int(m.group(3)) if m.group(3) else None,
                "key": f["key"],
                "size": f["size"],
                "md5": f["checksum"].split(":", 1)[1],
                "record": str(rec["id"]),
                "doi": rec.get("doi") or rec["metadata"].get("doi"),
                "url": f"https://zenodo.org/api/records/{rec['id']}/files/{f['key']}/content",
            })

    add(main, "Y1K")
    years = year_records(main)
    records = {}
    for y in sorted(years):
        rec = latest(years[y])
        records[y] = {"linked": years[y], "latest": str(rec["id"]), "doi": rec.get("doi"),
                      "license": rec["metadata"].get("license", {}).get("id"),
                      "version": rec["metadata"].get("version"),
                      "publication_date": rec["metadata"].get("publication_date"),
                      "updated": rec.get("updated"), "title": rec["metadata"].get("title")}
        add(rec, "M1K")
        daily = [f for f in rec["files"] if "_D1K_" in f["key"]]
        records[y]["daily_files"] = len(daily)
        records[y]["daily_bytes"] = sum(f["size"] for f in daily)
    return {
        "main": {"record": str(main["id"]), "concept": MAIN_CONCEPT, "doi": main.get("doi"),
                 "license": main["metadata"].get("license", {}).get("id"),
                 "version": main["metadata"].get("version"),
                 "publication_date": main["metadata"].get("publication_date"),
                 "updated": main.get("updated"), "title": main["metadata"].get("title")},
        "year_records": records,
        "files": sorted(entries, key=lambda e: (e["product"], e["year"], e["month"] or 0)),
    }


def download(e: dict, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size == e["size"] and md5sum(dest) == e["md5"]:
        return
    tmp = dest.with_suffix(".part")
    delay = 30.0
    attempts = 4
    for attempt in range(1, attempts + 1):
        t0 = time.monotonic()
        r = get(e["url"], stream=True)  # HTTP errors surface here, unretried
        try:
            with r, tmp.open("wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        except requests.RequestException as exc:
            # A body cut off mid-stream: wait, then start the file again.
            print(f"  {e['key']}: transfer broke ({exc!r}) on attempt {attempt}",
                  file=sys.stderr)
            if attempt < attempts:
                time.sleep(delay)
                delay = min(delay * 2, 1800)
            continue
        got = md5sum(tmp)
        if got == e["md5"]:
            tmp.rename(dest)
            mbps = e["size"] / 1e6 / max(time.monotonic() - t0, 1e-3)
            print(f"  ok {e['key']} {e['size']/1e6:.1f} MB {mbps:.2f} MB/s", flush=True)
            return
        print(f"  md5 mismatch on {e['key']} ({got} != {e['md5']}); retrying", file=sys.stderr)
    raise SystemExit(f"{e['key']}: no attempt of {attempts} gave a complete file with the "
                     "right md5 (see the messages above)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True, help="download directory (e.g. /scratch/work/ghap-pm25/src)")
    ap.add_argument("--manifest-only", action="store_true")
    ap.add_argument("--product", choices=["Y1K", "M1K"], action="append")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    man = build_manifest()
    (args.out / "manifest.json").write_text(json.dumps(man, indent=1))
    n = len(man["files"])
    print(f"manifest: {n} files, {sum(e['size'] for e in man['files'])/1e9:.2f} GB", flush=True)
    if args.manifest_only:
        return
    for i, e in enumerate(man["files"], 1):
        if args.product and e["product"] not in args.product:
            continue
        sub = args.out / ("yearly" if e["product"] == "Y1K" else "monthly")
        sub.mkdir(exist_ok=True)
        print(f"[{i}/{n}] {e['key']}", flush=True)
        download(e, sub / e["key"])


if __name__ == "__main__":
    main()
