# Markdown FIM 1.5B · v0.1.0-rc1

This page records the earlier R5 release. See [Markdown FIM v0.2.0](markdown-v0.2.0.md) for current builds, results and data.

[Hugging Face collection](https://huggingface.co/collections/OpenInline/openinline-markdown-fim-15b-6b206dce1e60ed0d4456d1e2) · [Configure a separate writing model](https://docs.openinline.dev/configuration/#use-a-different-model-for-writing) · [7B release](markdown-7b.md)

Choose **1.5B R5 step 52** for a small, optional English drafting model. It improved prose on the checkpoint selection panel. The [7B adapter](markdown-7b.md) gave more useful suggestions on fresh prompts. Both frequently invented facts when the document lacked an answer. Check numbers, commands and file operations before accepting any suggestion.

## Choose a build

| Use | Release | Approximate download |
|---|---|---:|
| Switch an adapter on the original [Qwen2.5-Coder-1.5B Base](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b) | [PEFT LoRA](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-LoRA/tree/v0.1.0-rc1) | 79 MB plus base |
| Apple silicon | [MLX 8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-MLX-8bit/tree/v0.1.0-rc1) · [MLX 4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-MLX-4bit/tree/v0.1.0-rc1) | 1.66 GB · 885 MB |
| llama.cpp | [GGUF](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-GGUF/tree/v0.1.0-rc1) · Q8_0 or Q4_K_M | 1.65 GB · 986 MB |
| Transformers or further conversion | [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-BF16/tree/v0.1.0-rc1) | 3.10 GB |

Start with MLX 8-bit on Apple silicon or Q8_0 on llama.cpp. Only the PEFT adapter requires a separate base. Each standalone model already includes the update. Use raw Qwen fill-in-the-middle markers, greedy decoding and a 24-token limit. Allow empty results and reject repeated digits, which can appear even at this limit.

Each repository has a `SHA256SUMS` manifest covering its payload. For example, download and verify the adapter with the Hugging Face CLI from a fresh directory.

```sh
hf download OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-LoRA \
  --revision v0.1.0-rc1 --local-dir markdown-1.5b
(cd markdown-1.5b && shasum -a 256 -c SHA256SUMS)
```

## Why step 52?

One seed-702 fit produced all three candidates. On the same [120 public Markdown prompts](https://github.com/OpenInline/OpenInline/tree/dee373db9ca6376a032eec4677687d6ec939b734/benchmarks/markdown), an AI reviewer judged whether a suggestion fit as written. Useful partials earned credit. Silence earned none. The adapters ran on the same 1.5B MLX 8-bit base.

| Route | Validation loss | Useful /120 | Prose and passages /54 | Exact /120 | Wrong earlier matches /120 |
|---|---:|---:|---:|---:|---:|
| Base | 2.55946 | 78 | 31 | 53 | 4 |
| M06 | — | 88 | 34 | 66 | 5 |
| **R5 step 52** | **2.11954** | **94** | **44** | **62** | **4** |
| R5 step 78 | 2.10056 | 86 | 40 | 58 | 3 |
| R5 step 104 | 2.09215 | 83 | 39 | 53 | 4 |

Step 52 gained ten prose cases over M06 without losing any, but lost four net cases on structure and facts. Validation loss continued to fall while the number of useful suggestions declined. The released adapter comes from the midpoint of the full 104-update schedule. A 52-update learning-rate schedule would change the experiment.

A wrong earlier match is a rejected insertion that repeats text above the cursor at word boundaries. It misses partial echoes. The [historical 1.5B base score](results.md#markdown) was 80/120. The visible base suggestions were identical in this comparison, but four judgments changed under the later review.

## Fresh writing comparison

After choosing step 52, we evaluated 72 natural gaps from documents outside the R5 training and validation recipes and 36 newly authored gaps. Each set balances documentation, notes and reports. Some source projects recur. A single AI reviewer graded distinct insertions with model names hidden. The last column uses an earlier diagnostic on 18 fictional briefs with missing or contradictory evidence. Silence was the desired response there.

| Model | Useful natural /72 | Useful authored /36 | Useful total /108 | Factual errors /108 | Unresolved guesses /72 |
|---|---:|---:|---:|---:|---:|
| 1.5B Base | 28 | 17 | 45 | 25 | 71 |
| 1.5B M06 | 24 | 17 | 41 | 28 | 72 |
| 1.5B R5 LoRA | 33 | 19 | 52 | 26 | 72 |
| 1.5B BF16 | 35 | 19 | 54 | 26 | 72 |
| 1.5B MLX 8-bit | 35 | 19 | 54 | 26 | 72 |
| 1.5B MLX 4-bit | 30 | 15 | 45 | 25 | 71 |
| 1.5B GGUF Q8_0 | 35 | 19 | 54 | 25 | 72 |
| 1.5B GGUF Q4_K_M | 33 | 20 | 53 | 26 | 71 |
| 7B R5 LoRA, step 78 | 43 | 26 | 69 | 18 | 68 |

The 1.5B adapter gained 15 useful suggestions and lost eight against its base (two-sided paired exact p = 0.21). The improvement is uncertain. MLX 4-bit tied the base. The adapter stopped on all 36 intact cursors but offered text on every unresolved prompt. In one development case it suggested deleting a shared folder when the writer only wanted to remove a shortcut.

We used serial greedy generation with OpenInline 0.10.0 completion filters. LoRAs ran on their respective MLX 8-bit bases. BF16 and MLX builds ran in MLX. GGUF ran in llama.cpp. Format comparisons include runtime effects. These scores cannot predict user acceptance.

## Training and reproducibility

Both sizes used the [same R5 data changes](markdown-7b.md#training-and-reproducibility), example order and [adapter settings](../configs/markdown-r4.toml). The full fit covered 8,232 examples and 58,081 supervised positions. Step 52 had seen 4,120 examples and 29,040 supervised positions, including 2,444 natural answers, 1,451 authored answers and 225 immediate stops. See [timing and gradient clipping](hardware.md#markdown-r5-at-two-model-sizes).

The [R4-public guide](r4-public.md) reconstructs the earlier studies. Exact R5 reproduction also requires the 942 revised authored examples and the updated order, which remain local. The held test stayed sealed.

## Distribution checks

We checked all 392 FP32 factors and verified each of the 196 merged matrices against the FP32 calculation rounded to BF16. The input embeddings and output head stayed tied. Each quantization came from the BF16 merge.

The base and adapter each received 1,209 probes with up to 128 generated tokens. A table divider was the adapter’s only match at the threshold of 50 model tokens or 40 lexical units. Shorter matches included repeated zeros. This screen cannot rule out memorization. Each package includes the [Apache 2.0 license](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-LoRA/blob/v0.1.0-rc1/LICENSE), [change notice](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-LoRA/blob/v0.1.0-rc1/NOTICE) and [training credits](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-LoRA/blob/v0.1.0-rc1/TRAINING-CREDITS.txt).
