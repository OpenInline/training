# Go FIM v0.2.0

This page preserves the G07 release. For G08 downloads and the per-format comparison, see [Go FIM v0.3.0](go-v0.3.0.md).

Choose **1.5B** for the smaller download or **7B** for the highest exact match rate in this comparison. Both use G07. Use a PEFT LoRA to switch specializations on the matching unmodified Qwen2.5-Coder Base. A standalone checkpoint already includes the update. Applying the adapter twice changes the model.

| Size | Switchable | Standalone | Apple silicon | llama.cpp |
|---|---|---|---|---|
| 1.5B | [LoRA](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-LoRA/tree/v0.2.0) | [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-BF16/tree/v0.2.0) | [8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-MLX-8bit/tree/v0.2.0) · [4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-MLX-4bit/tree/v0.2.0) | [Q8_0 and Q4_K_M](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-GGUF/tree/v0.2.0) |
| 7B | [LoRA](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-LoRA/tree/v0.2.0) | [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-BF16/tree/v0.2.0) | [8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-MLX-8bit/tree/v0.2.0) · [4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-MLX-4bit/tree/v0.2.0) | [Q8_0 and Q4_K_M](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-GGUF/tree/v0.2.0) |

## Download and verify

An unpinned [Hub download](https://huggingface.co/docs/huggingface_hub/guides/download) follows `main`. Pin the tag for this release. Set `size` to `7B` for the larger adapter.

```sh
size=1.5B
out="outputs/go-$size-v0.2.0"
hf download "OpenInline/Qwen2.5-Coder-$size-Go-FIM-LoRA" \
    --revision v0.2.0 --local-dir "$out"
(cd "$out" && shasum -a 256 -c SHA256SUMS)
```

| Base revision | Selected step | SHA-256 of `adapter_model.safetensors` |
|---|---:|---|
| [1.5B Base](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b) | 320 | `d1b73cf0e90067e91fea7cfabc08844a10e70580d97b580ef0762ef7d7d734d0` |
| [7B Base](https://huggingface.co/Qwen/Qwen2.5-Coder-7B/tree/0396a76181e127dfc13e5c5ec48a8cee09938b02) | 240 | `0d0630a292515cac47ee113e29e88b2ff5920d7c6835c642f49c7d0a9e8367c7` |

## What changed from G06?

The [G07 mixture](../DATASETS.md#go-g07) replaces 18,063 of 20,000 training gaps while preserving the distribution of answer lengths and all 305,884 supervised positions. The two fits started from their respective BF16 bases with seed 702, rank 16, alpha 32 and FP32 adapters on Q, K, V and output projections in layers 16–27. Prompt length, source mix and batch composition changed together. The comparison cannot isolate the effect of adding repositories.

We checked loss on 512 examples and selected checkpoints by visible completions on a separate development screen. The screen included 534 natural edits from 74 owners and 296 diagnostic cases. Both fits ran 320 updates. The 7B release uses the first 240 updates, covering 15,016 rows and 229,458 supervised tokens. At step 320 its loss dropped from 0.3598 to 0.3582 while exact matches fell from 225 to 218.

| Natural screen, exact /534 | Base | G06 | Step 80 | Step 160 | Step 240 | Step 320 |
|---|---:|---:|---:|---:|---:|---:|
| 1.5B | 127 | 154 | 152 | 159 | 159 | **160** |
| 7B | 182 | 202 | 216 | 222 | **225** | 218 |

## Validation after selection

We compared one selected adapter per size with the corresponding base and previous release on the remaining 1,536 natural validation prompts from 219 owners. Each comparison used serial greedy generation with the same MLX 8-bit base, a 128-token limit and OpenInline 0.7.0 filtering. Replaying the saved streams through OpenInline 0.10.0 gave identical visible text. The sizes share prompts. The validation panels remain local and the held test stayed sealed.

| Size | Base exact | G06 exact | G07 exact | G07 gain over G06, percentage points | G07 offers |
|---|---:|---:|---:|---:|---:|
| 1.5B | 454 | 538 | 574 (37.37%) | +2.34 (95% interval +0.97 to +3.73) | 1,530 |
| 7B | 594 | 665 | 710 (46.22%) | +2.93 (95% interval +1.59 to +4.27) | 1,534 |

Intervals use 10,000 paired bootstrap samples of repository owners. Each size used one training seed. Ending the insertion at the right boundary accounted for 21 of 36 net gains at 1.5B and 29 of 45 at 7B. Some alternative answers are valid. The [older deployment study](go-deployment.md) measures G06 latency and behavior on different tasks. These G07 counts measure exact text only.

## Practical limits

- On 96 short identifier masks, the 1.5B MLX 8-bit build matched 73, the new 4-bit build matched 60 and the previous 4-bit build matched 67. Prefer 8-bit when memory permits. The cards report separate format checks.
- Every adapter guessed on all 72 missing-information cases. On 144 supported synthetic cases, G07 fell from 20 to 18 matches at 1.5B and from 63 to 56 at 7B versus G06. Review APIs, URLs and logic before accepting.
- Decode generated token IDs together to preserve leading spaces. Check the join with the suffix. In one editor test, a missing space joined `return` and `x`.
- Both adapters reproduced long training spans on training-derived prompts. The model cards describe the probes and provide source credits and license notices. Output can still require source review.

Earlier releases remain available as [1.5B v0.1.0](go-1.5b.md) and [7B v0.1.0-rc1](go-7b.md).
