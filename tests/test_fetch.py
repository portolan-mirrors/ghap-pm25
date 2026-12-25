#!/usr/bin/env python3
"""tools/fetch.py retries a download whose body breaks mid-stream.

Offline: a fake response raises ChunkedEncodingError on the first attempt and
streams the right bytes on the second; the file must end up verified.
Run: python3 tests/test_fetch.py
"""
import hashlib
import sys
import tempfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import fetch  # noqa: E402

BODY = b"ghap" * 1000
calls = []


class Fake:
    def __init__(self, broken):
        self.broken = broken

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def iter_content(self, n):
        yield BODY[:100]
        if self.broken:
            raise requests.exceptions.ChunkedEncodingError("connection reset")
        yield BODY[100:]


def fake_get(url, stream=False, tries=8):
    calls.append(url)
    return Fake(broken=len(calls) == 1)


fetch.get = fake_get
fetch.time.sleep = lambda s: None
entry = {"key": "x.nc", "size": len(BODY), "md5": hashlib.md5(BODY).hexdigest(), "url": "u"}
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp) / "x.nc"
    fetch.download(entry, dest)
    assert dest.read_bytes() == BODY
assert len(calls) == 2, calls

# An HTTP error (a 403 block, a 404) is not retried here: it surfaces at once.
calls.clear()


def blocked(url, stream=False, tries=8):
    calls.append(url)
    raise requests.HTTPError("403 Forbidden")


fetch.get = blocked
with tempfile.TemporaryDirectory() as tmp:
    try:
        fetch.download(entry, Path(tmp) / "x.nc")
    except requests.HTTPError:
        pass
    else:
        raise AssertionError("a 403 must surface")
assert len(calls) == 1, calls
print("OK: a broken transfer is retried and verified; an HTTP error is not retried")
