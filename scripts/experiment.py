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
from fim import LANGUAGES, check_import
from pilot import encode, plan, read_config, target_count
from prepare import guard_tokens
from study import groups_hash, load_study, matched_plan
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


def prepare(
    language,
    size,
    config,
    *,
    study=None,
    study_sha256=None,
    stage=False,
    match=None,
    fim=None
):
    check(match is None or study is not None, "--match-plan requires --study")
    verify_model(size)
    cfg = read_config(config)
    if fim is not None:
        check(
            study is None and study_sha256 and not match, "Expected a pinned FIM import"
        )
        pin = check_import(fim, study_sha256, language)
        tokenizer = Tokenizer.from_file(str(model_dir(size) / "tokenizer.json"))
        t, v, inputs = load_study(fim, pin, tokenizer, markdown=language == "markdown")
        inputs["import_sha256"] = study_sha256
        recipe = "openinline-fim-" + language
    elif study is None:
        check(study_sha256 is None, "Missing --study")
        t, v = load_data(language, size)
        recipe, inputs = RECIPES[language], expected(language)
    else:
        check(
            language == "markdown" and study_sha256, "Expected a pinned Markdown study"
        )
        tokenizer = Tokenizer.from_file(str(model_dir(size) / "tokenizer.json"))
        t, v, inputs = load_study(study, study_sha256, tokenizer)
        recipe = "local-markdown-study"
    run = cfg["run"]
    if match is None:
        groups = plan(t, run)
    else:
        groups, inputs["control"] = matched_plan(match, tokenizer, t, inputs, run)
    totals = [target_count(t, g) for g in groups]
    available = {
        "mps": torch.backends.mps.is_available,
        "cuda": torch.cuda.is_available,
        "cpu": lambda: True,
    }
    spec = model_spec(size)
    report = dict(
        config=cfg,
        recipe=recipe,
        stage_batches=stage,
        groups_sha256=groups_hash(groups),
        size=size,
        base=spec["repo_id"],
        model_revision=spec["revision"],
        device_available=available[run["device"]](),
        hashes=pins(),
        inputs=inputs,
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
    parser.add_argument("language", choices=LANGUAGES)
    parser.add_argument("--size", choices=SIZES, required=True)
    parser.add_argument(
        "--config", type=Path, help="Override adapter and optimizer settings"
    )
    parser.add_argument(
        "--output", type=Path, help="New run directory, required for --execute"
    )
    parser.add_argument("--execute", action="store_true")
    parser.add_argument(
        "--study", type=Path, help="Local labeled Markdown study directory"
    )
    parser.add_argument("--fim", type=Path, help="Development import directory")
    parser.add_argument(
        "--study-sha256", help="SHA-256 of study.json or, for --fim, import.json"
    )
    parser.add_argument(
        "--stage-batches",
        action="store_true",
        help="Keep all collated inputs on the training device",
    )
    parser.add_argument(
        "--match-plan",
        nargs=3,
        metavar=("CONTROL_DIR", "STUDY_SHA256", "GROUPS_SHA256"),
        help="Reuse a pinned Markdown control's optimizer groups by row position",
    )
    a = parser.parse_args(argv)
    check(a.match_plan is None or a.study, "--match-plan requires --study")
    check(a.language in RECIPES or a.fim, "This language requires --fim")
    if a.fim is not None:
        check(
            a.config and a.study_sha256 and not a.study,
            "Provide --fim, --config and --study-sha256 together",
        )
    elif a.study is not None or a.study_sha256 is not None:
        check(
            a.language == "markdown" and a.config and a.study and a.study_sha256,
            "Provide markdown, --config, --study and --study-sha256 together",
        )
    if a.execute:
        check(a.output and not a.output.exists(), "Choose a new --output directory")
    config = a.config or ROOT / "configs" / (RECIPES[a.language] + ".toml")
    cfg, t, v, groups, report = prepare(
        a.language,
        a.size,
        config,
        study=a.study,
        study_sha256=a.study_sha256,
        stage=a.stage_batches,
        match=a.match_plan,
        fim=a.fim,
    )
    print(json.dumps(report, indent=2), flush=True)
    if a.execute:
        check(report["device_available"], "Requested device unavailable")
        fit(cfg, t, v, groups, report, a.output)
    else:
        print("Preflight only. No training. Check device_available before launching.")


if __name__ == "__main__":
    main()
