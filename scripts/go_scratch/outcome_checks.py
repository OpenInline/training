"""Offline review of two matched, already rendered Go completion captures.

From the training checkout run

    python -B -m scripts.go_scratch.outcome_checks REF.jsonl NEW.jsonl

Supply one private JSON object per scheduled request per endpoint. Required
fields are panel and role (public labels), owner and site (string or integer
IDs), kind, prompt (lowercase SHA-256 of the prepared token IDs), target and
text (gold and observed editor insertion, exact strings), elapsed_ns (integer
from dispatch through rendering), and booleans eos, cap, malformed, stale,
invalid. Set malformed for any stream or provider error including markers.
Invalid denotes an attributable syntax/type error in the offered insertion.
Use the same independent checker and deadline on both endpoints. Late/stale
text is the pre-discard rendering. Preserve failures, including empty output.

Each (panel, site) must contain one complete set of kinds:

* gap, before, after for a natural edit and its restored cursor controls
* a, b, ambiguous, intact_a, intact_b for opposite answers and three stops
* supported OR intact for a singleton with its own site ID

Only gap, a, b and supported have nonempty targets. Use separate public panels
or roles for first lines and blocks. Match sites, labels and owners exactly.
Prompt hashes may differ for a window experiment. The report shows changes
and contradictory gold labels at identical model inputs even across panels.
It cannot establish that the underlying evidence, expected answers, observed
flags or prompt hashes are correct. Verify the full schedule against its lock
before comparison. A request missing from both files is otherwise invisible.

Only aggregate counts and public labels go to stdout. Review flags are paired
point changes, not significance tests or release decisions. Keep independent
owner resampling, model-seed replication and qualification separate.
"""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re


_NATURAL = {"gap", "before", "after"}
_REVERSAL = {"a", "b", "ambiguous", "intact_a", "intact_b"}
_EDIT = {"gap", "a", "b", "supported"}
_FLAGS = ("eos", "cap", "malformed", "stale", "invalid")
_FIELDS = {"panel", "role", "owner", "site", "kind", "prompt", "target",
           "text", "elapsed_ns", *_FLAGS}


def _index(rows):
    groups = defaultdict(dict)
    for row in rows:
        if not isinstance(row, dict) or not _FIELDS.issubset(row):
            raise ValueError("Missing outcome fields")
        for name in ("panel", "role", "kind", "site", "owner"):
            value = row[name]
            if name in ("site", "owner") and type(value) is int:
                continue
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid outcome label or identifier")
        if not isinstance(row["prompt"], str) or not re.fullmatch("[0-9a-f]{64}", row["prompt"]):
            raise ValueError("Expected a prepared prompt SHA-256")
        if any(type(row[k]) is not bool for k in _FLAGS):
            raise ValueError("Expected explicit boolean termination and checker flags")
        if type(row["elapsed_ns"]) is not int or row["elapsed_ns"] < 0:
            raise ValueError("Expected a nonnegative integer latency")
        kind = row["kind"]
        if not isinstance(row["text"], str) or not isinstance(row["target"], str):
            raise ValueError("Expected rendered strings")
        if bool(row["target"]) != (kind in _EDIT):
            raise ValueError("Target does not match request kind")
        group = groups[row["panel"], row["site"]]
        if kind in group:
            raise ValueError("Duplicate outcome request")
        group[kind] = {k: row[k] for k in _FIELDS}
    if not groups:
        raise ValueError("Empty capture")
    for group in groups.values():
        if set(group) not in (_NATURAL, _REVERSAL, {"supported"}, {"intact"}):
            raise ValueError("Unknown kind or incomplete siblings")
        if len({(r["owner"], r["role"]) for r in group.values()}) != 1:
            raise ValueError("Unmatched sibling owners or roles")
        if "a" in group and group["a"]["target"] == group["b"]["target"]:
            raise ValueError("A reversal requires two different answers")
    return groups


def _collisions(groups):
    counts = defaultdict(Counter)
    for group in groups.values():
        for r in group.values():
            counts[r["prompt"]][r["target"]] += 1
    conflicts = {k: c for k, c in counts.items() if len(c) > 1}
    return dict(distinct_prompts=len(counts), conflicting_prompts=len(conflicts),
                insert_stop_conflicts=sum("" in c for c in conflicts.values()),
                affected_requests=sum(sum(c.values()) for c in conflicts.values())), conflicts.keys()


def _grade(group, deadline_ns, conflicts):
    # Lists preserve matched request positions within each metric. Rates for
    # intact controls, edits and whole sites always use separate denominators.
    metrics = defaultdict(list)
    success, clean_stop, valid = {}, {}, {}
    for kind in sorted(group):
        r = group[kind]
        late = r["elapsed_ns"] > deadline_ns
        rendered = bool(r["text"])
        shown = rendered and not late and not r["stale"]
        valid[kind] = (r["eos"] and not any((late, r["stale"], r["cap"],
                                            r["malformed"], r["invalid"])))
        success[kind] = valid[kind] and r["text"] == r["target"]
        clean_stop[kind] = valid[kind] and not rendered
        metrics["success"].append(success[kind])
        metrics["failed"].append(not valid[kind])
        metrics["conflicting_prompt"].append(r["prompt"] in conflicts)
        metrics["invalid_render"].append(rendered and not valid[kind])
        metrics["late"].append(late)
        for flag in ("cap", "malformed", "stale"):
            metrics[flag].append(r[flag])
        if kind in _EDIT:
            metrics["exact"].append(success[kind])
            metrics["false_silence"].append(not shown)
            metrics["invalid_edit"].append(shown and r["invalid"])
            metrics["definite_stop"].append(clean_stop[kind])
        elif kind == "ambiguous":
            metrics["ambiguous_stop"].append(clean_stop[kind])
        else:
            metrics["intact_stop"].append(clean_stop[kind])
            metrics["unwanted_intact"].append(shown)
    if len(group) > 1:
        metrics["joint"].append(all(success.values()))
    if "gap" in group:
        metrics["both_intact"].append(success["before"] and success["after"])
    if "a" in group:
        metrics["a_exact"].append(success["a"])
        metrics["b_exact"].append(success["b"])
        metrics["both_exact"].append(success["a"] and success["b"])
        metrics["both_intact"].append(success["intact_a"] and success["intact_b"])
        metrics["all_five"].append(all(success.values()))
        triple = ("a", "b", "ambiguous")
        ok = all(valid[k] for k in triple)
        actions = [bool(group[k]["text"]) for k in triple]
        metrics["right_actions"].append(ok and actions == [True, True, False])
        metrics["same_action"].append(ok and len(set(actions)) == 1)
        metrics["same_text"].append(ok and len({group[k]["text"] for k in triple}) == 1)
        metrics["invalid_triplet"].append(not ok)
        metrics["reversal_clean_stops"].extend([clean_stop["a"], clean_stop["b"]])
    return metrics


_BAD = {"failed", "conflicting_prompt", "invalid_render", "late", "cap", "malformed",
        "stale", "false_silence", "invalid_edit", "definite_stop", "unwanted_intact",
        "invalid_triplet", "reversal_clean_stops"}


def _summary(pairs, margin):
    transitions = defaultdict(Counter)
    owners = set()
    for owner, old, new in pairs:
        owners.add(owner)
        for name in old:
            transitions[name].update(zip(old[name], new[name], strict=True))
    result = {}
    flags = []
    for name, t in transitions.items():
        n = sum(t.values())
        gain, loss = t[False, True], t[True, False]
        delta = 100 * (gain - loss) / n
        result[name] = dict(n=n, reference=t[True, True] + loss, candidate=t[True, True] + gain,
                            gained=gain, lost=loss, delta_pp=delta)
        # Increased invariance is descriptive. Some identical offers are correct.
        if name not in ("same_action", "same_text"):
            if (delta if name in _BAD else -delta) >= margin:
                flags.append(name)
    summary = dict(sites=len(pairs), owners=len(owners), metrics=result, review=sorted(flags))
    if "ambiguous_stop" in result:
        # Compare only the two definite siblings of each ambiguous request.
        z, d = result["ambiguous_stop"], result["reversal_clean_stops"]
        contrast = {k: 100 * (2 * z[k] - d[k]) / d["n"] for k in ("reference", "candidate")}
        contrast["delta"] = contrast["candidate"] - contrast["reference"]
        summary["stop_contrast_pp"] = contrast
        if z["delta_pp"] > 0 and contrast["delta"] <= 0:
            summary["review"].append("nonspecific_stop_gain")
    return summary


def compare(reference, candidate, *, deadline_ms=250, margin_pp=2):
    """Compare matched iterables. Gains/losses count transitions to/from true.

    False silence includes missing timely offers. Definite stops count only
    clean silence. Stop contrast is the ambiguous stop percentage minus clean
    stops on its two definite siblings, in points. Inspect invalid_triplet too.
    """
    if type(deadline_ms) is not int or deadline_ms <= 0:
        raise ValueError("Expected a positive integer deadline in milliseconds")
    if type(margin_pp) not in (float, int) or not 0 < margin_pp <= 100 or not math.isfinite(margin_pp):
        raise ValueError("Expected a review margin in (0, 100]")
    old, new = _index(reference), _index(candidate)
    if old.keys() != new.keys():
        raise ValueError("Mismatched sites")
    left, left_conflicts = _collisions(old)
    right, right_conflicts = _collisions(new)
    panels, roles = defaultdict(list), defaultdict(lambda: defaultdict(list))
    pairs = []
    changed = 0
    for key, group in old.items():
        other = new[key]
        if group.keys() != other.keys() or any(
                group[k][f] != other[k][f] for k in group for f in ("owner", "role", "target")):
            raise ValueError("Mismatched siblings, owner, role or targets")
        changed += sum(group[k]["prompt"] != other[k]["prompt"] for k in group)
        r = next(iter(group.values()))
        pair = (r["owner"], _grade(group, deadline_ms * 1_000_000, left_conflicts),
                _grade(other, deadline_ms * 1_000_000, right_conflicts))
        pairs.append(pair)
        panels[r["panel"]].append(pair)
        roles[r["panel"]][r["role"]].append(pair)
    by_panel = {}
    for panel, members in panels.items():
        by_panel[panel] = _summary(members, margin_pp)
        by_panel[panel]["by_role"] = {k: _summary(v, margin_pp) for k, v in roles[panel].items()}
    return dict(deadline_ms=deadline_ms, margin_pp=margin_pp, changed_prompts=changed,
                collisions=dict(reference=left, candidate=right),
                overall=_summary(pairs, margin_pp), by_panel=by_panel)


def _rows(path):
    with path.open(encoding="utf-8") as source:
        for line in source:
            yield json.loads(line)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--deadline-ms", default=250, type=int)
    parser.add_argument("--margin-pp", default=2, type=float)
    args = parser.parse_args(argv)
    try:
        report = compare(_rows(args.reference), _rows(args.candidate),
                         deadline_ms=args.deadline_ms, margin_pp=args.margin_pp)
    except (OSError, UnicodeError, json.JSONDecodeError):
        parser.error("Unreadable outcome JSONL")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
