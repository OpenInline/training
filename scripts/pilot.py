"""Data and update planning for one pass of the Go FIM pilot. No model execution."""

import json
import math
import random
import tomllib
from collections import Counter, defaultdict
from dataclasses import dataclass

from common import (
    MANIFESTS,
    PILOT,
    SOURCES,
    check,
    checked,
    model_dir,
    sha,
    sources,
    table,
)
from license_screen import file_risk, legal_index, repository_risk
from prepare import guard_tokens, read_files, render
from tokenizers import Tokenizer

PROJECTIONS = {
    **dict.fromkeys(("q_proj", "k_proj", "v_proj", "o_proj"), "self_attn"),
    **dict.fromkeys(("gate_proj", "up_proj", "down_proj"), "mlp"),
}


def read_config(path):
    with path.open("rb") as f:
        config = tomllib.load(f)
    check(set(config) == {"adapter", "run"}, "Expected [adapter] and [run]")
    adapter, run = config["adapter"], config["run"]
    check(
        set(adapter) == {"rank", "alpha", "last_layers", "projections"},
        "Unexpected adapter settings",
    )
    check(
        set(run)
        == {
            "seed",
            "microbatch",
            "updates",
            "warmup",
            "peak_lr",
            "min_lr_ratio",
            "max_grad_norm",
            "validate_every",
            "device",
        },
        "Unexpected run settings",
    )
    for name in (
        "rank",
        "alpha",
        "last_layers",
        "microbatch",
        "updates",
        "warmup",
        "validate_every",
        "seed",
    ):
        n = (adapter | run)[name]
        check(type(n) is int and n > 0, f"Expected a positive integer for {name}")
    check(adapter["last_layers"] <= 28, "Requested adapter exceeds Qwen decoder depth")
    targets = adapter["projections"]
    check(
        isinstance(targets, list)
        and all(isinstance(name, str) for name in targets)
        and len(set(targets)) == len(targets)
        and set() < set(targets) <= PROJECTIONS.keys(),
        "Choose distinct Qwen attention or MLP projections",
    )
    check(run["warmup"] < run["updates"], "Warmup must end before the final update")
    check(0 < run["min_lr_ratio"] <= 1, "Invalid learning rate floor")
    for key in ("peak_lr", "max_grad_norm"):
        check(math.isfinite(run[key]) and run[key] > 0, f"Invalid {key}")
    check(run["device"] in ("mps", "cuda", "cpu"), "Unknown device")
    return config


def validation_pairs():
    # Require each gap to be in the frozen validation manifest AND the holdout index.
    spec = sources()["fix"]
    for name, digest in spec["validation_files"].items():
        checked(SOURCES / "fix" / name, digest)
    protected = defaultdict(set)
    for item in table(MANIFESTS / "holdouts.tsv"):
        protected[item["field"]].add(item["sha256"])
    rows = table(MANIFESTS / "validation.tsv")
    check(
        len(rows) == len({r["prompt_sha256"] for r in rows}) == 453,
        "Unexpected validation membership",
    )
    meta, evidence = legal_index()
    files = {}
    for split in ("train", "validation"):
        ids = {r["pair_id"] for r in rows if r["split"] == split}
        files[split] = read_files(ids, split=split)
    pairs = []
    for gap in rows:
        split = gap["split"]
        row = files[split][gap["pair_id"]]
        key = row["repository"], row["commit"]
        source, lic = row["output_content"], row["license"]
        check(
            sha(source.encode()) == row["fixed_content_sha256"], "Bad validation source"
        )
        risk = repository_risk(meta.get(key), evidence.get(key, []), lic, split=split)
        risk = risk or file_risk(row["path"], source, lic)
        check(not risk, f"Review validation source {gap['pair_id']}: {risk}")
        prompt, target = render(source, int(gap["offset"]), int(gap["length"]))
        check(
            sha(prompt.encode()) == gap["prompt_sha256"]
            and sha(target.encode()) == gap["completion_sha256"],
            "Validation render changed",
        )
        for field, digest in (
            ("repo", sha(key[0].lower().encode())),
            ("cluster", sha(str(row["near_cluster_id"]).encode())),
            ("file", row["fixed_content_sha256"]),
            ("prompt", gap["prompt_sha256"]),
        ):
            check(digest in protected[field], f"Unreserved validation {field}")
        pairs.append((prompt, target))
    return pairs


@dataclass(frozen=True)
class Example:
    prompt: list[int]
    target: list[int]

    def __len__(self):
        return len(self.prompt) + len(self.target)


def encode(tok, pairs):
    eos = tok.token_to_id("<|endoftext|>")
    check(eos == 151643, "Incorrect EOS")
    examples = []
    for start in range(0, len(pairs), 128):
        texts = [s for pair in pairs[start : start + 128] for s in pair]
        ids = tok.encode_batch(texts, add_special_tokens=False)
        examples.extend(
            Example(p.ids, t.ids + [eos])
            for p, t in zip(ids[::2], ids[1::2], strict=True)
        )
    return examples


def datasets():
    # The caller has already rebuilt and checked the immutable training files.
    tok = Tokenizer.from_file(str(model_dir() / "tokenizer.json"))
    with (PILOT / "train.jsonl").open(encoding="utf-8") as f:
        train = [(r["prompt"], r["completion"]) for r in map(json.loads, f)]
    valid = validation_pairs()
    check(
        len(train) == 6000
        and not {p for p, _ in train}.intersection(p for p, _ in valid),
        "Unexpected pilot size or overlapping prompts",
    )
    guard_tokens(tok, valid)
    return encode(tok, train), encode(tok, valid)


def batches(rows, size):
    indices = sorted(range(len(rows)), key=lambda i: len(rows[i]))
    return [indices[j : j + size] for j in range(0, len(indices), size)]


def target_count(rows, group):
    return sum(len(rows[i].target) for batch in group for i in batch)


def plan(rows, run):
    # Adapted from the 3B pilot: minimize padding before balancing supervised tokens.
    micro = batches(rows, run["microbatch"])
    steps = run["updates"]
    check(0 < steps <= len(micro), "Too many updates for the number of microbatches")
    groups = [[] for _ in range(steps)]
    totals = [0] * steps
    for batch in sorted(micro, key=lambda b: -target_count(rows, [b])):
        j = totals.index(min(totals))
        groups[j].append(batch)
        totals[j] += target_count(rows, [batch])
    random.Random(run["seed"]).shuffle(groups)
    counts = Counter(i for group in groups for batch in group for i in batch)
    check(all(groups) and counts == Counter(range(len(rows))), "Invalid epoch coverage")
    return groups


def learning_rate(run, step):
    warmup = run["warmup"]
    progress = max(0, step - warmup) / (run["updates"] - warmup)
    floor = run["min_lr_ratio"]
    cosine = floor + (1 - floor) * (1 + math.cos(math.pi * progress)) / 2
    return run["peak_lr"] * min(step / warmup, 1) * cosine
