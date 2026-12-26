#!/usr/bin/env python3
"""Follow new Zenodo versions of GlobalHighPM2.5, converting only what changed.

1. Read the newest version of the main record and of every per-year record
   it links to (about 25 API requests, one a second; tools/fetch.py).
2. Compare their yearly and monthly NetCDF files (name and md5) with the item
   states. A file with no state, or with a different md5, is due; a state
   whose file left Zenodo is dropped.
3. Download and convert each due file (tools/convert.py), rebuild a
   collection's overview and thumbnail when its newest item changed, write
   state/upstream.json and rebuild the tree (tools/build_catalog.py).

Nothing is downloaded when nothing is due. A change of record metadata alone
(a new record version with the same files) rebuilds the metadata only.

    python tools/sync.py              # detect, fetch, convert, rebuild
    python tools/sync.py --dry-run    # detect only; print what is due

In GitHub Actions it writes `changed` and `due` to $GITHUB_OUTPUT. More than
MAX_DUE files at once (a whole new upstream version) is refused: rebuild
that locally, where there is the disk and the time.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert  # noqa: E402
import fetch  # noqa: E402
import ghap  # noqa: E402
import make_change  # noqa: E402
import verify_lossless  # noqa: E402

MAX_DUE = 20  # about 8 min each on a 4-core runner


def item_states() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text()) for p in (ghap.STATE / "items").glob("*.json")}


def plan(manifest: dict, states: dict[str, dict]) -> tuple[list[dict], list[str]]:
    due, seen = [], set()
    for e in manifest["files"]:
        iid = ghap.item_id(e["product"], e["year"], e["month"])
        seen.add(iid)
        st = states.get(iid)
        if st is None or st["source"]["md5"] != e["md5"] or st["source"]["key"] != e["key"] \
                or st.get("format") != convert.FORMAT:
            due.append(e)
    gone = sorted(set(states) - seen)
    return due, gone


def record_lossless(st: dict) -> None:
    """Compare the new COG with its NetCDF and record it in state/lossless.json."""
    iid, res = verify_lossless.compare(st)
    if res is None or not res["equal"]:
        # Drop the new state, so the next run finds the file due again
        # instead of building around an unverified COG.
        (ghap.STATE / "items" / f"{iid}.json").unlink()
        why = "the NetCDF or the COG is missing or stale" if res is None \
            else "pm25.tif differs from its NetCDF"
        raise SystemExit(f"{iid}: {why}; its item state was removed")
    done = json.loads(verify_lossless.OUT.read_text()) if verify_lossless.OUT.exists() else {}
    done[iid] = res
    verify_lossless.OUT.write_text(json.dumps(dict(sorted(done.items())), indent=1) + "\n")


def lost_years(old: dict, manifest: dict) -> list[str]:
    """Years the last sync read whose record the new manifest does not link."""
    new = {str(y) for y in manifest["year_records"]}
    return sorted(set(old.get("year_records", {})) - new)


def refresh_sources(manifest: dict, states: dict[str, dict]) -> list[str]:
    """Point an unchanged file's state at the record version that now holds it,
    in memory; returns the ids that moved (write them with save_states).

    A new record version keeps unchanged files under a new record id and URL;
    the bytes (md5) are the same, so only the provenance moves, not the COGs.
    """
    moved = []
    for e in manifest["files"]:
        iid = ghap.item_id(e["product"], e["year"], e["month"])
        st = states.get(iid)
        if st is None or st["source"]["md5"] != e["md5"] or st["source"]["key"] != e["key"]:
            continue
        new = {k: e[k] for k in ("key", "size", "md5", "record", "doi", "url")}
        if st["source"] != new:
            st["source"] = new
            moved.append(iid)
    return moved


def save_states(states: dict[str, dict], ids: list[str]) -> None:
    for iid in ids:
        path = ghap.STATE / "items" / f"{iid}.json"
        path.write_text(json.dumps(states[iid], indent=1, ensure_ascii=False) + "\n")


def without_volatile(manifest: dict) -> dict:
    return json.loads(json.dumps(manifest, sort_keys=True))


def output(**kv) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if path:
            with open(path, "a") as f:
                f.write(f"{k}={v}\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--threads", type=int, default=os.cpu_count() or 2)
    args = ap.parse_args()
    manifest = fetch.build_manifest()
    up_path = ghap.STATE / "upstream.json"
    old = json.loads(up_path.read_text()) if up_path.exists() else {}
    lost = lost_years(old, manifest)
    if lost:
        raise SystemExit(f"the main record no longer links years {lost} in a form "
                         "fetch.year_records reads; refusing to treat them as deleted")
    states = item_states()
    moved = refresh_sources(manifest, states)
    due, gone = plan(manifest, states)
    meta_changed = without_volatile(old) != without_volatile(manifest)
    print(f"{len(due)} file(s) due, {len(gone)} item(s) gone upstream, "
          f"{len(moved)} moved to a new record version, "
          f"record metadata {'changed' if meta_changed else 'unchanged'}")
    for e in due:
        print(f"  due  {e['key']} (record {e['record']})")
    for g in gone:
        print(f"  gone {g}")
    if not (due or gone or moved or meta_changed):
        output(changed="false", due=0)
        return 0
    if args.dry_run:
        output(changed="false", due=len(due))
        return 0
    if len(due) > MAX_DUE:
        raise SystemExit(f"{len(due)} files are due, more than {MAX_DUE}: a new upstream "
                         "version of everything. Rebuild locally (see AGENTS.md, Rebuild).")
    save_states(states, moved)
    for e in due:
        sub = ghap.SRC / ("yearly" if e["product"] == "Y1K" else "monthly")
        sub.mkdir(parents=True, exist_ok=True)
        fetch.download(e, sub / e["key"])
        print(convert.convert(e, args.threads, force=True), flush=True)
        iid = ghap.item_id(e["product"], e["year"], e["month"])
        record_lossless(json.loads((ghap.STATE / "items" / f"{iid}.json").read_text()))
        (sub / e["key"]).unlink()  # the runner's disk is small
    for g in gone:
        (ghap.STATE / "items" / f"{g}.json").unlink()
    if gone and verify_lossless.OUT.exists():
        done = json.loads(verify_lossless.OUT.read_text())
        verify_lossless.OUT.write_text(json.dumps(
            {k: v for k, v in sorted(done.items()) if k not in gone}, indent=1) + "\n")
    states = item_states()
    rebuilt: set[str] = set()
    for coll in ghap.COLLECTIONS:
        if make_change.due(coll, states):
            # make_change.py needs every input COG locally. When one is missing,
            # a picture whose recorded inputs changed drops out of the catalog;
            # one only superseded by a new year stays, showing its old years.
            # Either way it waits for a local run of tools/make_change.py.
            cmd = [sys.executable, str(ghap.ROOT / "tools" / "make_change.py"),
                   "--collection", coll]
            if subprocess.run(cmd).returncode == 0:
                rebuilt.add(coll)
            else:
                old = make_change.current(coll, states)
                what = (f"still shows {old['note']}" if old
                        else "dropped from the catalog")
                print(f"{coll}: derived picture not rebuilt (an input COG is not local); "
                      f"it {what}; run tools/make_change.py --collection {coll} locally"
                      + ("" if ghap.DEFAULT_VIEW[coll] == "who-class" else
                         f", then tools/make_overview.py --collection {coll} --thumbnail-only"),
                      flush=True)
    states = item_states()
    due_ids = {ghap.item_id(e["product"], e["year"], e["month"]) for e in due}
    for coll in ghap.COLLECTIONS:
        cst = [s for s in states.values() if s["collection"] == coll]
        if not cst:
            continue
        newest = max(cst, key=lambda s: (s["year"], s["month"] or 0))
        ov = ghap.STATE / "overviews" / f"{coll}.json"
        ov_item = json.loads(ov.read_text())["item"] if ov.exists() else None
        if newest["id"] in due_ids or ov_item != newest["id"]:
            if newest["id"] not in due_ids:
                raise SystemExit(f"{coll}: the overview needs {newest['id']}'s picture, which "
                                 "this run did not build; rebuild it locally")
            # A collection whose thumbnail shows a derived picture redraws it
            # below, only when that picture was rebuilt (it is not local otherwise).
            extra = [] if ghap.DEFAULT_VIEW[coll] == "who-class" else ["--no-thumbnail"]
            subprocess.run([sys.executable, str(ghap.ROOT / "tools" / "make_overview.py"),
                            "--collection", coll, *extra], check=True)
    for coll in sorted(rebuilt):
        if ghap.DEFAULT_VIEW[coll] != "who-class":
            subprocess.run([sys.executable, str(ghap.ROOT / "tools" / "make_overview.py"),
                            "--collection", coll, "--thumbnail-only"], check=True)
    yearly = sorted(s["id"] for s in states.values() if s["collection"] == "pm25-yearly")
    if yearly and {yearly[0], yearly[-1]} & due_ids:
        # The regional figures need both end years' COGs; when only one is
        # local, the docs drop the sentence until a local run measures again.
        # regional.py measures only COGs whose sha256 matches their state and
        # drops the others, so the docs omit the figures rather than print
        # stale ones.
        if subprocess.run([sys.executable, str(ghap.ROOT / "tools" / "regional.py")]).returncode:
            print("regional figures not re-measured (an end year's COG is not local or "
                  "stale); run tools/regional.py locally", flush=True)
    up_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")
    subprocess.run([sys.executable, str(ghap.ROOT / "tools" / "build_catalog.py"),
                    "--link-data"], check=True)
    summary = ghap.ROOT / "work" / "sync" / "summary.json"
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(json.dumps({"due": [e["key"] for e in due], "gone": gone}, indent=1))
    output(changed="true", due=len(due))
    return 0


if __name__ == "__main__":
    sys.exit(main())
