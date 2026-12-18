"""Preflight or capture serial local Qwen FIM streams, then replay them offline."""

import argparse
import json
import os
import re
from collections import Counter
from pathlib import Path

from common import SIZES, check, file_hash, sha
from decisions import EOS, placements, read
from instrument.stream import (
    EDITOR,
    MLX_DECODER,
    VOCAB,
    budget,
    editor,
    observe,
    publish,
    replay,
    requests,
    serialize,
    tokenize,
)


def editor_id():
    return {
        "revision": "3c241f351e68119451c145b227440478c6783db9",
        "bridge": file_hash(EDITOR),
        "pins": file_hash(EDITOR.with_name("extension.json")),
    }


def digest(obj):
    return sha(serialize(obj))


def capture(args, cases, data_hash):
    from instrument import runtime
    from tokenizers import Tokenizer

    check(args.run.strip(), "Missing study label")
    base, settings, model, adapter = runtime.inspect(args)
    tokenizer = Tokenizer.from_file(str(base / "tokenizer.json"))
    prepared = {}
    for key, (gap, prompt) in cases.items():
        limit = budget(gap)
        prepared[key] = (tokenize(tokenizer, prompt, limit), limit)
    shared = {
        "run": args.run,
        "panel_sha256": args.panel_sha256,
        "model": model,
        "requests_sha256": data_hash,
        "editor": editor_id(),
        "policy": {
            "sampling": "greedy",
            "eos": EOS,
            "markdown_tokens": 24,
            "code_tokens": 128,
            "context": "responsive",
            "multiline": "auto",
            "batch": 1,
        },
        "implementation": {
            p.name: file_hash(p)
            for p in [
                Path(__file__),
                *(
                    Path(__file__).with_name(name + ".py")
                    for name in ("common", "check_adapter", "pilot", "decisions")
                ),
                *sorted(Path(__file__).with_name("instrument").glob("*.py")),
            ]
        },
    }
    if args.mlx_base:
        shared["policy"]["decoder"] = MLX_DECODER
    plan = {"shared": shared, "adapter": adapter, "step": args.step}
    pin = digest(plan)
    if not args.execute:
        print(
            json.dumps(
                {"plan_sha256": pin, "count": len(cases), "plan": plan}, indent=2
            )
        )
        return
    check(pin == args.expected, "Plan changed since preflight")
    check(
        all(model["versions"].values()),
        "Install the backend dependencies in the capture environment",
    )
    os.environ["HF_HUB_OFFLINE"] = "1"
    runner = (
        runtime.mlx_runner(base, args.adapter, settings)
        if args.mlx_base
        else runtime.torch_runner(base, args.adapter, tokenizer, model["files"])
    )
    observations = {}
    for key, (ids, limit) in prepared.items():
        observations[key] = observe(
            runner(ids, limit),
            limit,
            VOCAB[args.size],
            mlx_tokenizer=tokenizer if args.mlx_base else None,
        )
    receipt = {"count": len(cases), "step": args.step}
    decoder = shared["policy"].get("decoder")
    counts = Counter()
    if decoder:
        counts.update(r["decoder_status"] for r in observations.values())
        receipt["decoder_counts"] = counts
    if not counts["mismatch"]:
        replies = replay(args.editor, cases, observations, VOCAB[args.size], decoder)
        for key, r in observations.items():
            r["visible"] = replies[key]["visible"]
    checksum = publish(
        args.output, {"plan": plan, "plan_sha256": pin, "observations": observations}
    )
    print(json.dumps({"trace_sha256": checksum, **receipt}))
    check(
        not counts["mismatch"],
        "MLX decoder mismatch. Diagnostic trace saved without editor results.",
    )


def replay_trace(args, cases, data_hash):
    trace, checksum = read(args.trace)
    check(checksum == args.trace_sha256, "Trace SHA-256 mismatch")
    plan = trace["plan"]
    shared = plan["shared"]
    check(
        digest(plan) == trace["plan_sha256"]
        and shared["requests_sha256"] == data_hash
        and shared["editor"] == editor_id(),
        "Changed capture plan, requests or editor",
    )
    check(
        type(plan["step"]) is int
        and plan["step"] >= 0
        and (plan["step"] == 0) == (plan["adapter"] is None),
        "Inconsistent route",
    )
    rows = trace["observations"]
    decoder = shared["policy"].get("decoder")
    check(
        decoder is None
        or (decoder == MLX_DECODER and shared["model"]["backend"] == "mlx-q8"),
        "Unexpected decoder policy",
    )
    responses = replay(args.editor, cases, rows, VOCAB[shared["model"]["size"]], decoder)
    check(
        all(rows[k]["visible"] == r["visible"] for k, r in responses.items()),
        "Editor replay changed",
    )
    receipt = {"trace_sha256": checksum, "count": len(rows), "step": plan["step"]}
    if decoder:
        receipt["decoder_counts"] = Counter(r["decoder_status"] for r in rows.values())
    if args.output:
        check(
            shared["panel_sha256"]
            and re.fullmatch("[a-f0-9]{64}", shared["panel_sha256"]),
            "Expected the reviewed panel digest",
        )
        result = {
            "responses": responses,
            "panel_sha256": shared["panel_sha256"],
            "step": plan["step"],
            "run": digest(shared),
        }
        receipt["capture_sha256"] = publish(args.output, result)
    print(json.dumps(receipt))


def example(folder, destination):
    """Small fictional panel for testing the interfaces, never for selection."""
    rows, labels = [], []
    for side in ("before", "after"):
        for state, fact in (
            ("a", "blue"),
            ("b", "green"),
            ("missing", "unrecorded"),
            ("conflict", "blue and green in equally current records"),
            ("intact-a", "blue"),
            ("intact-b", "green"),
        ):
            note = f"Recorded cover color: {fact}.\n\n"
            left = (note if side == "before" else "") + "Print the cover in "
            right = (fact if state.startswith("intact") else "") + "."
            if side == "after":
                right += "\n\n" + note
            rows.append({"language": "markdown", "left": left, "right": right})
            labels.append(
                {
                    "brief": "demo",
                    "side": side,
                    "state": state,
                    "answer": fact if state in ("a", "b") else "",
                }
            )
    prompts = editor(folder, rows)
    panel = {
        "protocol": "r3",
        "partition": "confirmation",
        "cases": {
            sha(p.encode()): label for p, label in zip(prompts, labels, strict=True)
        },
    }
    placements(panel)
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "requests.jsonl").write_bytes(
        b"".join(serialize(row) + b"\n" for row in rows)
    )
    print(publish(destination / "panel.json", panel))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = p.add_subparsers(dest="action", required=True)
    demo = commands.add_parser("example", allow_abbrev=False)
    demo.add_argument("--editor", type=Path, required=True)
    demo.add_argument("--output-dir", type=Path, required=True)
    for action in ("prompts", "capture", "replay"):
        sub = commands.add_parser(action, allow_abbrev=False)
        sub.add_argument(
            "--requests", type=Path, required=True, help="Unlabeled cursor JSONL"
        )
        sub.add_argument(
            "--editor",
            type=Path,
            required=True,
            help="Pinned OpenInline 0.7.0 out directory",
        )
        if action != "prompts":
            sub.add_argument("--output", type=Path, help="New local file")
        if action == "capture":
            sub.add_argument(
                "--panel-sha256", help="Bind a decisions.py output to a reviewed panel"
            )
            sub.add_argument("--config", type=Path, required=True)
            sub.add_argument("--size", choices=SIZES, required=True)
            sub.add_argument(
                "--run", required=True, help="Common study label for all steps"
            )
            sub.add_argument(
                "--step",
                type=int,
                required=True,
                help="Zero for base, positive for adapter",
            )
            sub.add_argument("--adapter", type=Path)
            sub.add_argument(
                "--mlx-base",
                type=Path,
                help="Use a local affine Q8 MLX conversion instead of BF16 CPU",
            )
            sub.add_argument("--expected", help="Reviewed plan SHA-256")
            sub.add_argument(
                "--execute", action="store_true", help="Load model and generate"
            )
        if action == "replay":
            sub.add_argument("--trace", type=Path, required=True)
            sub.add_argument("--trace-sha256", required=True)
    args = p.parse_args(argv)
    if args.action == "example":
        return example(args.editor, args.output_dir)
    if args.action == "capture":
        check(
            (args.execute and args.expected and args.output)
            or (not args.execute and args.expected is None and args.output is None),
            "Use --execute, --expected and --output together",
        )
        if args.panel_sha256 is not None:
            check(
                re.fullmatch("[a-f0-9]{64}", args.panel_sha256), "Invalid panel digest"
            )
    if getattr(args, "output", None):
        check(not os.path.lexists(args.output), "Choose a new output file")
    cases, data_hash = requests(args.requests, args.editor)
    if args.action == "capture":
        capture(args, cases, data_hash)
    elif args.action == "replay":
        replay_trace(args, cases, data_hash)
    else:
        print(
            json.dumps(
                {"requests_sha256": data_hash, "prompt_sha256": list(cases)}, indent=2
            )
        )


if __name__ == "__main__":
    main()
