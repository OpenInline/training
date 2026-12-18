"""Acquire pinned pilot data or the optional base checkpoint with the hf CLI."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from common import (
    MANIFESTS,
    SOURCES,
    check,
    check_base_layout,
    checked,
    file_hash,
    model_dir,
    model_files,
    model_spec,
    sources,
    verify_manifests,
    verify_model,
    verify_sources,
)


def hf_cli():
    # Make runs Python directly, without requiring virtualenv activation.
    local = Path(sys.executable).with_name("hf.exe" if os.name == "nt" else "hf")
    if local.is_file():
        return str(local)
    cli = shutil.which("hf")
    if not cli:
        raise FileNotFoundError(
            "Missing hf CLI. Install requirements.txt in the project venv."
        )
    return cli


def fetch(spec, dest, files, *, reuse=None):
    """Stage only absent or damaged files, then validate the group before installation."""
    pending = {
        name: digest
        for name, digest in files.items()
        if not (dest / name).is_file() or file_hash(dest / name) != digest
    }
    if not pending:
        print("Cached", dest)
        return

    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        stage = Path(tmp)
        remote = []
        for name, digest in pending.items():
            if reuse and (reuse / name).is_file() and file_hash(reuse / name) == digest:
                (stage / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(reuse / name, stage / name)
            else:
                remote.append(name)
        if remote:
            print(f"Fetching {len(remote)} files from {spec['repo_id']}", flush=True)
            subprocess.run(
                [
                    hf_cli(),
                    "download",
                    spec["repo_id"],
                    *remote,
                    "--repo-type",
                    spec["repo_type"],
                    "--revision",
                    spec["revision"],
                    "--local-dir",
                    str(stage),
                ],
                check=True,
            )
        for name, digest in pending.items():
            checked(stage / name, digest)
        for name in pending:
            (dest / name).parent.mkdir(parents=True, exist_ok=True)
            os.replace(stage / name, dest / name)


def download_data():
    verify_manifests()
    for folder, spec in sources().items():
        # Only the tokenizer and license are needed from the model for data preparation.
        reuse = model_dir() if folder == "qwen" else None
        fetch(spec, SOURCES / folder, spec["files"], reuse=reuse)
    verify_sources()
    print("All pilot sources verified.")


def download_validation():
    verify_manifests()
    spec = sources()["fix"]
    fetch(spec, SOURCES / "fix", spec["validation_files"])
    for name, digest in spec["validation_files"].items():
        checked(SOURCES / "fix" / name, digest)
    print("Validation source verified.")


def download_model(size="1.5b"):
    if "OPENINLINE_MODEL" not in os.environ:
        verify_manifests()
        spec = model_spec(size)
        folder, files = model_dir(size), model_files(spec)
        if folder.is_dir():
            check_base_layout(folder, files)
        fetch(spec, folder, files, reuse=SOURCES / "qwen")
    # Explicit model directories are user-managed. Never repair or populate them.
    verify_model(size)


def fetch_public(url, path, expected):
    """Keep any old copy until the replacement matches the reviewed pin."""
    if path.is_file() and file_hash(path) == expected:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / "source"
        with urlopen(url, timeout=90) as stream, stage.open("wb") as out:
            shutil.copyfileobj(stream, out)
        checked(stage, expected)
        os.replace(stage, path)


def download_markdown():
    verify_manifests()
    spec = sources()["qwen"]
    fetch(spec, SOURCES / "qwen", spec["files"])
    for item in json.loads((MANIFESTS / "modules.json").read_text()):
        rel = item["zip"]
        check(
            rel.startswith("github.com/") and ".." not in Path(rel).parts,
            "Bad module path",
        )
        fetch_public(
            "https://proxy.golang.org/" + quote(rel, safe="/!@"),
            SOURCES / "modules" / rel,
            item["sha256"],
        )
    for blob, item in json.loads((MANIFESTS / "articles.json").read_text()).items():
        check(
            len(blob) == 40 and all(c in "0123456789abcdef" for c in blob),
            "Invalid blob",
        )
        url = "https://raw.githubusercontent.com/" + quote(
            "/".join(item[k] for k in ("repo", "rev", "path"))
        )
        fetch_public(url, SOURCES / "articles" / blob, item["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "target",
        choices=("data", "model", "model-7b", "validation", "markdown"),
        nargs="?",
        default="data",
    )
    try:
        commands = {
            "model": download_model,
            "model-7b": lambda: download_model("7b"),
            "markdown": download_markdown,
            "data": download_data,
            "validation": download_validation,
        }
        commands[parser.parse_args().target]()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Download failed: {exc}\n")
