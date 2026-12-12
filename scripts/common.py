"""Paths and integrity checks shared by the data-only pilot commands."""
import csv
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = ROOT / "manifests"
DATA = Path(os.environ.get("OPENINLINE_DATA", ROOT / "data")).expanduser().resolve()
SOURCES = DATA / "sources"
PILOT = DATA / "go-001"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def checked(path, expected):
    check(path.is_file(), f"Missing {path}")
    check(file_hash(path) == expected, f"SHA-256 mismatch for {path}")


def table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def sources():
    return json.loads((MANIFESTS / "sources.json").read_text(encoding="utf-8"))


def verify_sources():
    for name, item in sources().items():
        checked(SOURCES / name, item["sha256"])


def pins():
    return {name: digest for digest, name in
            (line.split() for line in (MANIFESTS / "checksums.sha256").read_text().splitlines())}


def verify_manifests():
    hashes = pins()
    for name in ("sources.json", "holdouts.tsv", "pilot-6000.tsv"):
        checked(MANIFESTS / name, hashes[name])
