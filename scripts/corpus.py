"""Prepare or independently verify the expanded training and evaluation inputs."""

import argparse
import json
import os
import tempfile
from collections import defaultdict
from pathlib import Path

from common import (
    DATA,
    MANIFESTS,
    SOURCES,
    check,
    checked,
    file_hash,
    sha,
    sources,
    table,
    verify_manifests,
    verify_sources,
)
from license_screen import legal_index
from pilot import validation_pairs
from prepare import (
    as_json,
    guard_tokens,
    read_files,
    render,
    validate_source,
    write_licenses,
)
from tokenizers import Tokenizer

RECIPES = {"go": "go-20k", "markdown": "markdown-10k"}


def go_exclusions():
    """Fingerprints from the 100 training gaps retired after the G04 review."""
    rows = table(MANIFESTS / "go-exclusions.tsv")
    return {
        field: {row[field] for row in rows}
        for field in (
            "pair_id",
            "file_hash",
            "cluster_hash",
            "function_hash",
            "prompt_hash",
        )
    }


def check_go_gap(excluded, gap, source, prompt_hash):
    fingerprints = {
        "pair_id": gap["pair_id"],
        "file_hash": source["fixed_content_sha256"],
        "cluster_hash": sha(str(source["near_cluster_id"]).encode()),
        "function_hash": gap["function_hash"],
        "prompt_hash": prompt_hash,
    }
    for field, value in fingerprints.items():
        check(value not in excluded[field], f"Excluded Go training gap ({field})")


def build_go(folder):
    verify_sources()
    excluded = go_exclusions()
    protected = defaultdict(set)
    for row in table(MANIFESTS / "holdouts.tsv"):
        protected[row["field"]].add(row["sha256"])
    records = {s: table(MANIFESTS / f"go-{s}.tsv") for s in ["train", "dev", "final"]}
    files = read_files({r["pair_id"] for part in records.values() for r in part})
    meta, legal = legal_index()
    for row in files.values():
        validate_source(row, protected, meta, legal)
    write_licenses(
        folder, {(r["repository"], r["commit"]) for r in files.values()}, legal
    )
    seen = set()
    splits = {"validation": validation_pairs()}
    for name, rows in records.items():
        part = set()
        pairs = []
        with (folder / f"{name}-index.jsonl").open(
            "w", encoding="utf-8", newline="\n"
        ) as out:
            for i, gap in enumerate(rows):
                r = files[gap["pair_id"]]
                keys = {
                    ("repository", r["repository"].lower()),
                    ("cluster", r["near_cluster_id"]),
                    ("file", r["fixed_content_sha256"]),
                    ("function", gap["function_hash"]),
                }
                check(not seen.intersection(keys), "Overlapping Go splits")
                part.update(keys)
                offset, length = int(gap["offset"]), int(gap["length"])
                prompt, target = render(r["output_content"], offset, length)
                ph = sha(prompt.encode())
                check(ph not in protected["prompt"], "Reserved editor prompt")
                if name == "train":
                    check_go_gap(excluded, gap, r, ph)
                pairs.append((prompt, target))
                provenance = {
                    k: r[k]
                    for k in (
                        "repository",
                        "commit",
                        "path",
                        "license",
                        "fixed_content_sha256",
                    )
                }
                out.write(
                    as_json(
                        dict(
                            provenance,
                            **gap,
                            id=i,
                            prompt_hash=ph,
                            completion_hash=sha(target.encode()),
                        )
                    )
                )
        seen.update(part)
        splits[name] = pairs
    return splits


def check_splits(splits):
    seen = set()
    for pairs in splits.values():
        prompts = {p for p, t in pairs}
        check(
            len(prompts) == len(pairs) and not prompts.intersection(seen),
            "Duplicate or overlapping prompts",
        )
        seen.update(prompts)


def expected(language):
    return json.loads((MANIFESTS / "expected.json").read_text())[language]


def build(language, folder):
    verify_manifests()
    tokenfile = SOURCES / "qwen/tokenizer.json"
    checked(tokenfile, sources()["qwen"]["files"]["tokenizer.json"])
    tok = Tokenizer.from_file(str(tokenfile))
    if language == "go":
        splits = build_go(folder)
    else:
        from md.dataset import build as build_markdown

        splits = build_markdown(folder)
    check_splits(splits)
    hashes = expected(language)
    check(splits.keys() == hashes.keys(), "Unexpected splits")
    stats = {}
    for name, pairs in splits.items():
        data = folder / (name + ".jsonl")
        with data.open("w", encoding="utf-8", newline="\n") as f:
            for p, t in pairs:
                f.write(as_json({"prompt": p, "completion": t}))
        checked(data, hashes[name])
        info = guard_tokens(tok, pairs)
        if language == "markdown":
            check(
                all(
                    len(t.ids) <= 23
                    for t in tok.encode_batch(
                        [a for _, a in pairs], add_special_tokens=False
                    )
                ),
                "Long Markdown answer",
            )
        stats[name] = dict(rows=len(pairs), sha256=hashes[name], **info)
    (folder / "summary.json").write_bytes(as_json(stats).encode())
    return stats


def prepare(language, verify=False):
    dest = DATA / RECIPES[language]
    if verify:
        check(dest.is_dir(), f"Missing prepared data in {dest}")
    else:
        DATA.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        folder = Path(tmp)
        stats = build(language, folder)
        if verify:
            for p in folder.iterdir():
                checked(dest / p.name, file_hash(p))
        else:
            dest.mkdir(exist_ok=True)
            for p in folder.iterdir():
                os.replace(p, dest / p.name)
    print("Verified" if verify else "Prepared", dest, as_json(stats))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", choices=RECIPES)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    prepare(args.language, args.verify)
