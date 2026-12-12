"""Acquire pinned pilot data or the optional base checkpoint with the hf CLI."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from common import (SOURCES, checked, file_hash, model_dir, model_files,
                    sources, verify_manifests, verify_model, verify_sources)


def hf_cli():
    # Make runs Python directly, without requiring virtualenv activation.
    local = Path(sys.executable).with_name("hf.exe" if os.name == "nt" else "hf")
    if local.is_file():
        return str(local)
    cli = shutil.which("hf")
    if not cli:
        raise FileNotFoundError("Missing hf CLI. Install requirements.txt in the project venv.")
    return cli


def fetch(spec, dest, files, *, reuse=None):
    """Stage only absent or damaged files, then validate the group before installation."""
    pending = {name: digest for name, digest in files.items()
               if not (dest / name).is_file() or file_hash(dest / name) != digest}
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
            subprocess.run([hf_cli(), "download", spec["repo_id"], *remote,
                            "--repo-type", spec["repo_type"], "--revision", spec["revision"],
                            "--local-dir", str(stage)], check=True)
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


def download_model():
    if "OPENINLINE_MODEL" not in os.environ:
        verify_manifests()
        spec = sources()["qwen"]
        fetch(spec, model_dir(), model_files(spec), reuse=SOURCES / "qwen")
    # Explicit model directories are user-managed. Never repair or populate them.
    verify_model()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("data", "model"), nargs="?", default="data")
    try:
        if parser.parse_args().target == "model":
            download_model()
        else:
            download_data()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Download failed: {exc}\n")
