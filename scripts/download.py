"""Fetch only the pinned dataset, attribution files, base tokenizer and license."""
import os
import shutil
import tempfile
import time
import urllib.request
from pathlib import Path

from common import SOURCES, checked, file_hash, sources, verify_manifests


def fetch(dest, url, digest):
    if dest.is_file() and file_hash(dest) == digest:
        print("Cached", dest.name)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print("Downloading", url, flush=True)
    # Keep a complete prior file until its replacement passes the hash check.
    for attempt in range(3):
        part = None
        try:
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
                part = Path(f.name)
                with urllib.request.urlopen(url, timeout=120) as response:
                    shutil.copyfileobj(response, f, length=1024 * 1024)
            checked(part, digest)
            os.replace(part, dest)
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
        finally:
            if part:
                part.unlink(missing_ok=True)


if __name__ == "__main__":
    verify_manifests()
    for name, item in sources().items():
        fetch(SOURCES / name, item["url"], item["sha256"])
    print("All source files verified.")
