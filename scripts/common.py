"""Paths and integrity checks shared by the data and base model commands."""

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


def unique_fields(items):
    obj = dict(items)
    check(len(obj) == len(items), "Duplicate JSON keys")
    return obj


def table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def sources():
    return json.loads((MANIFESTS / "sources.json").read_text(encoding="utf-8"))


def verify_sources():
    for folder, spec in sources().items():
        for name, digest in spec["files"].items():
            checked(SOURCES / folder / name, digest)


SIZES = ("1.5b", "7b")


def model_spec(size):
    check(size in SIZES, "Unknown model size")
    if size == "1.5b":
        return sources()["qwen"]
    return json.loads((MANIFESTS / "qwen7.json").read_text())


def model_dir(size="1.5b"):
    check(size in SIZES, "Unknown model size")
    path = os.environ.get("OPENINLINE_MODEL")
    if path is None:
        return ROOT / "models" / model_spec(size)["repo_id"].split("/")[-1]
    check(path.strip(), "OPENINLINE_MODEL is empty. Set a directory or unset it.")
    return Path(path).expanduser().resolve()


def model_files(spec):
    return spec["files"] | spec.get("model_files", {})


def verify_model(size="1.5b"):
    verify_manifests()
    folder = model_dir(size)
    check(folder.is_dir(), f"Missing model directory: {folder}")
    for name, digest in model_files(model_spec(size)).items():
        checked(folder / name, digest)
    print("Verified", model_spec(size)["repo_id"], "Base", folder)


def pins():
    return {
        name: digest
        for digest, name in (
            line.split()
            for line in (MANIFESTS / "checksums.sha256").read_text().splitlines()
        )
    }


def verify_manifests():
    hashes = pins()
    for name in (
        "sources.json",
        "holdouts.tsv",
        "pilot-6000.tsv",
        "validation.tsv",
        "articles.json",
        "expected.json",
        "go-exclusions.tsv",
        "go-dev.tsv",
        "go-final.tsv",
        "go-train.tsv",
        "markdown-train.tsv",
        "markdown-validation.tsv",
        "modules.json",
        "qwen7.json",
    ):
        checked(MANIFESTS / name, hashes[name])
