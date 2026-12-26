#!/usr/bin/env python3
"""Run every documented recipe and claim check against the published catalog.

* The recipes: their output must equal the one the docs print
  (state/queries.json, via tools/run_queries.py --check).
* The claim checks: every HTML comment under catalog/ that holds a DuckDB
  query (from its first SELECT or WITH) must run and return no rows; a row
  disproves the claim beside it.

Needs network access and the published data. Run on a schedule by
.github/workflows/docs-check.yml and after every sync publish.

    python3 tests/test_doc_queries.py
"""
import re
import subprocess
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
COMMENT = re.compile(r"<!--(.*?)-->", re.S)
SQL = re.compile(r"\b(SELECT|WITH)\b", re.I)


def claim_checks() -> list[tuple[str, str]]:
    out = []
    for md in sorted((ROOT / "catalog").rglob("*.md")):
        for body in COMMENT.findall(md.read_text()):
            m = SQL.search(body)
            if m:
                out.append((str(md.relative_to(ROOT)), body[m.start():].strip()))
    return out


def main() -> int:
    failed = subprocess.run([sys.executable, str(ROOT / "tools" / "run_queries.py"),
                             "--check"]).returncode != 0
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    checks = claim_checks()
    for where, sql in checks:
        try:
            rows = con.execute(sql).fetchall()
        except duckdb.Error as e:
            print(f"FAIL {where}: the claim check does not run: {e}\n  {sql}")
            failed = True
            continue
        if rows:
            print(f"FAIL {where}: the claim check returned {rows[:3]}\n  {sql}")
            failed = True
    if not checks:
        print("FAIL: no claim checks found under catalog/")
        failed = True
    if not failed:
        print(f"OK: the recipes print what the docs say, and {len(checks)} claim checks hold")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
