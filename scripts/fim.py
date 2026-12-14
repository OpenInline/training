"""Import a pinned OpenInline FIM split. This command never trains a model."""

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile

import polars as pl

from common import DATA, check, checked, file_hash, sha, unique_fields
from download import fetch
from prepare import as_json, render
from study import freeze

RELEASE = {
    "repo_id": "OpenInline/OpenInline-FIM",
    "repo_type": "dataset",
    "revision": "86f00b1089089f98441ad9105dd3a1475f1926dc",
}
MANIFEST = "fc517dc3b4d8ca29dc3325bca5af4e3a8fbd51b4089732b078180c999c6cfda0"
LANGUAGES = ("go", "rust", "python", "java", "javascript", "typescript", "markdown")
CONFIGS = (
    "default",
    *LANGUAGES,
    "abstracts",
    "government",
    "proposals",
    "stack-v3",
    "all",
)
CACHE = DATA / "fim-hub" / RELEASE["revision"]
FIELDS = (
    "id",
    "prefix",
    "insertion",
    "suffix",
    "credit_id",
    "language",
    "repository",
    "source_url",
    "publisher",
    "license",
    "origin",
    "task",
)


def paths(folder, config):
    """Trust only the checked list of paths. Always include both attribution indexes."""
    check(config in CONFIGS, "Unknown FIM configuration")
    path = folder / "SHA256SUMS"
    checked(path, MANIFEST)
    selected = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ")
        p = Path(name)
        if name.startswith("data/"):
            if config in LANGUAGES and name != f"data/direct/{config}.parquet":
                continue
            if config not in LANGUAGES and config != "all":
                if p.parent.name != ("direct" if config == "default" else config):
                    continue
        selected[name] = digest
    check(any(x.endswith(".parquet") for x in selected), "No training shards")
    return selected


def acquire(folder, config):
    fetch(RELEASE, folder, {"SHA256SUMS": MANIFEST})
    fetch(RELEASE, folder, paths(folder, config))


def examples(folder, config):
    selected = paths(folder, config)
    for name, digest in selected.items():
        checked(folder / name, digest)
    for name in selected:
        if name.endswith(".parquet"):
            yield from pl.read_parquet(folder / name, columns=list(FIELDS)).iter_rows(
                named=True
            )


def convert(row):
    a, c, b = (row[k] for k in ("prefix", "insertion", "suffix"))
    prompt, target = render(a + c + b, len(a), len(c))
    pair = dict(prompt=prompt, completion=target)
    key = sha(as_json(pair).encode())
    check(sha(("openinline/fim/1/" + key).encode()) == row["id"], "FIM ID mismatch")
    return pair


def owner(row):
    repo = row["repository"]
    check(
        "/" in repo and repo.split("/")[0], "Development split needs repository owners"
    )
    return repo.split("/")[0].casefold()


def write_rows(source, folder, config, development):
    """Stream JSONL and aligned credits. Never mix training text and metadata."""
    counts = {"train": 0}
    if development:
        check(config in LANGUAGES, "Choose one direct language for --development")
        counts["validation"] = 0
    prompts = set()
    with ExitStack() as stack:

        def output(name):
            return stack.enter_context((folder / name).open("xb"))

        pairs = {s: output(s + ".jsonl") for s in counts}
        index = output("provenance.jsonl")
        for row in source:
            pair = convert(row)
            digest = sha(pair["prompt"].encode())
            check(digest not in prompts, "Duplicate FIM prompt")
            prompts.add(digest)
            split = "train"
            if development:
                check(row["language"] == config, "Unexpected language")
                if (
                    int(sha(("openinline/fim/dev/1/" + owner(row)).encode()), 16) % 10
                    == 0
                ):
                    split = "validation"
                pair["kind"] = "answer"
            counts[split] += 1
            pairs[split].write(as_json(pair).encode())
            meta = {
                k: row[k] for k in FIELDS if k not in ("prefix", "suffix", "insertion")
            }
            meta.update(split=split, row=counts[split], prompt_sha256=digest)
            index.write(as_json(meta).encode())
    check(all(counts.values()), "Empty split")
    if development:
        freeze(folder)
    receipt = dict(
        source=RELEASE,
        manifest=MANIFEST,
        config=config,
        counts=counts,
        files={p.name: file_hash(p) for p in sorted(folder.iterdir())},
    )
    (folder / "import.json").write_bytes(as_json(receipt).encode())
    return file_hash(folder / "import.json")


def prepare(folder, config, dest, development=False, verify=False):
    if not verify:
        check(not dest.exists(), "Choose a fresh output directory")
        dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=None if verify else dest.parent) as tmp:
        stage = Path(tmp) / "output"
        stage.mkdir()
        pin = write_rows(examples(folder, config), stage, config, development)
        if verify:
            for file in stage.iterdir():
                checked(dest / file.name, file_hash(file))
        else:
            stage.rename(dest)
    return pin


def check_import(folder, pin, language):
    data = (folder / "import.json").read_bytes()
    check(sha(data) == pin, "Import digest mismatch")
    info = json.loads(data, object_pairs_hook=unique_fields)
    check(
        info["source"] == RELEASE
        and info["manifest"] == MANIFEST
        and info["config"] == language
        and language in LANGUAGES,
        "Wrong import",
    )
    check(
        set(info["files"])
        == {"train.jsonl", "validation.jsonl", "study.json", "provenance.jsonl"},
        "Expected a development import",
    )
    for name, digest in info["files"].items():
        checked(folder / name, digest)
    return info["files"]["study.json"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("download", "prepare", "verify"))
    parser.add_argument("--config", choices=CONFIGS, default="default")
    parser.add_argument("--source", type=Path, default=CACHE)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    if args.action == "download":
        check(
            not args.output and not args.development,
            "Download accepts only source and config",
        )
        acquire(args.source, args.config)
        return
    dest = args.output or DATA / "fim" / (
        args.config + ("-dev" if args.development else "")
    )
    pin = prepare(
        args.source, args.config, dest, args.development, args.action == "verify"
    )
    print(pin)


if __name__ == "__main__":
    main()
