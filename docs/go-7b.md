# Go FIM 7B v0.1.0-rc1

This page records G06. See [Go FIM v0.3.0](go-v0.3.0.md) for current downloads or [v0.2.0](go-v0.2.0.md) for G07 results.

[Current collection](https://huggingface.co/collections/OpenInline/openinline-go-fim-7b-6b1dde33d5c4f52b0228a924) · [1.5B release](go-1.5b.md) · [Official oMLX results](go-deployment.md) · [Earlier experiments](results.md)

This release candidate uses **G06**. We replaced 100 training gaps from 73 excluded files, kept 19,900 gaps in place and trained fresh factors from [Qwen2.5-Coder-7B Base](https://huggingface.co/Qwen/Qwen2.5-Coder-7B/tree/0396a76181e127dfc13e5c5ec48a8cee09938b02). The earlier G04 run scored 339/582. The release candidate scored 345/582. The replacements addressed [provenance](../DATASETS.md). The small score difference alone tells us little about their effect on quality.

Choose the [PEFT adapter](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-LoRA/tree/v0.1.0-rc1) to switch specializations on the same 7B base. For standalone inference, [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-BF16/tree/v0.1.0-rc1), [MLX 8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-MLX-8bit/tree/v0.1.0-rc1), [MLX 4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-MLX-4bit/tree/v0.1.0-rc1) and [GGUF](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-GGUF/tree/v0.1.0-rc1) already include the adaptation. Apply it only once.

## Check the release

```sh
hf download OpenInline/Qwen2.5-Coder-7B-Go-FIM-LoRA \
    --revision v0.1.0-rc1 --local-dir outputs/go-7b-rc1
(cd outputs/go-7b-rc1 && shasum -a 256 -c SHA256SUMS)
```

The SHA-256 of `adapter_model.safetensors` is `6a7525b6fa1953a0c44cb360add2817e1be423c3d31cef3da801f2e80221ed32`. OpenInline contributions use Apache 2.0. See the tagged release for the upstream license and attribution notice.

## Rebuild the inputs

Follow the [quick start](../README.md#quick-start) and [7B base setup](../TRAINING.md#2-select-one-base). With the pinned sources available, run these checks before attempting a fit.

```sh
make prepare-go
make verify-go
make verify-7b
.venv/bin/python scripts/experiment.py go --size 7b
```

The canonical training JSONL has SHA-256 `c3a8115b50817aeeee8a3d0bf83001da65a52db10a6b7dc367fa7c0b77ddc9b6`. One pass used 20,000 examples, 305,884 supervised tokens and 320 updates. Seed 702 initialized 4,325,376 FP32 parameters on frozen BF16 weights. Rank 16, alpha 32 attention adapters covered Q/K/V/O in layers 16–27. We used eager attention and microbatches of two.

The [standard configuration](../configs/go-20k.toml) validates every 64 steps. This run reduced host synchronizations and validated only at steps 0, 160 and 320. Loss on 453 validation gaps fell from 0.47046 to 0.31606 to 0.31248. We selected 320 from those three checkpoints. The commands above check inputs and the standard plan. Retraining can produce different weights.

## Serial evaluation

| Route | Additional gaps /200 | Regression /582 | Behavioral /107 | HumanEval-X Go /146 |
|---|---:|---:|---:|---:|
| MLX 8-bit base | 115 | 303 | 61 | 138 |
| Same base with G06 | 130 | 345 | 69 | 139 |

The first two columns require exact editor insertions including whitespace. The additional sample contains two gaps per project from 100 projects. Both panels have seen development use. The last two columns count confirmed passes, with two unresolved behavioral cases on the base. HumanEval-X includes 146 eligible tasks out of 164. These are serial measurements on one Mac Studio using a development build of oMLX. They do not measure developer acceptance or concurrent serving.

A separate BF16 screen checked for matches of at least 50 consecutive model tokens or 40 lexical units against training windows after excluding fully visible spans. It flagged 79 of 1,818 adapter responses and 93 of 1,818 base responses. All 79 adapter flags came from training-derived prompts. On eight long gaps only the adapter reproduced the full target at the start of its reply. No insertion in 1,458 editor requests to the adapter crossed the threshold against training windows or the excluded files. Shorter matches remain possible. Review generated code for correctness and attribution.
