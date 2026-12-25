#!/usr/bin/env python3
"""Run every documented recipe against the published catalog and compare its
output with the one the docs print (state/queries.json).

Needs network access and the published data. Run on a schedule by
.github/workflows/docs-check.yml and after every sync publish.

    python3 tests/test_doc_queries.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
raise SystemExit(subprocess.run([sys.executable, str(ROOT / "tools" / "run_queries.py"),
                                 "--check"]).returncode)
