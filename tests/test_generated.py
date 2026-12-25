#!/usr/bin/env python3
"""The tracked tree is exactly what tools/build_catalog.py makes from state/.

Rebuilds the tree in place and fails when any tracked file under catalog/
changed (a hand edit, or a generator change not rebuilt), then runs the
publish preflight (item states, items.parquet ids, declared sizes).

Run: python3 tests/test_generated.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

before = subprocess.run(["git", "diff", "--stat", "--", "catalog/"], cwd=ROOT,
                        capture_output=True, text=True).stdout
subprocess.run([sys.executable, str(ROOT / "tools" / "build_catalog.py")], cwd=ROOT,
               check=True, capture_output=True)
after = subprocess.run(["git", "diff", "--stat", "--", "catalog/"], cwd=ROOT,
                       capture_output=True, text=True).stdout
if after != before:
    print("error  the build changed tracked files:\n" + after)
    sys.exit(1)

from preflight import problems  # noqa: E402

found = problems(ROOT / "catalog", verify_hashes=False)
for p in found:
    print(f"error  {p}")
if found:
    sys.exit(1)
print("OK: the tree equals its build from state/, and the preflight passes")
