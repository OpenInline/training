# Go FIM v0.3.0

Choose **7B** for the strongest natural completion results or **1.5B** for a smaller download. Both sizes use the G08 wide adapter at step 320. For a standalone build, start with MLX 8-bit on Apple silicon or GGUF Q8_0 with llama.cpp when memory permits.

**Already using 7B at 4-bit?** Keep [v0.2.0](go-v0.2.0.md) available. Both 7B 4-bit builds matched fewer reference insertions across the [507 supported requests](#format-comparison) than the previous release. The 1.5B 4-bit builds improved on that comparison.

| Size | Switchable | Standalone | Apple silicon | llama.cpp |
|---|---|---|---|---|
| 1.5B | [LoRA](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-LoRA/tree/v0.3.0) | [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-BF16/tree/v0.3.0) | [8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-MLX-8bit/tree/v0.3.0) · [4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-MLX-4bit/tree/v0.3.0) | [Q8_0 and Q4_K_M](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-GGUF/tree/v0.3.0) |
| 7B | [LoRA](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-LoRA/tree/v0.3.0) | [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-BF16/tree/v0.3.0) | [8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-MLX-8bit/tree/v0.3.0) · [4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-MLX-4bit/tree/v0.3.0) | [Q8_0 and Q4_K_M](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-GGUF/tree/v0.3.0) |

## Download and verify

Choose one download. A switchable LoRA requires the matching unmodified Qwen2.5-Coder Base. BF16, MLX and GGUF are standalone models with the adapter already merged. Install the Hugging Face CLI and run the following with a fresh output directory. Change `size` to `7B` for the larger adapter.

```sh
size=1.5B
out="outputs/go-$size-v0.3.0"
hf download "OpenInline/Qwen2.5-Coder-$size-Go-FIM-LoRA" \
    --revision v0.3.0 --local-dir "$out"
(cd "$out" && shasum -a 256 -c SHA256SUMS)
```

| Base revision | Initialization seed | SHA-256 of `adapter_model.safetensors` |
|---|---:|---|
| [1.5B Base](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b) | 1702 | `44a16c055f74ae9786a202247939aaf28aee920db27348effd026b16509dd15f` |
| [7B Base](https://huggingface.co/Qwen/Qwen2.5-Coder-7B/tree/0396a76181e127dfc13e5c5ec48a8cee09938b02) | 702 | `c81f91e9dc66a6841ae056866852c8bbf8f302886df2e1aa48203c056fde819c` |

The default branches serve v0.3.0. Pin `--revision v0.2.0` for the previous release and use a separate directory. Each model card includes a tested example. Supply the text on both sides of the cursor using Qwen fill-in-the-middle markers. Preserve whitespace when joining the result to the suffix.

## Adapter comparison

We used greedy serial inference on the same unadapted MLX 8-bit base per size with separate LoRAs. The 534 natural selection requests and the 1,536 natural validation requests have disjoint owners. Both panels had been used in earlier research. The counts below are from validation, after editor processing. Arrows run from v0.2.0 to v0.3.0. Incorrect copies are nonmatching insertions of at least four characters after trimming that already appear on one side of the cursor.

| Size | Base exact | v0.2.0 exact | v0.3.0 exact | Gained / lost vs v0.2.0 | Parse errors | Incorrect copies |
|---|---:|---:|---:|---:|---:|---:|
| 1.5B | 454 | 574 | 617 | 76 / 33 | 16 → 13 | 41 → 25 |
| 7B | 594 | 710 | 732 | 54 / 32 | 13 → 2 | 25 → 21 |

An exact match reproduces the original insertion. Other edits can also be useful. A parseable suggestion can change program behavior. The 1.5B gain repeated with two initializations. The new 7B adapter was trained once. See [layer coverage and paired comparisons](research/go-capacity.md) for the controls and uncertainty.

## Format comparison

Each arrow compares v0.2.0 to v0.3.0 on the same runtime. The 600 requests include 507 supported gaps, 21 intact cursors and 72 missing-evidence probes. The supported total includes 42 edits, 17 short gaps and eight basic checks in addition to the three displayed subsets. The smaller panel overlaps development material and deliberately emphasizes factual lookups.

| Build | Exact /507 | Natural /200 | Identifiers /96 | Supported facts /144 | Unwanted intact offers /21 ↓ |
|---|---:|---:|---:|---:|---:|
| 1.5B LoRA | 210 → 221 | 78 → 80 | 72 → 72 | 18 → 23 | 3 → 2 |
| 1.5B BF16 | 211 → 219 | 78 → 80 | 71 → 71 | 19 → 21 | 3 → 2 |
| 1.5B MLX-8bit | 213 → 220 | 79 → 80 | 73 → 71 | 18 → 23 | 3 → 2 |
| 1.5B MLX-4bit | 182 → 199 | 75 → 80 | 60 → 65 | 10 → 13 | 5 → 2 |
| 1.5B Q8_0 | 212 → 223 | 79 → 79 | 71 → 73 | 18 → 23 | 2 → 2 |
| 1.5B Q4_K_M | 209 → 217 | 78 → 82 | 72 → 70 | 18 → 17 | 1 → 2 |
| 7B LoRA | 283 → 282 | 89 → 93 | 85 → 86 | 56 → 52 | 0 → 1 |
| 7B BF16 | 286 → 285 | 90 → 94 | 85 → 88 | 58 → 53 | 0 → 1 |
| 7B MLX-8bit | 282 → 286 | 89 → 93 | 85 → 88 | 55 → 54 | 0 → 1 |
| 7B MLX-4bit | 280 → 276 | 95 → 92 | 83 → 88 | 53 → 46 | 0 → 3 |
| 7B Q8_0 | 281 → 286 | 89 → 93 | 84 → 88 | 53 → 52 | 0 → 1 |
| 7B Q4_K_M | 288 → 280 | 95 → 93 | 86 → 86 | 54 → 50 | 0 → 1 |

The adapter rows use an MLX 8-bit base. Standalone safetensors builds were evaluated through MLX and GGUF through llama.cpp. We used a 128-token limit and the G07 editor rules. Replaying all 7,200 new captures through OpenInline 0.11.0 produced identical visible suggestions. These counts do not measure live editor latency or acceptance.

- **1.5B** gained exact matches in every format on the combined panel. The adapter produced three severe repetition flags on targeted requests. MLX 4-bit recovered 65 short names, below the 71 for MLX 8-bit.
- **7B** improved on natural edits with the separate LoRA and the 8-bit builds. With direct BF16 inference on CPU, the separate adapter extended an empty-string condition to include whitespace. The fused BF16 model passed that case. MLX 4-bit treated the strings `null` and `undefined` as empty in one check.
- **All builds** offered text on every missing-evidence request. On the matched 4-bit comparison all four builds recovered more natural insertions than their unadapted bases but fewer supported facts. Check identifiers and conditions against the surrounding file. The tested MLX stream also dropped a leading space in one return expression.

### Comparing 4-bit models with the base

These results use the same 600 requests. Compare the unadapted base, v0.2.0 and v0.3.0 within each row. The base model recovered more supported facts, but it also introduced more parse errors in the visible natural and continuation edits. Only visible suggestions with a complete source file entered the parse check.

| Build | Exact /507 | Supported facts /144 | Parse errors |
|---|---:|---:|---:|
| 1.5B MLX 4-bit | 167 → 182 → 199 | 16 → 10 → 13 | 45 → 10 → 6 |
| 1.5B GGUF Q4_K_M | 199 → 209 → 217 | 27 → 18 → 17 | 39 → 3 → 3 |
| 7B MLX 4-bit | 265 → 280 → 276 | 63 → 53 → 46 | 22 → 1 → 1 |
| 7B GGUF Q4_K_M | 270 → 288 → 280 | 64 → 54 → 50 | 20 → 0 → 0 |

## Training data and settings

[Build and verify the G07 mixture](go-g07.md#build-the-mixed-study), then [check the shared optimizer schedule without training](go-g07.md#check-a-schedule-without-training). The group digest applies to both releases. The parameter counts and selected checkpoints in that preflight describe G07. Each checkpoint consumed 18,063 [OpenInline FIM](openinline-fim.md) examples and 1,937 retained [G06 examples](../DATASETS.md#go-g07) from Go Fix SFT. Both reached all 20,000 rows, including the 4,984 rows after the previous 7B checkpoint. No supplemental dataset or teacher-generated targets are needed.

The G07 training command uses a different adapter. For G08, start from the pinned BF16 base above and train FP32 factors at rank 16 and alpha 32 on all 28 blocks. Adapt `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj` and `down_proj`. Keep the example order at seed 702 even when the initialization seed is 1702. Use the original 10,000 two-row microbatches grouped into 320 updates, with 305,884 supervised tokens including EOS. The verified group digest is `0a99fb5f3900f78373b91f967f62fd37c854e4f5b9ea9cfaf5d21c6011c4a4d4`.

Use the G07 schedule with 27 warm-up updates, a peak learning rate of 0.0001 and a final rate of 0.000015. Clip the gradient norm at 1.0 and validate every 80 updates. The published adapters use ordinary token cross-entropy. The [distillation comparison](research/go-capacity.md#token-distillation) was a separate experiment. The public data recipe reconstructs the training inputs and schedule. The G08 experiment driver and selection panels are separate from that recipe.

## Distribution checks

The direct BF16 adapter and base each received 1,678 prompts per size. We checked for at least 50 consecutive model tokens or 40 lexical units of source overlap after discounting text visible in the prompt. At 1.5B, 49 adapter outputs matched training passages versus 86 for base. At 7B, both matched 70, with 23 matches unique to the adapter. All adapter matches came from training-derived prompts. Neither adapter crossed those thresholds against the 100 excluded windows. On follow-up probes with one identifier changed, the 1.5B adapter used the replacement in 39 of 48 cases and the 7B adapter in 56 of 69. These targeted checks cannot rule out memorization.

OpenInline model contributions use Apache 2.0. Each package includes the Qwen license, notices and training credits. Preserve the [source terms](../DATASETS.md#distribution-review) when reusing the data.
