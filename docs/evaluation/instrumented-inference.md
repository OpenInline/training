# Instrumented FIM inference

[Training setup](../training/README.md) · [Decision scoring](../training/custom-datasets.md#score-editor-decisions) · [HTTP benchmarks](benchmarks.md)

Use this workflow to distinguish an immediate end-of-sequence token (EOS) from a suggestion hidden by the editor. It runs one local Qwen2.5-Coder Base model at a time, without a server or oMLX patches. The default backend is **PyTorch on CPU with BF16 weights**. An experimental MLX 8-bit path requires an explicit local model directory.

The tool records the generated token IDs, original decoder chunks, first-token EOS probability, strongest non-EOS alternative and its log probability. It also records the insertion after the pinned OpenInline processor runs. New MLX captures [check the stream against full decoding](#mlx-decoder-check) before editor processing. Generation continues until EOS or the token cap, even when the editor stops displaying more text. This measures quality. It does not simulate interactive latency.

## Prepare the editor

Use Python 3.12 with `requirements-train.txt`, Node.js 22 and npm. Follow the [base setup](../training/README.md#2-select-one-base) for the 1.5B or 7B model. For the example, verify the 1.5B base with `make verify-model`. Training and a running inference service are unnecessary.

Build [OpenInline 0.7.0](https://github.com/OpenInline/OpenInline/tree/3c241f351e68119451c145b227440478c6783db9) separately from any active extension checkout. The bridge verifies six compiled JavaScript files before loading them. The older HTTP suite has its own editor revision.

```sh
git clone https://github.com/OpenInline/OpenInline.git ../openinline-replay-070 &&
(
    cd ../openinline-replay-070 &&
    git checkout --detach 3c241f351e68119451c145b227440478c6783db9 &&
    npm ci &&
    npm run build
) &&
editor=../openinline-replay-070/out &&
py=.venv/bin/python
```

## Try a fictional panel

From the training repository, create a new example directory. The command prints the panel SHA-256 and separates the answer key from the 12 unlabeled requests. These requests exercise two evidence directions and six related states. They are only a smoke test.

```sh
demo=outputs/inference-demo &&
panel=$("$py" scripts/inference.py example --editor "$editor" --output-dir "$demo") &&
"$py" scripts/inference.py prompts --editor "$editor" --requests "$demo/requests.jsonl"
```

### 1. Check the plan

This shell function keeps the arguments identical between preflight and execution. Step zero loads the unadapted base during execution. The configuration specifies the intended adapter architecture for subsequent checkpoints.

```sh
capture_demo_base() {
    "$py" scripts/inference.py capture \
        --editor "$editor" --requests "$demo/requests.jsonl" \
        --panel-sha256 "$panel" --run demo --step 0 \
        --size 1.5b --config configs/markdown-10k.toml "$@"
}

capture_demo_base
```

Preflight verifies the base files, prompt controls, context budget and optional adapter. It prints the plan without loading the model for generation. Check the backend, revisions, file hashes, software versions, step and panel digest. Save the reported `plan_sha256` independently. A change to the plan requires another review.

### 2. Capture and replay

Set `PLAN_SHA256` to the reviewed digest. The following command **runs inference**. It needs all three flags together and a fresh output filename. Keep traces private because completions can contain source text.

```sh
capture_demo_base --execute --expected "$PLAN_SHA256" --output "$demo/base.trace.json"
```

Set `TRACE_SHA256` to the returned `trace_sha256`. Replay needs the requests, editor, trace and Python standard library. It makes no model calls. It verifies the trace digest, reconstructs each request, checks token and termination data and compares editor output before writing a scorer input.

```sh
"$py" scripts/inference.py replay \
    --editor "$editor" --requests "$demo/requests.jsonl" \
    --trace "$demo/base.trace.json" --trace-sha256 "$TRACE_SHA256" \
    --output "$demo/step-0000.json" &&
"$py" scripts/decisions.py score "$demo/panel.json" \
    --sha256 "$panel" "$demo/step-0000.json"
```

For a trained checkpoint, repeat preflight and capture with the same study label, configuration, backend, requests and panel digest. Replace `--step 0` with the positive step and add `--adapter` pointing to its PEFT directory. Use new filenames for every trace and replay. Each checkpoint has its own plan and trace digests. The scorer groups captures by their shared settings. Keep the original traces with the compact scorer inputs for auditing.

## Use your own requests

Supply UTF-8 JSONL with one cursor per line and exactly three fields. Keep expected completions and all scoring metadata outside this file.

```jsonl
{"language":"markdown","left":"Cover color is blue.\nPrint in","right":"."}
{"language":"go","left":"func sum(a, b int) int {\n\treturn a +","right":"\n}"}
```

- Supported language IDs are `go`, `rust`, `python`, `java`, `javascript`, `javascriptreact`, `typescript`, `typescriptreact` and `markdown`. Rust uses the generic rules in this pinned editor. The instrument uses responsive context, Qwen FIM, no external snippets, automatic multiline handling and serial greedy decoding. It allows 24 generated tokens for Markdown and 128 for code, within a 2,048-token budget.
- The `prompts` command returns prompt digests in file order. Repeated prompts after windowing fail. For [matched decisions](../training/custom-datasets.md#score-editor-decisions), use these digests to key the separate panel and freeze its SHA-256 before capturing. For general diagnostics, omit `--panel-sha256` and run replay without `--output`. The full trace already contains each visible insertion. The decision scorer requires complete matched groups.
- A positive `eos_margin` favors stopping. It is the first-step log probability of EOS minus that of the strongest non-EOS token. A tie can go either way. Only first token `151643` confirms immediate EOS. Nonempty raw text with empty visible text is a suppressed suggestion. Empty chunks can occur while decoding multi-byte characters, so preserve their order.
- Verify that checkpoint hashes correspond to the intended fit. The tool verifies the declared base and revision, selected layers, dimensions and finite FP32 factors. It checks the step against standard `step-NNNN` directory names. File identity alone cannot prove training provenance.

### MLX decoder check

New MLX plans pin `mlx-leading-space-v1`. The trace preserves the native `chunks` and their concatenation in `raw`. During capture the pinned tokenizer also decodes all generated IDs except a terminal EOS, keeping the last token at the length cap. The trace records this as `full_decode`. Check `decoder_status` per request and `decoder_counts` in the receipt.

| Status | Effect on the editor and scorer |
| --- | --- |
| `matched` | Pass the native stream through unchanged. |
| `leading_space_restored` | Full decoding equals one ASCII space followed by the native text. Restore it in the first nonempty chunk or, for a space alone, the final flush. |
| `mismatch` | Save the diagnostic trace without editor results and exit with an error. Replay refuses to score the capture. |

For example, token 220 followed by EOS can produce two empty native chunks. Full decoding yields one space. The scorer receives the space as `raw` and the editor can suppress it. Only first-token EOS counts as immediate stopping. See the [first-space checks](release-validation.md#check-the-first-space).

Offline replay checks the recorded relationship and reconstructs the editor input without loading a tokenizer. Older plans replay the original chunks. Compare checkpoints under the same decoder policy and keep historical scores separate.

## Optional MLX 8-bit backend

**Historical validation on one 7B configuration.** Before the decoder check, we repeated the [R3 Mixed](../research/markdown/completion-quality.md) selection panel on a Mac Studio M5 Ultra with MLX 0.32.5 and MLX LM 0.32.3.dev8+g0d4d3d04f. The base and four static checkpoints matched all 2,160 archived responses on token IDs, chunks, termination, first-step EOS probability and margin. Replaying both streams through OpenInline 0.7.0 gave identical visible insertions. The original comparison used the same MLX runtime with a different adapter loader. Other conversions and runtime versions need their own checks.

In an isolated Apple silicon environment with compatible `mlx` and `mlx-lm` packages plus the training dependencies, add `--mlx-base /path/to/local-q8` to preflight and capture. With `--execute` this path can use the GPU. The CPU default never imports MLX. No backend silently substitutes for another.

Use an unadapted affine 8-bit conversion with group size 64 and the original tokenizer. Check the conversion against your own conversion receipt. Preflight validates architecture and tokenizer, inventories local shards and binds them to the plan. It cannot infer the source revision from quantized weights alone. Each process applies one static adapter directly to the requested projections. Keep CPU and MLX comparisons separate. For a backend comparison, start with identical requests and examine token IDs, margins and visible text before comparing aggregate scores.

---

[Documentation](../README.md) · [Evaluation](README.md) · [Glossary](../reference/glossary.md)
