"""Freeze the identities of two local research splits without loading a model."""

import argparse
import json
from collections import Counter
from pathlib import Path

from common import check, file_hash, sha, unique_fields
from corpus import check_splits
from pilot import encode
from prepare import MIDDLE, PREFIX, SUFFIX, guard_tokens

SPLITS = ("train", "validation")
STOPS = ("intact", "missing", "conflict")


def read_split(payload):
    pairs, kinds = [], Counter()
    for number, line in enumerate(
        payload.decode("utf-8").removesuffix("\n").split("\n"), 1
    ):
        row = json.loads(line, object_pairs_hook=unique_fields)
        check(
            isinstance(row, dict)
            and row.keys() == {"prompt", "completion", "kind"}
            and all(isinstance(x, str) for x in row.values()),
            f"Invalid fields at row {number}",
        )
        prompt, target, kind = row["prompt"], row["completion"], row["kind"]
        check(
            prompt.startswith(PREFIX)
            and prompt.endswith(MIDDLE)
            and prompt.count(SUFFIX) == 1
            and all(prompt.count(marker) == 1 for marker in (PREFIX, MIDDLE))
            and prompt[len(PREFIX) : -len(MIDDLE)].replace(SUFFIX, "").strip(),
            f"Invalid FIM prompt at row {number}",
        )
        check(
            (kind == "answer" and target.strip()) or (kind in STOPS and target == ""),
            f"Expected an answer or an explicit empty stop at row {number}",
        )
        kinds[kind] += 1
        pairs.append((prompt, target))
    check(kinds["answer"] > 0, "Each split needs supported answers")
    return pairs, dict(kinds)


def inspect_splits(folder, expected=None):
    rows, manifest = {}, {}
    for split in SPLITS:
        data = (folder / f"{split}.jsonl").read_bytes()
        digest = sha(data)
        if expected is not None:
            check(
                expected.get(split, {}).get("sha256") == digest, f"Changed {split} data"
            )
        rows[split], counts = read_split(data)
        manifest[split] = {"sha256": digest, "counts": counts}
    check_splits(rows)
    return rows, manifest


def freeze(folder):
    _, manifest = inspect_splits(folder)
    path = folder / "study.json"
    with path.open("x", encoding="utf-8") as stream:
        print(json.dumps(manifest, indent=2, sort_keys=True), file=stream)
    return file_hash(path)


def load_study(folder, pin, tokenizer):
    payload = (folder / "study.json").read_bytes()
    check(sha(payload) == pin, "Study manifest SHA-256 mismatch")
    manifest = json.loads(payload, object_pairs_hook=unique_fields)
    check(
        isinstance(manifest, dict)
        and set(manifest) == set(SPLITS)
        and all(isinstance(m, dict) for m in manifest.values()),
        "Invalid study manifest",
    )
    rows, verified = inspect_splits(folder, manifest)
    check(manifest == verified, "Unexpected study row counts or fields")
    splits = {}
    for name, pairs in rows.items():
        guard_tokens(tokenizer, pairs, allow_stops=True)
        examples = encode(tokenizer, pairs)
        check(all(len(x.target) <= 24 for x in examples), "Oversize Markdown target")
        splits[name] = examples
    return (
        splits["train"],
        splits["validation"],
        {"study_sha256": pin, "splits": verified},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("folder", type=Path)
    print(freeze(parser.parse_args().folder))
