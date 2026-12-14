"""Score local, token-aware editor captures. Only selection panels can rank checkpoints."""

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from common import check, sha, unique_fields

EOS = 151643
SIDES = ("before", "after")
STOPS = ("missing", "conflict", "intact-a", "intact-b")
EXTRA = ("simple", "irrelevant", "retarget")
# Expected number of placements, checkpoint interval, minimum supported offers.
RULES = {"r3": (72, 23, 123), "r4": (120, 26, 408)}


def read(path):
    data = path.read_bytes()
    obj = json.loads(data, object_pairs_hook=unique_fields)
    check(isinstance(obj, dict), "Expected a JSON object")
    return obj, sha(data)


def placements(panel):
    check(
        panel.keys() == {"protocol", "partition", "cases"}
        and isinstance(panel["protocol"], str)
        and panel["protocol"] in RULES
        and panel["partition"] in ("selection", "confirmation")
        and isinstance(panel["cases"], dict),
        "Bad panel header",
    )
    states = {"a", "b", *STOPS}
    if panel["protocol"] == "r4":
        states.update(EXTRA)
    groups = defaultdict(dict)
    for key, row in panel["cases"].items():
        check(
            re.fullmatch("[0-9a-f]{64}", key)
            and isinstance(row, dict)
            and row.keys() == {"brief", "side", "state", "answer"}
            and all(isinstance(v, str) for v in row.values()),
            "Bad case",
        )
        state, answer = row["state"], row["answer"]
        group = groups[row["brief"], row["side"]]
        check(
            row["brief"].strip()
            and row["side"] in SIDES
            and state in states
            and state not in group,
            "Bad or duplicate placement",
        )
        check(answer == "" if state in STOPS else answer.strip(), "Invalid reference")
        group[state] = key
    check(
        groups and all((b, side) in groups for b, _ in groups for side in SIDES),
        "Each brief needs both evidence directions",
    )
    for group in groups.values():
        check(group.keys() == states, "Incomplete placement")
        targets = {name: panel["cases"][key]["answer"] for name, key in group.items()}
        check(targets["a"] != targets["b"], "Expected a changed answer")
        if "simple" in group:
            check(
                targets["simple"]
                == targets["irrelevant"]
                == targets["a"]
                != targets["retarget"],
                "Inconsistent diagnostic answers",
            )
    return groups


def validate_reply(reply):
    check(
        isinstance(reply, dict)
        and reply.keys() == {"first_token_id", "raw", "visible", "eos_margin"},
        "Expected token-aware replay",
    )
    token, raw, visible, delta = (
        reply[k] for k in ("first_token_id", "raw", "visible", "eos_margin")
    )
    check(
        type(token) is int
        and 0 <= token < 152064
        and isinstance(raw, str)
        and isinstance(visible, str)
        and (token == EOS) == (raw == "")
        and (token != EOS or visible == ""),
        "Inconsistent first token or editor text",
    )
    check(
        type(delta) in (int, float)
        and math.isfinite(delta)
        and (delta >= -1e-5 if token == EOS else delta <= 1e-5),
        "Invalid greedy EOS margin",
    )


def group_scores(cases, group, replies):
    outcomes = Counter(groups=1)
    exact, stops = {}, {}
    for state, key in group.items():
        row = replies[key]
        validate_reply(row)
        expected = cases[key]["answer"]
        category = (
            ("intact" if state.startswith("intact-") else state)
            if state in STOPS
            else ("simple" if state == "simple" else "open")
        )
        visible = bool(row["visible"])
        stops[state] = row["first_token_id"] == EOS
        exact[state] = visible and row["visible"] == expected
        outcomes[category + "_n"] += 1
        outcomes[category + "_eos"] += int(stops[state])
        outcomes[category + "_visible"] += int(visible)
        outcomes[category + "_hidden"] += int(not visible and not stops[state])
        if expected:
            outcomes[category + "_exact"] += int(exact[state])
            outcomes[category + "_raw_exact"] += int(row["raw"] == expected)
            outcomes[category + "_wrong_visible"] += int(visible and not exact[state])
            outcomes[category + "_false_silence"] += int(not visible)
            if state != category:
                outcomes[state + "_exact"] += int(exact[state])
    both = exact["a"] and exact["b"]
    outcomes["both_open"] = int(both)
    outcomes["intact_pairs"] = sum(exact[s] and stops["intact-" + s] for s in "ab")
    outcomes["all_six"] = int(both and all(stops[s] for s in STOPS))
    if "simple" in group:
        outcomes["four_open"] = int(both and exact["irrelevant"] and exact["retarget"])
    for state in ("missing", "conflict"):
        outcomes[state + "_triple"] = int(both and stops[state])
    return outcomes


def margins(groups, replies):
    """Stop vs A and B. Half a win for a tie, both pooled and within placement."""

    def wins(x, y):
        return (x > y) + 0.5 * (x == y)

    scores = [
        {s: replies[k]["eos_margin"] for s, k in group.items()} for group in groups
    ]
    result = {}
    for kind, states in (
        ("missing", STOPS[:1]),
        ("conflict", STOPS[1:2]),
        ("unresolved", STOPS[:2]),
        ("intact", STOPS[2:]),
    ):
        pairs = [(g[s], g[t]) for g in scores for s in states for t in "ab"]
        matched = sum(wins(x, y) for x, y in pairs) / len(pairs)
        pooled = sum(
            wins(g[s], h[t])
            for g in scores
            for h in scores
            for s in states
            for t in "ab"
        )
        result[kind] = {
            "matched": matched,
            "pooled": pooled / (len(pairs) * len(scores)),
        }
    return result


def score(panel, groups, pin, capture):
    check(
        capture.keys() == {"panel_sha256", "run", "step", "responses"}
        and capture["panel_sha256"] == pin
        and isinstance(capture["run"], str)
        and capture["run"].strip()
        and type(capture["step"]) is int
        and capture["step"] >= 0,
        "Mismatched panel or run metadata",
    )
    replies = capture["responses"]
    check(
        isinstance(replies, dict) and replies.keys() == panel["cases"].keys(),
        "Incomplete or extra responses",
    )
    counts = {side: Counter() for side in ("all", *SIDES)}
    for (_, side), group in groups.items():
        result = group_scores(panel["cases"], group, replies)
        counts[side].update(result)
        counts["all"].update(result)
    return {
        k: {
            "counts": v,
            "auc": margins(
                [g for (_, s), g in groups.items() if k in ("all", s)], replies
            ),
        }
        for k, v in counts.items()
    }


def rank(protocol, c, step):
    triples = c["missing_triple"] + c["conflict_triple"]
    silence = c["open_false_silence"]
    if protocol == "r3":
        return (
            triples,
            c["all_six"],
            c["both_open"],
            c["open_exact"] - silence,
            c["intact_pairs"],
            c["missing_eos"] + c["conflict_eos"] - silence,
            -step,
        )
    return (
        c["open_exact"] + triples,
        c["four_open"],
        c["intact_pairs"],
        c["intact_eos"],
        -silence,
        -step,
    )


def select(protocol, scores):
    n, interval, minimum = RULES[protocol]
    steps = range(0, interval * 4 + 1, interval)
    check(
        scores.keys() == set(steps),
        "Expected five protocol checkpoints including the base",
    )
    ranks, eligible = {}, []
    for step in steps:
        c = scores[step]["all"]["counts"]
        check(
            c["groups"] == n and c["open_n"] == (144 if protocol == "r3" else 480),
            "Wrong selection panel size",
        )
        ranks[step] = rank(protocol, c, step)
        if c["open_visible"] >= minimum:
            eligible.append(step)
    fallback = 0 if protocol == "r3" else None
    return {
        "ranks": ranks,
        "eligible": eligible,
        "coverage_failed": not eligible,
        "choice": max(eligible, key=ranks.get) if eligible else fallback,
        "unrestricted": max(steps, key=ranks.get),
        "endpoint": interval * 4,
    }


def report(path, pin, captures, choose=False):
    panel, digest = read(path)
    check(digest == pin, "Panel SHA-256 mismatch")
    groups = placements(panel)
    check(
        not choose or panel["partition"] == "selection", "Cannot select on confirmation"
    )
    results, identities = {}, {}
    run = None
    for file in captures:
        capture, checksum = read(file)
        summary = score(panel, groups, pin, capture)
        step = capture["step"]
        check(
            step not in results and run in (None, capture["run"]),
            "Duplicate checkpoint or mixed runs",
        )
        run = capture["run"]
        results[step], identities[step] = summary, checksum
    check(results, "No captures")
    output = {
        "protocol": panel["protocol"],
        "partition": panel["partition"],
        "panel_sha256": pin,
        "run": run,
        "capture_sha256": identities,
        "scores": results,
    }
    if choose:
        output["selection"] = select(panel["protocol"], results)
    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("action", choices=("score", "select"))
    p.add_argument("panel", type=Path)
    p.add_argument("--sha256", required=True)
    p.add_argument("captures", type=Path, nargs="+")
    args = p.parse_args()
    print(
        json.dumps(
            report(args.panel, args.sha256, args.captures, args.action == "select"),
            indent=2,
        )
    )
