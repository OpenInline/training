"""The evidence contract is independent of the model runtime."""

import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

from common import ROOT, check, sha, unique_fields
from decisions import EOS, validate_reply

EDITOR = ROOT / "benchmarks/instrument.cjs"
LANGUAGES = {
    "markdown",
    "go",
    "rust",
    "python",
    "java",
    "javascript",
    "javascriptreact",
    "typescript",
    "typescriptreact",
}
VOCAB = {"7b": 152064, "1.5b": 151936}
MLX_DECODER = "mlx-leading-space-v1"


def serialize(obj):
    return json.dumps(
        obj, sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode()


def publish(path, obj):
    """Publish a complete local document without replacing prior evidence."""
    path.parent.mkdir(parents=True, exist_ok=True)
    content = serialize(obj) + b"\n"
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        scratch = Path(temp) / "output"
        with scratch.open("xb") as out:
            os.fchmod(out.fileno(), 0o600)
            out.write(content)
        os.link(scratch, path)
    return sha(content)


def editor(folder, rows):
    data = subprocess.run(
        ["node", str(EDITOR), str(folder)],
        input=serialize(rows),
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    result = json.loads(data)
    check(len(result) == len(rows), "Missing editor output")
    return result


def requests(path, folder):
    data = path.read_bytes()
    rows = [
        json.loads(line, object_pairs_hook=unique_fields) for line in data.splitlines()
    ]
    check(rows, "No requests")
    for r in rows:
        check(
            isinstance(r, dict)
            and r.keys() == {"language", "left", "right"}
            and all(isinstance(v, str) for v in r.values())
            and r["language"] in LANGUAGES
            and (r["left"] + r["right"]).strip(),
            "Expected language, left and right only",
        )
    prompts = editor(folder, rows)
    cases = {}
    for row, prompt in zip(rows, prompts, strict=True):
        key = sha(prompt.encode())
        check(key not in cases, "Repeated FIM prompt after editor windowing")
        cases[key] = (row, prompt)
    return cases, sha(data)


def budget(row):
    return 24 if row["language"] == "markdown" else 128


def tokenize(tokenizer, prompt, limit):
    ids = tokenizer.encode(prompt, add_special_tokens=False).ids
    check(
        [i for i in ids if i >= EOS] == [151659, 151661, 151660],
        "Unexpected FIM control token",
    )
    check(len(ids) + limit <= 2048, "Prompt plus output exceeds 2,048 tokens")
    return ids


def decoder_status(raw, full):
    if raw == full:
        return "matched"
    if full == " " + raw:
        return "leading_space_restored"
    return "mismatch"


def editor_chunks(row):
    """Keep buffered chunks in place and use the last flush for a lone space."""
    check(row.get("decoder_status") != "mismatch", "MLX decoder mismatch")
    chunks = row["chunks"]
    if row.get("decoder_status") == "leading_space_restored":
        chunks = chunks.copy()
        first = next((i for i, text in enumerate(chunks) if text), len(chunks) - 1)
        chunks[first] = " " + chunks[first]
    return chunks


def observe(stream, limit, vocab, *, mlx_tokenizer=None):
    """Each item carries token ID, decoder delta and optional first-step scores."""
    ids, chunks = [], []
    for token, chunk, stats in stream:
        check(
            not ids or (ids[-1] != EOS and len(ids) < limit), "Tokens after termination"
        )
        if not ids:
            logp, other, best = stats
        ids.append(token)
        chunks.append(chunk)
    check(ids, "Empty generation")
    row = {
        "token_ids": ids,
        "chunks": chunks,
        "raw": "".join(chunks),
        "first_token_id": ids[0],
        "finish_reason": "stop" if ids[-1] == EOS else "length",
        "eos_logprob": logp,
        "eos_probability": math.exp(logp),
        "best_other_id": other,
        "best_other_logprob": best,
        "eos_margin": logp - best,
    }
    if mlx_tokenizer is not None:
        # Exclude only the terminal EOS. At the length cap the last token is text.
        tokens = ids[:-1] if ids[-1] == EOS else ids
        full = mlx_tokenizer.decode(tokens, skip_special_tokens=False)
        row["full_decode"] = full
        row["decoder_status"] = decoder_status(row["raw"], full)
    validate(row, limit, vocab, MLX_DECODER if mlx_tokenizer is not None else None)
    return row


def validate(row, limit, vocab, decoder=None):
    ids, chunks = row["token_ids"], row["chunks"]
    check(
        isinstance(ids, list)
        and isinstance(chunks, list)
        and 0 < len(ids) == len(chunks) <= limit
        and all(type(i) is int and 0 <= i < vocab for i in ids)
        and all(isinstance(x, str) for x in chunks)
        and "".join(chunks) == row["raw"]
        and ids[0] == row["first_token_id"],
        "Inconsistent token or chunk evidence",
    )
    check(
        EOS not in ids[:-1]
        and (
            (ids[-1] == EOS and row["finish_reason"] == "stop")
            or (
                ids[-1] != EOS
                and len(ids) == limit
                and row["finish_reason"] == "length"
            )
        ),
        "Invalid generation termination",
    )
    eos, best, other = (
        row["eos_logprob"],
        row["best_other_logprob"],
        row["best_other_id"],
    )
    check(
        all(
            type(v) in (int, float) and math.isfinite(v) and v <= 0 for v in (eos, best)
        )
        and type(other) is int
        and 0 <= other < vocab
        and other != EOS
        and ids[0] in (EOS, other)
        and type(row["eos_probability"]) in (int, float)
        and math.isclose(row["eos_probability"], math.exp(eos), rel_tol=1e-12)
        and row["eos_margin"] == eos - best,
        "Inconsistent first-step evidence",
    )
    if decoder == MLX_DECODER:
        full = row.get("full_decode")
        check(
            isinstance(full, str)
            and row.get("decoder_status") == decoder_status(row["raw"], full),
            "Inconsistent MLX decoder evidence",
        )
        if row["decoder_status"] == "mismatch":
            # Keep the evidence for diagnosis. Replay must never score it.
            return
    else:
        check(
            decoder is None and "decoder_status" not in row and "full_decode" not in row,
            "Unexpected decoder policy or evidence",
        )
    validate_reply(response(row, ""))


def response(row, visible):
    check(row.get("decoder_status") != "mismatch", "MLX decoder mismatch")
    return {
        "first_token_id": row["first_token_id"],
        "raw": row.get("full_decode", row["raw"]),
        "visible": visible,
        "eos_margin": row["eos_margin"],
    }


def replay(folder, cases, observations, vocab, decoder=None):
    check(cases.keys() == observations.keys(), "Capture and request IDs differ")
    jobs = []
    for key, (gap, _) in cases.items():
        trace = observations[key]
        validate(trace, budget(gap), vocab, decoder)
        jobs.append({**gap, "chunks": editor_chunks(trace)})
    results = {}
    for key, output in zip(cases, editor(folder, jobs), strict=True):
        check(output["key"] == key, "Editor prompt changed")
        reply = response(observations[key], output["visible"])
        validate_reply(reply)
        results[key] = reply
    return results
