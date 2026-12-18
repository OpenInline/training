"""Reconstruct the Go G09-C warm-up order from the verified public Go import."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

import g07
from common import DATA, MANIFESTS, check, checked
from fim import check_import

ORDER = MANIFESTS / "go-g09-warm.tsv"
ORDER_SHA = "2440bc754e3d398c30f553d3fd7f742193c0f2cd91115119cd0f3d737e30b452"
WARM_SHA = "80db99b53dc43fca7eb6546b7b02757e51f770baa2a08920e580ec6b3e024510"


def read_order(path):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source, delimiter="\t")
        check(next(reader, None) == ["step", "id"], "Expected step and id")
        order = [(int(step), key) for step, key in reader]
    expected = [i for i in range(1, 41) for _ in range(64 if i % 4 == 0 else 62)]
    check([step for step, _ in order] == expected, "Incorrect G09 update sizes or order")
    keys = {key for _, key in order}
    check(len(keys) == len(order), "Duplicate warm-up ID")
    check(all(re.fullmatch("[0-9a-f]{64}", k) for k in keys), "Invalid FIM ID")
    return order


def reconstruct(order, public, excluded):
    wanted = {key for _, key in order}
    selected = {}
    seen = set(excluded)
    for row, meta in public:
        key = meta["id"]
        if key not in wanted:
            continue
        check(meta["language"] == "go" and meta["split"] == "train", "Wrong FIM split")
        check(key not in selected, "Ambiguous warm-up ID")
        check(row["kind"] == "answer" and row["completion"].strip(), "Empty target")
        prompt = g07.normalized(row)
        check(prompt not in seen, "Repeated or overlapping prompt")
        seen.add(prompt)
        selected[key] = row
    check(selected.keys() == wanted, "Missing warm-up ID")
    for step, key in order:
        yield dict(selected[key], step=step)


def verify(public, study):
    checked(ORDER, ORDER_SHA)
    order = read_order(ORDER)
    check_import(public, g07.IMPORT, "go")
    g07.verify(study)
    excluded = set()
    for split in ("train", "validation"):
        with (study / f"{split}.jsonl").open(encoding="utf-8") as stream:
            excluded.update(g07.normalized(json.loads(line)) for line in stream)
    digest = hashlib.sha256()
    for item in reconstruct(order, g07.imported(public), excluded):
        # The historical warm-up used Python's default JSON separators and ASCII escapes.
        line = json.dumps(item, sort_keys=True, ensure_ascii=True) + "\n"
        digest.update(line.encode())
    check(digest.hexdigest() == WARM_SHA, "Warm-up digest mismatch")
    print(f"G09-C verified {len(order)} rows in 40 updates. SHA-256 {WARM_SHA}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, default=DATA / "fim/go-dev")
    parser.add_argument("--study", type=Path, default=g07.FOLDER)
    args = parser.parse_args()
    verify(args.public, args.study)
