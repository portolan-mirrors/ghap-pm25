#!/usr/bin/env python3
"""Run every documented recipe against the published catalog and record its output.

The docs print state/queries.json under each recipe, so a stated result is
always what the code returned. Run after a publish that changed data, then
rebuild the docs (tools/build_catalog.py) and publish the metadata again.

    python tools/run_queries.py            # run all, write state/queries.json
    python tools/run_queries.py --check    # run all, fail if any output differs
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ghap  # noqa: E402
import recipes  # noqa: E402

OUT = ghap.STATE / "queries.json"


def run(code: str) -> str:
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          timeout=900)
    if proc.returncode != 0:
        raise SystemExit(f"recipe failed:\n{code}\n{proc.stderr}")
    return proc.stdout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    new = {k: {"stdout": run(code)} for k, code in recipes.RECIPES.items()}
    if args.check:
        bad = [k for k in new if old.get(k, {}).get("stdout") != new[k]["stdout"]]
        for k in bad:
            print(f"{k}: documented output differs\n--- documented\n"
                  f"{old.get(k, {}).get('stdout')}\n--- now\n{new[k]['stdout']}")
        return 1 if bad else 0
    OUT.write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n")
    for k, v in new.items():
        print(f"== {k}\n{v['stdout']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
