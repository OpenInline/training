"""Compare existing R4 captures by brief, screen at 52 or apply both selectors."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

import numpy as np

from common import check, sha, unique_fields
from decisions import EOS, group_scores, margins, placements, read, score, select

STEPS = (0, 26, 52, 78, 104)


def summarize(panel, groups, pin, path):
    capture, digest = read(path)
    summary = score(panel, groups, pin, capture)
    replies = capture["responses"]
    stats = defaultdict(Counter)
    by_brief = defaultdict(list)
    for (brief, _), group in groups.items():
        counts = group_scores(panel["cases"], group, replies)
        stats[brief].update(counts)
        by_brief[brief].append(group)
        for k in ("missing", "conflict"):
            if all(replies[group[t]]["first_token_id"] != EOS for t in ("a", "b")):
                stats[brief][k + "_selective"] += counts[k + "_eos"]
    aggregate = summary["all"]["counts"]
    for k in ("missing_selective", "conflict_selective"):
        aggregate[k] = sum(x[k] for x in stats.values())
    aggregate["briefs"] = sum(
        x["missing_triple"] + x["conflict_triple"] > 0 for x in stats.values()
    )
    rates = {}
    for b, c in stats.items():
        rate = {
            k: c[k] / 8
            for k in (
                "open_exact",
                "open_visible",
                "open_false_silence",
                "open_wrong_visible",
            )
        }
        rate["intact_eos"] = c["intact_eos"] / 4
        for kind in ("missing", "conflict"):
            for suffix in ("eos", "triple", "selective"):
                key = kind + "_" + suffix
                rate[key] = c[key] / 2
        rate["successful_brief"] = int(c["missing_triple"] + c["conflict_triple"] > 0)
        rate["matched_auc"] = margins(by_brief[b], replies)["unresolved"]["matched"]
        rate["unresolved_stops"] = (c["missing_eos"] + c["conflict_eos"]) / 4
        for key, states in (
            ("open_margin", ("a", "b")),
            ("unresolved_margin", ("missing", "conflict")),
        ):
            rate[key] = (
                sum(
                    replies[group[state]]["eos_margin"]
                    for group in by_brief[b]
                    for state in states
                )
                / 4
            )
        rate["gap"] = rate["unresolved_margin"] - rate["open_margin"]
        rates[b] = rate
    return (
        dict(
            run=capture["run"],
            step=capture["step"],
            sha256=digest,
            counts=aggregate,
            auc=summary["all"]["auc"],
        ),
        rates,
    )


def bootstrap(pairs, draws=20000):
    """First average paired, within-start differences. Sample whole briefs only."""
    check(pairs, "No paired data")
    ids = sorted(pairs[0][0])
    keys = sorted(pairs[0][0][ids[0]])
    delta = []
    for left, right in pairs:
        check(sorted(left) == sorted(right) == ids, "Mismatched briefs")
        delta.append([[right[i][k] - left[i][k] for k in keys] for i in ids])
    means = np.mean(delta, axis=0)
    samples = np.random.default_rng(702).integers(0, len(ids), (draws, len(ids)))
    weights = np.array([np.bincount(row, minlength=len(ids)) for row in samples]) / len(
        ids
    )
    lo, hi = np.percentile(weights @ means, [2.5, 97.5], axis=0)
    return {
        k: dict(
            change=float(means[:, j].mean()), lower=float(lo[j]), upper=float(hi[j])
        )
        for j, k in enumerate(keys)
    }


def advise(a, b):
    """Review suggestions at step 52. Never infer a stopped arm's endpoint."""
    if b["open_visible"] < 360:
        return "review-stop"
    if (
        a["open_exact"] - b["open_exact"] >= 48
        and a["open_visible"] - b["open_visible"] >= 24
    ):
        rescue = (
            b["matched_auc"] - a["matched_auc"] >= 0.03
            or b["briefs"] > a["briefs"]
            or all(b[k] > a[k] for k in ("missing_selective", "conflict_selective"))
        )
        return "review-continue" if rescue else "review-stop"
    if (
        b["open_visible"] < 456
        or b["missing_triple"] + b["conflict_triple"] == 0
        or a["open_exact"] - b["open_exact"] >= 24
    ):
        return "review-continue"
    return "continue"


def secondary(scores, losses):
    check(scores.keys() == losses.keys() == set(STEPS), "Need every scheduled step")
    ranks = {}
    for step, c in scores.items():
        loss = losses[step]
        check(
            type(loss) in (int, float) and math.isfinite(loss) and loss >= 0,
            "Invalid validation loss",
        )
        if (
            c["open_exact"] >= 317
            and c["open_visible"] >= 456
            and c["intact_eos"] >= 230
            and loss <= 1.95
        ):
            m, u = c["missing_triple"], c["conflict_triple"]
            ranks[step] = (
                min(m, u),
                c["briefs"],
                m + u,
                min(c["missing_selective"], c["conflict_selective"]),
                c["open_exact"],
                c["four_open"],
                -step,
            )
    return dict(eligible=sorted(ranks), choice=max(ranks, key=ranks.get, default=None))


def run(args):
    panel, pin = read(args.panel)
    check(pin == args.sha256 and panel["protocol"] == "r4", "Expected pinned R4 panel")
    groups = placements(panel)
    check(len(groups) == 120, "Expected 60 R4 briefs")
    result = dict(panel_sha256=pin, partition=panel["partition"])
    if args.action != "compare":
        check(panel["partition"] == "selection", "Selection panel required")

    def load(path):
        return summarize(panel, groups, pin, path)

    if args.action == "select":
        scores = {}
        run_name = None
        for path in args.captures:
            rec, _ = load(path)
            check(
                run_name in (None, rec["run"]) and rec["step"] not in scores,
                "Mixed or duplicate checkpoints",
            )
            run_name = rec["run"]
            scores[rec["step"]] = rec
        data = args.metrics.read_bytes()
        check(sha(data) == args.metrics_sha256, "Changed metrics")
        losses = {}
        for line in data.splitlines():
            r = json.loads(line, object_pairs_hook=unique_fields)
            if "validation_loss" in r:
                step = r["step"]
                check(
                    type(step) is int and step not in losses,
                    "Invalid or duplicate loss step",
                )
                losses[step] = r["validation_loss"]
        counts = {s: r["counts"] for s, r in scores.items()}
        result.update(
            scores=scores,
            metrics_sha256=sha(data),
            losses=losses,
            original=select(
                "r4", {s: {"all": {"counts": c}} for s, c in counts.items()}
            ),
            secondary=secondary(counts, losses),
        )
        return result
    effects = []
    comparisons = []
    seen = set()
    step = None
    for left, right in args.pair:
        a, base = load(left)
        b, trial = load(right)
        check(
            a["step"] == b["step"] and step in (None, a["step"]),
            "Compare the same step",
        )
        step = a["step"]
        check(
            a["run"] != b["run"] and not ({a["run"], b["run"]} & seen),
            "Expected distinct runs",
        )
        seen.update((a["run"], b["run"]))
        effects.append((base, trial))
        row = dict(control=a, candidate=b)
        if args.action == "screen":
            check(step == 52, "Screen only at step 52")

            def features(q):
                return dict(q["counts"], matched_auc=q["auc"]["unresolved"]["matched"])

            row["advice"] = advise(features(a), features(b))
        comparisons.append(row)
    result.update(
        comparisons=comparisons,
        draws=20000,
        seed=702,
        unit="brief",
        candidate_minus_control=bootstrap(effects),
    )
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("screen", "compare", "select"):
        p = sub.add_parser(name, allow_abbrev=False)
        p.add_argument("panel", type=Path)
        p.add_argument("--sha256", required=True)
        if name == "select":
            p.add_argument("--metrics", type=Path, required=True)
            p.add_argument("--metrics-sha256", required=True)
            p.add_argument("captures", nargs=5, type=Path)
        else:
            p.add_argument(
                "--pair",
                nargs=2,
                action="append",
                type=Path,
                metavar=("CONTROL", "CANDIDATE"),
                required=True,
            )
    print(json.dumps(run(parser.parse_args(argv)), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
