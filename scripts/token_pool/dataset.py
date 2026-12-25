"""Materialize a reviewed draw from an immutable catalog and a separate current decision file."""
from collections import Counter
from itertools import groupby
from pathlib import Path
from typing import NamedTuple

from .catalog import BYTE, digest, encode, load_catalog, read, records, require, source_bytes, write_new

DECISIONS = set("edition catalog whole exercises held withdrawn_owners".split())
RECIPE = set("seed context max_targets max_owner_targets".split())


class _ReviewedPool(NamedTuple):
    catalog: dict[str, dict]
    candidates: list[tuple[str, list[int] | None, str]]
    report: dict
    states: dict[str, str]


def _identities(items):
    require(isinstance(items, list) and all(isinstance(x, str) and x.strip() == x and x for x in items)
            and len(items) == len(set(items)), "expected unique nonempty identifiers")
    return set(items)


def _permissions(pool, path, tokenizer):
    """Apply withdrawal, hold and split exclusions to every alias before selecting a row."""
    pin, catalog = load_catalog(pool, tokenizer)
    decisions = read(path)
    require(isinstance(decisions, dict) and decisions.keys() == DECISIONS and decisions["catalog"] == pin
            and isinstance(decisions["edition"], str) and decisions["edition"].strip(),
            "invalid or stale permissions")
    whole = _identities(decisions["whole"])
    held = _identities(decisions["held"])
    owners = _identities(decisions["withdrawn_owners"])
    require((whole | held) <= catalog.keys(), "unknown file decision")
    protected = {r["owner"] for r in catalog.values() if r["split"] != "train"}
    # Content-level precedence covers aliases without transferring a permission.
    blocked = {}
    for key, r in catalog.items():
        if key in held:
            blocked[r["sha256"]] = "held"
    for group, reason in ((protected, "protected"), (owners, "withdrawn")):
        blocked.update({r["sha256"]: reason for r in catalog.values() if r["owner"] in group})
    requests = [(key, None, "ordinary") for key in sorted(whole)]
    require(isinstance(decisions["exercises"], list), "expected list of exercises")
    for item in decisions["exercises"]:
        require(isinstance(item, dict) and set(item) == {"parent", "bounds", "role"},
                "invalid exercise decision")
        key, bounds, role = item["parent"], item["bounds"], item["role"]
        require(isinstance(key, str) and key in catalog and isinstance(role, str) and role.strip(),
                "unknown exercise parent or missing role")
        require(isinstance(bounds, list) and len(bounds) == 4 and all(type(x) is int for x in bounds),
                "expected four byte offsets")
        left, start, end, right = bounds
        require(0 <= left < start <= end < right <= catalog[key]["bytes"], "invalid exercise bounds")
        requests.append((key, bounds, role))
    # A budget must not conceal a repeated grant for the same source window.
    windows = [(parent, tuple(bounds)) for parent, bounds, _ in requests if bounds is not None]
    require(len(set(windows)) == len(windows), "repeated exercise window")
    candidates = []
    origins = {}
    for key, bounds, role in requests:
        content = catalog[key]["sha256"]
        if content in blocked:
            continue
        require(origins.setdefault(content, key) == key, "resolve multiple approved aliases before drawing")
        candidates.append((key, bounds, role))
    targeted = {key for key, bounds, _ in candidates if bounds is not None}
    states = {}
    counts = Counter()
    tokens = Counter()
    for key, r in catalog.items():
        reason = blocked.get(r["sha256"])
        if reason is None:
            if key in whole:
                reason = "both" if key in targeted else "whole"
            else:
                reason = "exercise_only" if key in targeted else "candidate"
        states[key] = reason
        counts[reason] += 1
        tokens[reason] += r["tokens"]
    report = dict(catalog=pin, edition=decisions["edition"], decisions=digest(encode(decisions)),
                  observations=counts, observation_tokens=tokens, eligible_requests=len(candidates),
                  blocked_requests=len(requests) - len(candidates))
    return _ReviewedPool(catalog, candidates, report, states)


def status(pool, decisions, *, tokenizer=BYTE):
    """Summarize declared permissions without loading bodies or constructing training rows."""
    return _permissions(pool, decisions, tokenizer).report


def _row(data, ids, key, bounds, role, tokenizer):
    if bounds is None:
        require(ids, "empty ordinary source")
        fields = dict(tokens=ids)
        size, targets, labels, kind = len(ids) + 1, len(ids), 0, "ordinary"
    else:
        left, start, end, right = bounds
        prefix, suffix, answer = (tokenizer.ids(piece) for piece in
                                  (data[left:start], data[end:right], data[start:end]))
        fields = dict(prefix=prefix, suffix=suffix, answer=answer)
        size = len(prefix) + len(suffix) + len(answer) + 4
        targets, labels, kind = size - 3, len(answer) + 1, "edit" if answer else "stop"
    row = dict(parent=key, bounds=bounds, role=role, kind=kind, length=size,
               targets=targets, answer_labels=labels, **fields)
    return dict(row, id=digest(encode(row)))


def recipe_spec(path):
    r = read(path)
    require(isinstance(r, dict) and RECIPE <= r.keys() <= RECIPE | {"languages", "kinds"}
            and type(r["seed"]) is int and all(type(r[k]) is int and r[k] > 0 for k in RECIPE - {"seed"}),
            "invalid recipe")
    for key in ("languages", "kinds"):
        if key in r:
            require(_identities(r[key]), "empty recipe selection")
    return r


def _prepare(root, catalog, candidates, tokenizer, *, wanted=None):
    """Rehash every authorized parent. Only tokenize requested windows on an indexed draw."""
    by_parent = sorted(candidates, key=lambda entry: entry[0])
    for key, requests in groupby(by_parent, key=lambda entry: entry[0]):
        meta = catalog[key]
        data = source_bytes(root, meta["path"])
        require(len(data) == meta["bytes"] and digest(data) == meta["sha256"], "source drift")
        if wanted is not None and key not in wanted:
            continue
        ids = tokenizer.ids(data)
        require(len(ids) == meta["tokens"] and digest(encode(ids)) == meta["token_sha256"], "changed source tokens")
        for _, bounds, role in requests:
            if wanted is None or tuple(bounds or ()) in wanted[key]:
                yield _row(data, ids, key, bounds, role, tokenizer)


def _priority(seed, row_id):
    return digest(encode([seed, row_id]))


def _select(prepared, catalog, r, omitted):
    selected, owners = [], Counter()
    total = 0
    for row in prepared:
        source = catalog[row["parent"]]
        owner, cost = source["owner"], row["targets"]
        if (("languages" in r and source["language"] not in r["languages"]) or
                ("kinds" in r and source["kind"] not in r["kinds"])):
            omitted["subset"] += 1
        elif row["length"] > r["context"]:
            omitted["context"] += 1
        elif owners[owner] + cost > r["max_owner_targets"]:
            omitted["owner_budget"] += 1
        elif total + cost > r["max_targets"]:
            omitted["total_budget"] += 1
        else:
            selected.append(row)
            total += cost
            owners[owner] += cost
    require(selected, "no rows selected")
    return selected, owners, total


def _finish(catalog, permissions, r, tokenizer, selected, owners, total, omitted):
    seen_prompts = set()
    for row in selected:
        if row["bounds"] is not None:
            prompt = digest(encode([row["prefix"], row["suffix"]]))
            require(prompt not in seen_prompts, "repeated infill prompt in draw")
            seen_prompts.add(prompt)
    require(len(selected) + sum(omitted.values()) == permissions["eligible_requests"],
            "incomplete candidate accounting")
    parents = {row["parent"] for row in selected}
    whole = {row["parent"] for row in selected if row["kind"] == "ordinary"}
    targeted = {row["parent"] for row in selected if row["kind"] != "ordinary"}
    files = {
        "rows.jsonl": b"".join(map(encode, selected)),
        "credits.jsonl": b"".join(encode(dict(catalog[k], id=k)) for k in sorted(parents)),
    }
    report = dict(version=1, permissions=permissions, tokenizer=tokenizer.spec, recipe=r,
                  omitted=omitted, rows=len(selected),
                  by_kind=Counter(row["kind"] for row in selected),
                  whole_files=len(whole), exercise_only_parents=len(targeted - whole),
                  shared_parents=len(targeted & whole), distinct_parents=len(parents),
                  whole_source_tokens=sum(catalog[k]["tokens"] for k in whole),
                  targets=total, answer_labels=sum(row["answer_labels"] for row in selected),
                  owners=len(owners), peak_owner_targets=max(owners.values()),
                  files={name: digest(body) for name, body in files.items()})
    files["receipt.json"] = encode(report)
    return files, report, selected


def _render(root, pool, decisions, recipe, tokenizer):
    catalog, candidates, permissions, _ = _permissions(pool, decisions, tokenizer)
    r = recipe_spec(recipe)
    prepared = sorted(_prepare(root, catalog, candidates, tokenizer),
                      key=lambda row: (_priority(r["seed"], row["id"]), row["id"]))
    omitted = Counter()
    selected, owners, total = _select(prepared, catalog, r, omitted)
    return _finish(catalog, permissions, r, tokenizer, selected, owners, total, omitted)


def build(root, pool, decisions, recipe, out, *, tokenizer=BYTE):
    files, report, _ = _render(root, pool, decisions, recipe, tokenizer)
    write_new(out, files)
    return report


def verify(root, pool, decisions, recipe, out, *, tokenizer=BYTE):
    """Regenerate from current inputs. Return only the rows that survived byte comparison."""
    files, report, rows = _render(root, pool, decisions, recipe, tokenizer)
    for name, body in files.items():
        require((Path(out) / name).read_bytes() == body, "dataset differs from current inputs")
    return report, rows


def training_rows(rows):
    """Adapt verified rows to the optional scratch trainer. No optimizer or model is created."""
    from scripts.go_scratch.training import Infill, Ordinary

    for r in rows:
        if r["kind"] == "ordinary":
            yield Ordinary(r["tokens"])
        else:
            yield Infill(r["prefix"], r["suffix"], r["answer"])


def exposure(report, rows, events):
    """Count explicit consumption events separately from the planned dataset."""
    rows = list(rows)
    by_id = {r["id"]: r for r in rows}
    require(len(by_id) == len(rows) == report["rows"]
            and digest(b"".join(map(encode, rows))) == report["files"]["rows.jsonl"],
            "events require the complete verified draw")
    # Identical rows can be selected under different permissions or recipes.
    receipt_sha256 = digest(encode(report))
    seen, used = {}, set()
    totals = {phase: Counter(events=0, targets=0, answer_labels=0) for phase in ("primary", "replay")}
    for event in records(events):
        require(isinstance(event, dict) and set(event) == {"receipt_sha256", "run", "step", "slot", "phase", "row"}
                and event["receipt_sha256"] == receipt_sha256
                and isinstance(event["run"], str) and event["run"].strip()
                and type(event["step"]) is int and event["step"] > 0
                and type(event["slot"]) is int and event["slot"] >= 0
                and isinstance(event["row"], str) and event["row"] in by_id
                and isinstance(event["phase"], str) and event["phase"] in totals,
                "invalid exposure event")
        key = (event["run"], event["step"], event["slot"], event["phase"])
        require(key not in seen, "duplicate exposure event")
        seen[key] = event["row"]
        row = by_id[event["row"]]
        used.add(row["id"])
        totals[event["phase"]].update(events=1, targets=row["targets"], answer_labels=row["answer_labels"])
    unmatched = 0
    for (run, step, slot, phase), row_id in seen.items():
        if phase == "replay":
            original = seen.get((run, step, slot, "primary"))
            require(original is None or original == row_id, "replay changed the selected row")
            unmatched += original is None
    return dict(receipt_sha256=receipt_sha256, distinct_rows=len(used),
                replays_without_primary=unmatched, **totals)
