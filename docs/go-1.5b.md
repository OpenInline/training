# Go FIM 1.5B v0.1.0

This page records G06. See [Go FIM v0.3.0](go-v0.3.0.md) for current downloads or [v0.2.0](go-v0.2.0.md) for G07 results.

[Current collection](https://huggingface.co/collections/OpenInline/openinline-go-fim-15b-6b1d998a0118c08cae07283f) · [Training instructions](../TRAINING.md) · [Data selection](../DATASETS.md) · [Benchmark guide](../benchmarks/README.md) · [Official oMLX results](go-deployment.md)

The first OpenInline Go release uses **G06**, trained from [Qwen2.5-Coder-1.5B Base](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b). Choose the [PEFT adapter](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-LoRA/tree/v0.1.0) for dynamic switching on the unadapted base. For standalone inference, choose [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-BF16/tree/v0.1.0), [MLX 8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-MLX-8bit/tree/v0.1.0), [MLX 4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-MLX-4bit/tree/v0.1.0) or [GGUF](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-GGUF/tree/v0.1.0). These checkpoints already include the adapter.

## Reproduce the training inputs

Follow the [quick start](../README.md#quick-start) for dependencies and downloads. If you already have the pinned Go sources and validation data, run the following from the repository root. Use a separate data directory to retain an older prepared corpus.

```sh
make prepare-go
make verify-go
make verify-model
.venv/bin/python scripts/experiment.py go --size 1.5b
```

The model check and preflight require the original BF16 base and [training dependencies](../TRAINING.md). The last command prints the training plan. Only `--execute` starts training.

The [Go configuration](../configs/go-20k.toml) is unchanged from G04. The [new selection](../manifests/go-train.tsv) replaces 100 training gaps in place. The other 19,900 rows and the validation, development and final splits are unchanged. We initialized fresh LoRA factors with seed 702 and trained for one pass. Validation loss on 453 examples fell from 0.7643 to 0.3995 at the selected update 320. The optimizer saw 305,884 supervised tokens, including EOS.

| Artifact | SHA-256 |
|---|---|
| Canonical `go-20k/train.jsonl` | `c3a8115b50817aeeee8a3d0bf83001da65a52db10a6b7dc367fa7c0b77ddc9b6` |
| Released `adapter_model.safetensors` | `bd67abc69e862a2b96d9c6f27d642cf16d0afa7a6f30bb1a439183614466d702` |

The corpus digest is reproducible offline from the pinned sources. The adapter digest identifies the published file. Retraining on a different platform can yield different weights. To check the release without training, download the tagged adapter and verify its checksums.

```sh
hf download OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-LoRA \
    --revision v0.1.0 --local-dir outputs/go-1.5b-v0.1.0
(cd outputs/go-1.5b-v0.1.0 && shasum -a 256 -c SHA256SUMS)
```

## Results

| Route | New sample exact /200 | Final exact /582 | Confirmed /107 | Within 250 ms /107 | HumanEval-X Go /146 | Editor median / p95 |
|---|---:|---:|---:|---:|---:|---:|
| Q8 base | 100 | 221 | 48 | 45 | 129 | 157 / 462 ms |
| Q8 base + G06 | 118 | 280 | 53 | 53 | 129 | 85 / 185 ms |
| Fused BF16 | 114 | 275 | 53 | 53 | 129 | 95 / 229 ms |
| MLX 8-bit | 117 | 279 | 54 | 54 | 130 | 83 / 180 ms |
| MLX 4-bit | 101 | 252 | 49 | 49 | 126 | 78 / 160 ms |
| GGUF Q8_0 | 116 | 294 | 54 | 54 | 129 | 126 / 237 ms |
| GGUF Q4_K_M | 113 | 289 | 50 | 50 | 131 | 114 / 227 ms |

The 582-gap `go-final` suite is a regression test. G06 gained six exact matches over G04 and lost two. The 95% paired bootstrap interval for the difference spanned −0.19 to +1.63 percentage points. The change addressed source provenance while retaining comparable results.

For an additional release check, we sampled one line and one partial statement per project from 100 other Go repositories in a local module cache. This separate sample is outside the published benchmark suites. G06 gained 9 percentage points over the Q8 base (95% interval +4.5 to +14, 10,000 paired repository bootstrap draws). The selected short gaps cannot establish developer acceptance or rule out exposure in pretraining.

We used serial, cache-disabled requests on one Mac Studio. The first five rows used a development build of oMLX. The GGUF rows used llama.cpp v1.1.1. Latency covers 512 editor cases. Timely passes use the median of three attempts on each behavioral case. Up to four behavioral cases and one HumanEval-X case per route remained unresolved. Confirmed counts are lower bounds. Runtime handling of whitespace matters. Of 20 exact gains for GGUF Q8_0 over MLX 8-bit on the final suite, 18 differed only in surrounding whitespace.

## Reproduction risk

A separate BF16 adapter study screened 1,818 responses per route for contiguous matches of at least 50 model tokens or 40 lexical units against training windows. It excluded spans fully visible in the prompt. Of 57 flagged adapter outputs, 55 came from training-derived prompts. On 295 long training gaps, 36 adapter answers and 35 base answers began with the entire target. Six were unique to the adapter. The two unrelated matches were zero-byte literals and an alphabet sequence. This screening cannot establish absence of memorization. Review generated code and applicable attribution requirements before use.
