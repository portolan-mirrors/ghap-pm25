"""Compare the publication with this checkout.

Default: every tracked, publishable file under catalog/ (``git ls-files``,
less the dotfiles tools/publish.py never uploads) must equal its published
copy. Used by the sync's verify job and the weekly docs check.

``--ahead``: fail only when the published root describes newer Zenodo
versions than this checkout (its ``updated`` is later). That happens when a
sync published and its commit job failed; publishing main then would roll the
bucket back. publish.yml runs it before any upload.

    python tools/compare_published.py
    python tools/compare_published.py --ahead
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from ghap import PUBLIC_BASE  # noqa: E402


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ghap-pm25-compare/1.0"})
    return urllib.request.urlopen(req, timeout=60).read()


def tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files", "catalog/"], cwd=ROOT, check=True,
                         capture_output=True, text=True).stdout.split()
    return [p for p in out if not any(part.startswith(".") for part in Path(p).parts)]


def ahead() -> int:
    try:
        published = json.loads(fetch(f"{PUBLIC_BASE}/catalog.json"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            print("nothing published yet")
            return 0
        raise
    local = json.loads((ROOT / "catalog" / "catalog.json").read_text())
    # ISO 8601 UTC times ending in Z compare correctly as strings.
    if published.get("updated", "") > local.get("updated", ""):
        print(f"the bucket is ahead of this checkout (published updated "
              f"{published['updated']}, this checkout {local.get('updated')}). A sync "
              "published and did not commit: rerun its commit job before publishing main.")
        return 1
    print(f"published updated {published.get('updated')} is not ahead of this checkout")
    return 0


def check(path: str) -> str | None:
    rel = path.removeprefix("catalog/")
    try:
        published = fetch(f"{PUBLIC_BASE}/{rel}")
    except urllib.error.HTTPError as exc:
        return f"{rel}: HTTP {exc.code}"
    if published != (ROOT / path).read_bytes():
        return f"{rel}: the published copy differs from main"
    return None


def same() -> int:
    files = tracked()
    if not files:
        sys.exit("git lists no file under catalog/")
    with ThreadPoolExecutor(8) as pool:
        stale = [r for r in pool.map(check, files) if r]
    for line in stale:
        print(f"FAIL {line}")
    print(f"{len(files) - len(stale)}/{len(files)} published copies equal main")
    return 1 if stale else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ahead", action="store_true")
    args = ap.parse_args()
    return ahead() if args.ahead else same()


if __name__ == "__main__":
    raise SystemExit(main())
