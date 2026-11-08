"""Download original source bytes at locked commits and check real Git blob hashes."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / "pi/source-lock.json").read_text(encoding="utf-8"))


def fetch(entry):
    destination = ROOT / ".cache/pi" / entry["path"]
    content = destination.read_bytes() if destination.exists() else None
    def blob_hash(data):
        return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if content is None or blob_hash(content) != entry["sha"]:
        url = f"https://raw.githubusercontent.com/{LOCK['repository']}/{LOCK['commit']}/{entry['path']}"
        with urllib.request.urlopen(url, timeout=30) as response:
            content = response.read()
    if blob_hash(content) != entry["sha"]:
        raise ValueError(f"Upstream byte mismatch: {entry['path']}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)
    return entry["path"]


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        verified = list(pool.map(fetch, LOCK["files"]))
    print(f"Verified {len(verified)} original pi source blobs at {LOCK['commit']}")
