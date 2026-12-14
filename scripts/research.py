"""Preflight by default. Opt into paired objectives and planned pauses on frozen studies."""

import argparse
from pathlib import Path
import json
import platform

from common import SIZES, check, file_hash, sha, unique_fields
from pilot import target_count
from study import groups_hash
from experiment import prepare
from objectives import MODES, read_objective
from pause import validate
from train import fit


def read_order(path, pin, run, rows):
    payload = path.read_bytes()
    check(sha(payload) == pin, "Order digest mismatch")
    plan = json.loads(payload, object_pairs_hook=unique_fields)
    settings = {
        k: run[k] for k in ("microbatch", "updates", "seed", "warmup", "validate_every")
    }
    check(
        plan.keys() == {"settings", "updates", "zero_based"}
        and plan["zero_based"] is True
        and plan["settings"] == settings,
        "Order settings changed",
    )
    groups = plan["updates"]
    check(
        isinstance(groups, list) and len(groups) == run["updates"], "Wrong update count"
    )
    indices = []
    for group in groups:
        check(isinstance(group, list) and group, "Empty update")
        for batch in group:
            check(
                isinstance(batch, list)
                and 0 < len(batch) <= run["microbatch"]
                and all(type(i) is int for i in batch),
                "Invalid microbatch",
            )
            indices.extend(batch)
    check(
        sorted(indices) == list(range(len(rows))),
        "Order must cover each training row once",
    )
    return groups


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--size", choices=SIZES, default="7b", help="Qwen2.5-Coder Base size (default: 7b)"
    )
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--study-sha256", required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--initialization-seed", type=int)
    parser.add_argument("--objective", choices=MODES, default="plain")
    parser.add_argument("--pairs", type=Path)
    parser.add_argument("--pairs-sha256")
    order = parser.add_mutually_exclusive_group()
    order.add_argument("--order", nargs=2, metavar=("ORDER_JSON", "SHA256"))
    order.add_argument(
        "--match-plan", nargs=3, metavar=("CONTROL", "STUDY_PIN", "GROUPS_PIN")
    )
    parser.add_argument("--stage-batches", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--until", type=int)
    parser.add_argument("--resume", nargs=2, metavar=("STEP", "PAUSE_SHA256"))
    parser.add_argument("--execute", action="store_true")
    a = parser.parse_args(argv)
    check(
        a.initialization_seed is None or 0 < a.initialization_seed < 2**63,
        "Invalid seed",
    )
    check(not (a.execute or a.resume) or a.output, "Specify an output directory")
    check(
        not a.output or bool(a.resume) == a.output.exists(),
        "Fresh runs need a new directory, resumes need an existing one",
    )
    cfg, t, v, groups, report = prepare(
        "markdown",
        a.size,
        a.config,
        study=a.study,
        study_sha256=a.study_sha256,
        stage=a.stage_batches,
        match=a.match_plan,
    )
    obj = read_objective(
        a.objective, a.study, report["inputs"], t, a.pairs, a.pairs_sha256
    )
    run = cfg["run"]
    if a.order:
        groups = read_order(Path(a.order[0]), a.order[1], run, t)
        totals = [target_count(t, g) for g in groups]
        report.update(
            order_sha256=a.order[1],
            groups_sha256=groups_hash(groups),
            microbatches=sum(map(len, groups)),
            train_targets=sum(totals),
            min_targets_per_update=min(totals),
            max_targets_per_update=max(totals),
        )
    report.update(
        auxiliary_slots=sum(
            2 * max(len(t[i].prompt), len(t[j].prompt)) for i, j in obj.partners.items()
        ),
        initialization_seed=a.initialization_seed or run["seed"],
        objective=a.objective,
        pairs_sha256=a.pairs_sha256,
        unresolved_rows=len(obj.unresolved),
        partners=len(obj.partners),
        platform=platform.platform(),
        python=platform.python_version(),
        implementation={
            p.name: file_hash(p) for p in sorted(Path(__file__).parent.glob("*.py"))
        },
    )
    last = a.until if a.until is not None else len(groups)
    first = 0
    resume = None
    if a.resume:
        first = int(a.resume[0])
        check(first > 0 and first % run["validate_every"] == 0, "Invalid resume step")
        resume = first, a.resume[1]
    check(
        first < last <= len(groups)
        and (last == len(groups) or last % run["validate_every"] == 0),
        "Invalid validation boundary",
    )
    if resume:
        validate(a.output, report, *resume)
    print(json.dumps(dict(run=report, next_step=first + 1, until=last), indent=2))
    if not a.execute:
        print("Preflight only. No training.")
        return
    check(report["device_available"], "Requested device unavailable")
    return fit(
        cfg, t, v, groups, report, a.output, objective=obj, until=last, resume=resume
    )


if __name__ == "__main__":
    main()
