"""Rebuild the fixed Go pilot from the pinned source and code-free gap index."""
import json
import os
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("POLARS_MAX_THREADS", "4")
os.environ.setdefault("RAYON_NUM_THREADS", "4")
import polars as pl
from tokenizers import Tokenizer

from common import MANIFESTS, PILOT, SOURCES, check, checked, pins, sha, table, verify_manifests, verify_sources
from license_screen import file_risk, legal_index, repository_risk

MIX = {"block": 2000, "line": 1000, "fragment": 1000, "indented": 1000, "partial": 1000}
PREFIX, SUFFIX, MIDDLE = "<|fim_prefix|>", "<|fim_suffix|>", "<|fim_middle|>"
OUTPUTS = ("train.jsonl", "provenance.jsonl", "licenses.txt", "summary.json")


def as_json(item):
    return json.dumps(item, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"


def render(source, offset, length):
    """Match OpenInline responsive Qwen FIM without cross-file snippets."""
    end = offset + length
    check(0 <= offset < end <= len(source), "Gap is outside the source")
    before, after = source[:offset], source[end:]
    # Manifest offsets are Unicode characters. VS Code slices UTF-16 code units.
    line = before.rpartition("\n")[2]
    starting = all(ch.isalnum() or ch == "_" for ch in line.lstrip(" \t"))
    width = 4096 if starting else 3072
    left = before.encode("utf-16-le")[-2 * width:].decode("utf-16-le", "ignore")
    right = after.encode("utf-16-le")[:2048].decode("utf-16-le", "ignore")
    if right and len(right.encode("utf-16-le")) < 2048:
        right += "\n"
    match = re.search(r"(?:^|\n)([\t ]+)\Z", left)
    indent = match.group(1) if match else ""
    prompt = PREFIX + left.removesuffix(indent) + SUFFIX + right + MIDDLE
    return prompt, indent + source[offset:end]


def guard_tokens(tok, pairs, *, allow_stops=False):
    total_input = total_target = peak = 0
    markers = [tok.token_to_id(x) for x in (PREFIX, SUFFIX, MIDDLE)]
    check(markers == [151659, 151661, 151660] and tok.token_to_id("<|endoftext|>") == 151643,
          "Unexpected Qwen special tokens")
    special = set(tok.get_added_tokens_decoder())
    for start in range(0, len(pairs), 128):
        batch = pairs[start:start+128]
        encoded = tok.encode_batch([s for pair in batch for s in pair], add_special_tokens=False)
        for (prompt, target), a, b in zip(batch, encoded[::2], encoded[1::2], strict=True):
            ids, labels = a.ids, b.ids
            check([x for x in ids if x in special] == markers and not special.intersection(labels),
                  "Unexpected control token")
            check(tok.decode(ids, skip_special_tokens=False) == prompt and tok.decode(labels) == target,
                  "Tokenizer round-trip failed")
            size = len(ids) + len(labels) + 1
            check(labels or (allow_stops and target == ""), "Unexpected empty target")
            check(len(labels) <= 128 and size <= 2048, "Example exceeds pilot token budget")
            total_input += len(ids)
            total_target += len(labels) + 1
            peak = max(peak, size)
    return dict(prompt_tokens=total_input, target_tokens_including_eos=total_target,
                longest_sequence=peak)


def read_files(ids, *, split="train"):
    check(split in ("train", "validation"), "Unexpected upstream split")
    path = SOURCES / f"fix/examples/split={split}/data_0.parquet"
    records = (pl.scan_parquet(path, hive_partitioning=False)
               .filter(pl.col("pair_id").is_in(sorted(ids)))
               .select("pair_id", "repository", "commit", "path", "output_content",
                       "fixed_content_sha256", "license", "near_cluster_id")
               .collect())
    files = {r["pair_id"]: r for r in records.iter_rows(named=True)}
    check(len(records) == len(ids) and files.keys() == ids, "Missing or ambiguous source IDs")
    return files


def validate_source(row, protected, meta, evidence):
    name, commit, lic = row["repository"], row["commit"], row["license"]
    key = (name, commit)
    check(row["near_cluster_id"] is not None, "Missing source cluster")
    check(sha(name.lower().encode()) not in protected["repo"], "Reserved repository")
    check(sha(str(row["near_cluster_id"]).encode()) not in protected["cluster"], "Reserved cluster")
    check(row["fixed_content_sha256"] not in protected["file"], "Reserved source file")
    check(sha(row["output_content"].encode()) == row["fixed_content_sha256"], "Bad source hash")
    risk = repository_risk(meta.get(key), evidence.get(key, []), lic)
    risk = risk or file_risk(row["path"], row["output_content"], lic)
    check(not risk, f"Review {name}/{row['path']} ({risk})")


def write_licenses(folder, keys, evidence):
    counts = Counter()
    with (folder / "licenses.txt").open("wb") as f:
        for key in sorted(keys):
            for item in sorted(evidence[key], key=lambda x: x["path"]):
                counts[item["kind"]] += 1
                f.write(f"\n--- {item['source_url']} ({item['kind']}) ---\n".encode())
                f.write(item["content"] + b"\n")
    return dict(counts)


def build(folder):
    verify_manifests()
    verify_sources()
    protected = defaultdict(set)
    for r in table(MANIFESTS / "holdouts.tsv"):
        protected[r["field"]].add(r["sha256"])
    gaps = table(MANIFESTS / "pilot-6000.tsv")
    check(Counter(g["kind"] for g in gaps) == MIX, "Incorrect pilot composition")
    hashes = {g["prompt_sha256"] for g in gaps}
    check(len(hashes) == len(gaps) and not hashes & protected["prompt"],
          "Duplicate or reserved prompt")
    files = read_files({g["pair_id"] for g in gaps})
    meta, evidence = legal_index()
    for row in files.values():
        validate_source(row, protected, meta, evidence)
    keys = {(r["repository"], r["commit"]) for r in files.values()}
    legal = write_licenses(folder, keys, evidence)
    pairs, repos, licenses = [], Counter(), Counter()
    with (folder / "train.jsonl").open("w", encoding="utf-8", newline="\n") as data, \
         (folder / "provenance.jsonl").open("w", encoding="utf-8", newline="\n") as provenance:
        for i, gap in enumerate(gaps, 1):
            row = files[gap["pair_id"]]
            prompt, answer = render(row["output_content"], int(gap["offset"]), int(gap["length"]))
            check(sha(prompt.encode()) == gap["prompt_sha256"], f"Prompt drift at row {i}")
            check(sha(answer.encode()) == gap["completion_sha256"], f"Completion drift at row {i}")
            pairs.append((prompt, answer))
            repos[row["repository"].lower()] += 1
            licenses[row["license"]] += 1
            data.write(as_json(dict(prompt=prompt, completion=answer)))
            record = {k: v for k, v in row.items() if k != "output_content"}
            provenance.write(as_json({**record, **gap, "index": i}))
    check(max(repos.values()) <= 10, "Repository cap exceeded")
    tok = Tokenizer.from_file(str(SOURCES / "qwen/tokenizer.json"))
    result = dict(rows=len(gaps), repositories=len(repos), source_pairs=len(files),
                  categories=MIX, license_rows=dict(licenses), evidence=legal,
                  **guard_tokens(tok, pairs))
    (folder / "summary.json").write_bytes(as_json(result).encode())
    return result


def prepare():
    PILOT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=PILOT.parent) as tmp:
        folder = Path(tmp)
        summary = build(folder)
        for name in OUTPUTS:
            checked(folder / name, pins()[name])
        PILOT.mkdir(exist_ok=True)
        for name in OUTPUTS:
            os.replace(folder / name, PILOT / name)
    print("Prepared", PILOT, as_json(summary))


if __name__ == "__main__":
    prepare()
