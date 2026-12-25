# Replay the public HTTP benchmarks

[Choose an evaluation workflow](README.md) · [Metric definitions](metrics.md)

This suite uses OpenInline 0.6.0. Its historical `go-final` panel has since informed development. Use a fresh, independent panel for new confirmation claims.

Measure the text the editor would insert. Do the same replay for the plain base and each compatible adapter. Use one model route per run, serial requests, temperature zero, a fixed server configuration and an empty output directory. Keep prompt caching disabled for comparisons with the [Go 1.5B release](../models/go/v0.1.0-1.5b.md) and [earlier experiments](../archive/early-experiments.md).

For measured inference times, memory and correct suggestions by deadline, see the [Go deployment comparison](../research/go/deployment.md). Its static adapters ran on official oMLX 0.8.5. The historical release comparisons used a separate development build.

## When silence matters

Use [instrumented inference](instrumented-inference.md) for local first-token evidence with OpenInline 0.7.0. The HTTP replay below measures server responses with the earlier pinned editor.

This guide covers the public replay workflow. Later [Markdown evaluations](checkpoint-selection.md) require additional observations. Record the actual first generated token, original stream and editor-visible insertion separately. An empty server response or a suppressed insertion cannot establish an immediate EOS. To study thresholds, also retain the first-step EOS log probability and the strongest non-EOS log probability. Mark unavailable observations as unknown.

Report exact answers, wrong visible text and false silence over all supported prompts. Break out missing facts, contradictions and intact cursors. Compare related prompts as a group and show how often both changed answers and the required stop succeed together. See the [worked example](../research/markdown/abstention.md).

## Setup

Start in the training repository with the [Python dependencies](../getting-started/installation.md) installed. Install Node.js 22, npm and Go with `gofmt`. Use a separate checkout of the extension. The replay loads the JavaScript completion processor from the pinned build. It checks module and benchmark hashes in [extension.json](../../benchmarks/extension.json) before running.

```sh
git clone https://github.com/OpenInline/OpenInline.git ../openinline-bench &&
(
    cd ../openinline-bench &&
    git checkout --detach 806af5213821e10961d5159f54972cfdbfa97b2f &&
    npm ci &&
    npm run build
) &&
export OPENINLINE_EXTENSION="$PWD/../openinline-bench" &&
make download-data
```

Use the following checks before starting a server. The Go checks use the downloaded, verified source files. The Markdown editor suite comes from the extension. Two further Markdown panels are generated from deterministic recipes.

```sh
(
    for suite in go-dev go-final markdown challenge paired; do
        .venv/bin/python scripts/benchmark.py check "$suite" || exit 1
    done
)
```

## Capture and score

Run a local OpenAI-compatible streaming completions server with the base, base plus adapter, or standalone fused checkpoint already loaded. Never apply an adapter again to a fused checkpoint. Use the exact route ID advertised by the server. Set `OPENINLINE_BENCH_KEY` in the environment if required. The runner accepts loopback endpoints only. The URL defaults to `http://127.0.0.1:8000/v1`. It does not manage the server.

```sh
export MODEL_ID="your-local-model-route" &&
.venv/bin/python scripts/benchmark.py capture go-dev --model "$MODEL_ID" --folder outputs/bench/dev &&
.venv/bin/python scripts/benchmark.py capture markdown --model "$MODEL_ID" --folder outputs/bench/editor &&
.venv/bin/python scripts/benchmark.py capture paired --model "$MODEL_ID" --folder outputs/bench/pairs
```

Use `go-final` only after freezing the candidate. Use the same model order and repeat the measurements if latency affects the decision. A failed request aborts the run. Use a fresh directory when retrying. The scorer rejects missing, duplicate or mismatched cases. Keep the original JSON types when transferring captures. Each pass is an integer and elapsed milliseconds must be a finite, nonnegative number. Duplicate JSON keys and empty review entries fail validation.

| Suite | Contents | Reading the scores |
|---|---|---|
| go-dev | 257 gaps from 88 projects | Development comparison |
| go-final | 582 gaps from 184 other projects | Exact text, equality after gofmt, and successful parsing of the completed file |
| markdown | 120 quality cases and 42 stopping cases | Three timed passes and one separate raw sweep. Review the first timed insertion |
| challenge | 72 earlier Markdown pairs | Includes quantities, owners, stale values, paths, subtraction and numbering |
| paired | 72 additional Markdown pairs | Includes competing values and changes in the suffix. Check both members |

The Go replay uses responsive FIM and at most 128 generated tokens. Markdown uses a 24-token limit. All suites use the pinned editor processing. Parsing and exact matches measure reconstruction. To assess behavior with the separate 107-case Go correctness suite and the 146 eligible HumanEval-X Go cases, follow the pinned extension's [behavior instructions](https://github.com/OpenInline/OpenInline/blob/806af5213821e10961d5159f54972cfdbfa97b2f/benchmarks/heldout/behavior/README.md) and [functional instructions](https://github.com/OpenInline/OpenInline/blob/806af5213821e10961d5159f54972cfdbfa97b2f/benchmarks/go-functional/README.md). Use the bounded Wasmtime runner for generated code. A gofmt pass does not imply a behavioral pass.

## Review alternatives

The capture directory contains the model ID, responses, summary and pending cases. Keep it local. For Markdown, inspect each pending insertion in its full sentence. In `review.json`, map its case ID to an object containing the exact `sha256` from `pending.json`, a `grade` of `alternate` or `reject`, and a short `note`. Do not label exact matches or empty answers. Reject inventions, repetitions that give the wrong fact and completions that collide with the suffix. Give credit for a grammatical and grounded alternative that could be accepted as written.

```sh
.venv/bin/python scripts/benchmark.py score markdown --folder outputs/bench/editor
```

Re-scoring is offline. The score binds each review to the inserted text by hash. Until pending reaches zero, usable and wrong earlier matches are partial counts. An earlier match is an insertion found at word boundaries in the preceding text, allowing outer backticks and a final period to differ. Useful retrieval and harmful copying should be reported separately. Pair scores require two exact matches. Neither metric estimates developer acceptance or rules out memorization of training material.

---

[Documentation](../README.md) · [Evaluation](README.md) · [Glossary](../reference/glossary.md)
