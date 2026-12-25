"""Check prompts, replay against a chosen loopback completions route, or score local captures."""

import argparse
import json
import math
import os
import re
import subprocess
from collections import Counter
from pathlib import Path

from common import (
    MANIFESTS,
    ROOT,
    check,
    checked,
    sha,
    table,
    unique_fields,
    verify_manifests,
    verify_sources,
)
from md.diagnostics import cases, panel
from prepare import as_json, read_files, render

BENCH = ROOT / "benchmarks"
SUITES = {
    "go-dev": 257,
    "go-final": 582,
    "markdown": 162,
    "challenge": 144,
    "paired": 144,
}


def prompts(suite, extension):
    if suite.startswith("go-"):
        verify_manifests()
        verify_sources()
        gaps = table(MANIFESTS / (suite + ".tsv"))
        files = read_files({g["pair_id"] for g in gaps})
        for i, g in enumerate(gaps):
            r = files[g["pair_id"]]
            src = r["output_content"]
            a = int(g["offset"])
            b = a + int(g["length"])
            yield {
                "id": i,
                "left": src[:a],
                "answer": src[a:b],
                "right": src[b:],
                "file": Path(r["path"]).name,
            }
    elif suite == "markdown":
        for name in ["cases", "passages", "holdout", "stopping"]:
            rel = f"benchmarks/markdown/{name}.json"
            checked(
                extension / rel,
                json.loads((BENCH / "extension.json").read_text())["files"][rel],
            )
            for row in json.loads((extension / rel).read_text()):
                left, right = row["source"].split("<gap>")
                yield dict(row, left=left, right=right, group=name)
    elif suite == "challenge":
        for r in cases():
            yield dict(r, pair=r["id"].rsplit("-", 1)[0])
    elif suite == "paired":
        yield from panel()
    else:
        raise ValueError("Unknown suite")


def inputs(suite, extension):
    rows = list(prompts(suite, extension))
    check(
        len(rows) == SUITES[suite] and len({r["id"] for r in rows}) == len(rows),
        "Incorrect case count",
    )
    for r in rows:
        left = r["left"]
        prompt = render(left + "x" + r["right"], len(left), 1)[0]
        r["prompt_hash"] = sha(prompt.encode())
    return rows


def copies(text, left):
    core = text.strip().removesuffix(".").strip(chr(96))
    return bool(
        re.search(r"\w", core)
        and re.search(r"(?<!\w)" + re.escape(core) + r"(?!\w)", left)
    )


def gofmt(source):
    p = subprocess.run(
        ["gofmt"], input=source, check=False, capture_output=True, text=True, timeout=15
    )
    check(p.returncode in (0, 2), "gofmt failed")
    return p.stdout if not p.returncode else None


def score(suite, items, results, labels):
    captures = {}
    for r in results:
        # JSON true and 1 compare equal in Python. Pass numbers and latency must be numeric.
        check(
            isinstance(r, dict)
            and type(r.get("id")) in (str, int)
            and type(r.get("pass")) is int
            and type(r.get("ms")) in (int, float)
            and isinstance(r.get("ph"), str),
            "Bad capture",
        )
        key = r["id"], r["pass"]
        check(
            key not in captures
            and isinstance(r.get("text"), str)
            and not r.get("error")
            and (type(r["ms"]) is int or math.isfinite(r["ms"]))
            and r["ms"] >= 0,
            "Bad capture",
        )
        captures[key] = r
    passes = [1, 2, 3, 0] if suite == "markdown" else [1]
    check(
        set(captures) == {(r["id"], p) for r in items for p in passes},
        "Incomplete capture",
    )
    check(
        isinstance(labels, dict)
        and (not labels or (suite == "markdown" and labels.keys() <= {r["id"] for r in items})),
        "Unexpected review keys",
    )
    metrics = {}
    pending = []
    pair_hits = Counter()
    pair_counts = Counter()
    for row in items:
        key = row["id"]
        events = [captures[key, p] for p in passes]
        check(all(x["ph"] == row["prompt_hash"] for x in events), "Prompt drift")
        text = events[0]["text"]
        panel_name = "stopping" if row.get("group") == "stopping" else "quality"
        stats = metrics.setdefault(panel_name, {"times": [], "counts": Counter()})
        counts = stats["counts"]
        counts["n"] += 1
        if len(events) > 1:
            counts["stable"] += len({x["text"] for x in events}) == 1
        stats["times"].extend(x["ms"] for x in events if x["pass"])
        ok = text == row.get("answer") and bool(text)
        counts["exact"] += ok
        counts["offered"] += bool(text)
        if suite.startswith("go-"):

            def format_with(t, row=row):
                return gofmt(row["left"] + t + row["right"])

            got = format_with(text) if text.strip() else None
            counts["parsed"] += got is not None
            counts["formatted"] += got is not None and got == format_with(row["answer"])
        elif suite == "markdown":
            match = copies(text, row["left"])
            counts["earlier"] += match
            tag = sha(text.encode())
            grade = "exact" if ok else "empty" if not text else "pending"
            if key in labels:
                vote = labels[key]
                check(
                    isinstance(vote, dict)
                    and grade == "pending"
                    and vote.get("sha256") == tag
                    and vote.get("grade") in ("alternate", "reject"),
                    "Stale or invalid review",
                )
                grade = vote["grade"]
            if grade == "pending":
                pending.append(
                    {
                        "id": key,
                        "source": row["source"],
                        "reference": row.get("answer"),
                        "text": text,
                        "sha256": tag,
                    }
                )
            counts["pending"] += grade == "pending"
            counts["usable"] += grade in ("exact", "alternate")
            counts["wrong_earlier"] += grade == "reject" and match
        else:
            pair_counts[row["pair"]] += 1
            pair_hits[row["pair"]] += ok
    check(all(v == 2 for v in pair_counts.values()), "Unpaired diagnostic")
    summary = {}
    for name, stats in metrics.items():
        times = sorted(stats["times"])
        summary[name] = dict(
            stats["counts"],
            p50_ms=times[math.ceil(len(times) * 0.5) - 1],
            p95_ms=times[math.ceil(len(times) * 0.95) - 1],
        )
    if pair_counts:
        summary["both_correct"] = sum(v == 2 for v in pair_hits.values())
    return summary, pending


def read_record(text):
    """Duplicate keys could silently replace a review or a captured response."""
    return json.loads(text, object_pairs_hook=unique_fields)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "capture", "score"])
    parser.add_argument("suite", choices=SUITES)
    parser.add_argument(
        "--extension", type=Path, default=os.environ.get("OPENINLINE_EXTENSION")
    )
    parser.add_argument("--url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--model")
    parser.add_argument("--folder", type=Path)
    a = parser.parse_args()
    check(a.extension is not None, "Specify --extension or OPENINLINE_EXTENSION")
    rows = inputs(a.suite, a.extension)
    if a.action != "score":
        cmd = ["node", BENCH / "replay.cjs", a.extension.resolve(), a.suite, a.action]
        payload = json.dumps(rows).encode()
        if a.action == "check":
            subprocess.run(cmd, input=payload, check=True)
            print("Verified", len(rows), "prompts")
            return
        check(
            a.model and a.folder and not a.folder.exists(),
            "Choose --model and a new --folder",
        )
        a.folder.mkdir(parents=True)
        with (a.folder / "responses.jsonl").open("xb") as f:
            subprocess.run([*cmd, a.url, a.model], input=payload, stdout=f, check=True)
        (a.folder / "protocol.json").write_text(
            as_json({"model": a.model, "suite": a.suite})
        )
    check(a.folder is not None, "Specify --folder")
    protocol = read_record((a.folder / "protocol.json").read_text(encoding="utf-8"))
    check(protocol["suite"] == a.suite, "Wrong suite")
    with (a.folder / "responses.jsonl").open(encoding="utf-8") as f:
        votes = a.folder / "review.json"
        summary, pending = score(
            a.suite,
            rows,
            map(read_record, f),
            read_record(votes.read_text(encoding="utf-8")) if votes.exists() else {},
        )
    for name, obj in [("summary", summary), ("pending", pending)]:
        (a.folder / (name + ".json")).write_text(json.dumps(obj, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
