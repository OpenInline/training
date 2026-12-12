"""Check a frozen recipe and its base. Only --execute starts training."""

import argparse
import json
from importlib.metadata import version
from pathlib import Path

from common import (
    DATA,
    ROOT,
    SIZES,
    check,
    checked,
    file_hash,
    model_dir,
    model_spec,
    pins,
    verify_model,
)
from corpus import RECIPES, check_splits, expected
from pilot import encode, plan, read_config, target_count
from prepare import guard_tokens
from tokenizers import Tokenizer
from train import fit, model_plan, torch


def load_data(language, size):
    """Only the pinned train and validation splits are visible to the optimizer."""
    hashes = expected(language)
    folder = DATA / RECIPES[language]
    token = Tokenizer.from_file(str(model_dir(size) / "tokenizer.json"))
    result = {}
    raw = {}
    for split in ["train", "validation"]:
        path = folder / (split + ".jsonl")
        checked(path, hashes[split])
        with path.open(encoding="utf-8") as f:
            pairs = [(r["prompt"], r["completion"]) for r in map(json.loads, f)]
        guard_tokens(token, pairs)
        items = encode(token, pairs)
        if language == "markdown":
            check(all(len(x.target) <= 24 for x in items), "Oversize Markdown target")
        raw[split] = pairs
        result[split] = items
    check_splits(raw)
    return result["train"], result["validation"]


def prepare(language, size, config):
    verify_model(size)
    cfg = read_config(config)
    t, v = load_data(language, size)
    run = cfg["run"]
    groups = plan(t, run)
    totals = [target_count(t, g) for g in groups]
    available = {
        "mps": torch.backends.mps.is_available,
        "cuda": torch.cuda.is_available,
        "cpu": lambda: True,
    }
    spec = model_spec(size)
    report = dict(
        config=cfg,
        recipe=RECIPES[language],
        size=size,
        base=spec["repo_id"],
        model_revision=spec["revision"],
        device_available=available[run["device"]](),
        hashes=pins(),
        inputs=expected(language),
        config_sha256=file_hash(config),
        train_rows=len(t),
        validation_rows=len(v),
        updates=len(groups),
        microbatches=sum(map(len, groups)),
        train_targets=sum(totals),
        validation_targets=sum(len(x.target) for x in v),
        min_targets_per_update=min(totals),
        max_targets_per_update=max(totals),
        versions={
            p: version(p) for p in ("torch", "peft", "transformers", "tokenizers")
        },
        **model_plan(cfg["adapter"], size),
    )
    return cfg, t, v, groups, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("language", choices=RECIPES)
    parser.add_argument("--size", choices=SIZES, required=True)
    parser.add_argument(
        "--config", type=Path, help="Override adapter and optimizer settings"
    )
    parser.add_argument(
        "--output", type=Path, help="New run directory, required for --execute"
    )
    parser.add_argument("--execute", action="store_true")
    a = parser.parse_args(argv)
    if a.execute:
        check(a.output and not a.output.exists(), "Choose a new --output directory")
    config = a.config or ROOT / "configs" / (RECIPES[a.language] + ".toml")
    cfg, t, v, groups, report = prepare(a.language, a.size, config)
    print(json.dumps(report, indent=2), flush=True)
    if a.execute:
        check(report["device_available"], "Requested device unavailable")
        fit(cfg, t, v, groups, report, a.output)
    else:
        print("Preflight only. No training. Check device_available before launching.")


if __name__ == "__main__":
    main()
