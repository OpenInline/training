"""Rebuild or verify the length-matched Go v0.2.0 study without loading a model."""

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile

from tokenizers import Tokenizer

from common import (
    DATA, ROOT, SOURCES, check, checked, file_hash, sha, sources, verify_manifests,
)
from corpus import RECIPES, expected
from fim import RELEASE, check_import, owner
from prepare import as_json
from study import freeze

FOLDER = DATA / "go-g07"
CONFIG = ROOT / "configs/go-g07.toml"
INDEX = "87fdd26653f795985b90770cfcf4d0f5fa0d997d93ab78b275e4e5bc9d40a7f5"
IMPORT = "8f9bb7f510bb31926b731ce883c708b8843c2095983bb83947cf628ff8b02518"
AUDIT = "e3ca05adc63e4df379d1cc3302537dc7e9d796387e993c5f9dbdc5d8535e9649"
CONFIG_SHA = "752e812c92adbe210cbe7a97a50d7c1839647aa4d244654b020a565457c03646"
GROUPS = "0a99fb5f3900f78373b91f967f62fd37c854e4f5b9ea9cfaf5d21c6011c4a4d4"


def prompt_hash(row):
    return sha(row["prompt"].encode())


def normalized(row):
    return sha("".join(row["prompt"].split()).casefold().encode())


def order(pair):
    return sha(("g07-v1|" + prompt_hash(pair[0])).encode())


def original(folder):
    with (
        (folder / "train.jsonl").open(encoding="utf-8") as rows,
        (folder / "train-index.jsonl").open(encoding="utf-8") as index,
    ):
        for row, meta in zip(map(json.loads, rows), map(json.loads, index), strict=True):
            check(
                prompt_hash(row) == meta["prompt_hash"]
                and sha(row["completion"].encode()) == meta["completion_hash"],
                "G06 attribution mismatch",
            )
            yield dict(prompt=row["prompt"], completion=row["completion"], kind="answer"), meta


def imported(folder):
    # One provenance stream interleaves two independently ordered data files.
    with ExitStack() as stack:
        def read(name):
            f = stack.enter_context((folder / (name + ".jsonl")).open(encoding="utf-8"))
            return map(json.loads, f)

        streams = {name: read(name) for name in ("train", "validation")}
        for meta in read("provenance"):
            row = next(streams[meta["split"]], None)
            check(row and prompt_hash(row) == meta["prompt_sha256"], "FIM attribution mismatch")
            yield row, meta
        check(all(next(s, None) is None for s in streams.values()), "Uncredited FIM rows")


def select(previous, public, length, validation_size=512):
    old, new = defaultdict(list), defaultdict(list)
    seen, owners = set(), set()
    validation = []
    excluded = Counter()
    for row, meta in previous:
        old[length(row)].append((row, meta))
        seen.add(normalized(row))
        owners.add(owner(meta))
    for row, meta in public:
        key = normalized(row)
        if key in seen:
            excluded["normalized_duplicate"] += 1
            continue
        seen.add(key)
        if meta["split"] == "validation":
            if owner(meta) not in owners:
                validation.append((row, meta))
        else:
            new[length(row)].append((row, meta))

    train, retained = [], {}
    for count, pool in sorted(old.items()):
        fresh = sorted(new[count], key=order)[:len(pool)]
        train.extend(fresh)
        deficit = len(pool) - len(fresh)
        if deficit:
            retained[count] = deficit
            train.extend(sorted(pool, key=order)[:deficit])
    train.sort(key=order)
    validation = sorted(validation, key=order)[:validation_size]
    check(len(validation) == validation_size, "Insufficient loss validation rows")
    check(len({normalized(r) for r, _ in train + validation}) == len(train) + len(validation),
          "Duplicate normalized prompt")
    owners.update(owner(m) for _, m in train)
    check(owners.isdisjoint(owner(m) for _, m in validation), "Owner overlap")
    return train, validation, retained, excluded


def write_split(folder, name, pairs, length):
    stats = dict(rows=len(pairs), projects=len({m["repository"].casefold() for _, m in pairs}),
                 owners=len({owner(m) for _, m in pairs}))
    for key in ("licenses", "tasks", "lengths", "sources"):
        stats[key] = Counter()
    with (
        (folder / f"{name}.jsonl").open("x", encoding="utf-8") as rows,
        (folder / f"{name}-index.jsonl").open("x", encoding="utf-8") as index,
    ):
        for line, (row, meta) in enumerate(pairs, 1):
            source = "G06" if "pair_id" in meta else "OpenInline-FIM"
            count = length(row)
            rows.write(as_json(row))
            index.write(as_json(dict(line=line, source=source, tokens=count, metadata=meta)))
            stats["licenses"][meta["license"].lower()] += 1
            stats["tasks"][meta.get("task", "G06-" + str(meta.get("kind")))] += 1
            stats["lengths"][count] += 1
            stats["sources"][source] += 1
    return stats


def verify(folder):
    checked(folder / "audit.json", AUDIT)
    files = json.loads((folder / "audit.json").read_bytes())["files"]
    for name, digest in files.items():
        checked(folder / name, digest)
    return files["study.json"]


def build(folder):
    verify_manifests()
    previous = DATA / RECIPES["go"]
    public = DATA / "fim/go-dev"
    checked(previous / "train.jsonl", expected("go")["train"])
    checked(previous / "train-index.jsonl", INDEX)
    check_import(public, IMPORT, "go")
    path = SOURCES / "qwen/tokenizer.json"
    checked(path, sources()["qwen"]["files"]["tokenizer.json"])
    tokenizer = Tokenizer.from_file(str(path))

    def length(row):
        return len(tokenizer.encode(row["completion"], add_special_tokens=False).ids)

    train, validation, kept, excluded = select(original(previous), imported(public), length)
    stats = {
        "train": write_split(folder, "train", train, length),
        "validation": write_split(folder, "validation", validation, length),
    }
    freeze(folder)
    audit = dict(
        stats=stats, retained_by_length=kept, excluded=excluded, public_import=IMPORT,
        g06_index=INDEX, g06_train=expected("go")["train"], source=RELEASE,
        files={f.name: file_hash(f) for f in folder.iterdir()},
    )
    (folder / "audit.json").write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n")
    verify(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("prepare", "verify"))
    args = parser.parse_args()
    if args.action == "verify":
        verify(FOLDER)
    else:
        check(not FOLDER.exists(), f"Already exists: {FOLDER}")
        with tempfile.TemporaryDirectory(dir=DATA) as tmp:
            study = Path(tmp) / "study"
            study.mkdir()
            build(study)
            study.rename(FOLDER)
    print("Verified G07 study and attribution", FOLDER, AUDIT)


if __name__ == "__main__":
    main()
