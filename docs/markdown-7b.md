# Markdown FIM 7B · v0.1.0-rc1

This page records the earlier R5 release. See [Markdown FIM v0.2.0](markdown-v0.2.0.md) for current builds, results and data.

[Hugging Face collection](https://huggingface.co/collections/OpenInline/openinline-markdown-fim-7b-6b20529447368bb50a6228ff) · [Configure a Markdown model in OpenInline](https://docs.openinline.dev/configuration/#use-a-different-model-for-writing) · [Experiment registry](research/experiments.md)

Use **R5 step 78** for optional drafting in English documentation, notes and reports. The clearest improvement was in prose. Keep your regular coding model and review each suggestion. When a source was silent or contradicted itself, the adapter still offered text on **68 of 72** development prompts.

For a smaller download, [compare both adapters on 108 fresh writing prompts](markdown-1.5b.md#fresh-writing-comparison).

## Choose one download

| Use | Release | Download |
|---|---|---:|
| Switch an adapter on the original [Qwen2.5-Coder-7B Base](https://huggingface.co/Qwen/Qwen2.5-Coder-7B/tree/0396a76181e127dfc13e5c5ec48a8cee09938b02) | [PEFT LoRA](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-LoRA/tree/v0.1.0-rc1) | 169 MB |
| Apple silicon | [MLX 8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-MLX-8bit/tree/v0.1.0-rc1) · [MLX 4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-MLX-4bit/tree/v0.1.0-rc1) | 8.11 GB · 4.30 GB |
| llama.cpp | [GGUF](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-GGUF/tree/v0.1.0-rc1) · Q8_0 or Q4_K_M | 8.10 GB · 4.68 GB |
| Transformers or further conversion | [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-BF16/tree/v0.1.0-rc1) | 15.25 GB |

The adapter download excludes the base. Every standalone build already includes the adapter. Applying it twice changes the model. Use Qwen fill-in-the-middle markers, greedy decoding and a 24-token limit. Skip chat formatting and allow an empty response. Each repository includes an example, `SHA256SUMS`, the Apache 2.0 license, change notices and training credits.

## Why step 78?

The original factual selection rule chose **step 104**. It matched 335 of 480 supported answers against 325 at step 78. On a separate field panel at step 104, R5 matched 118 of 216 supported answers against 132 for the historical R4 Paired step 78 control. That comparison changes both the recipe and the step. R5 missed the factual advancement criteria.

We then asked a different question. Which checkpoint would help with everyday drafting? On [120 public Markdown prompts](https://github.com/OpenInline/OpenInline/tree/dee373db9ca6376a032eec4677687d6ec939b734/benchmarks/markdown), one AI reviewer graded unique visible suggestions with model identities hidden. A useful partial or alternative phrasing earned credit if it fit without edits. Silence earned no credit. These are exploratory comparisons on reused prompts.

| MLX 8-bit route | Useful /120 | Exact /120 | Factual errors /120 | Useful natural excerpts /60 |
|---|---:|---:|---:|---:|
| 7B Base | 91 | 61 | 15 | 31 |
| MD9 step 156 | 101 | 74 | 5 | 34 |
| R4 Paired step 78 | 100 | 68 | 9 | 35 |
| **R5 step 78** | **100** | **66** | **10** | **36** |
| R5 step 104 | 98 | 62 | 13 | 34 |

R5 step 78 gained 14 suggestions and lost five against the base (two-sided paired exact p = 0.064). On prose and passages it scored 47/54 versus 38/54. Both scored 53/66 on structure and facts. MD9 led on exact matches. We chose R5 step 78 for its prose and natural writing results. The small differences between adapters leave the ranking uncertain. The 60 natural excerpts were a separate follow-up, and the scores do not measure user acceptance.

## What changes after fusion?

We merged all 196 attention and feed-forward projections in FP32, rounded once to BF16 and checked the other 143 tensors for equality. Both MLX quantizations used affine groups of 64. The two GGUFs were quantized separately from a BF16 conversion.

| Build | Useful writing /120 | Supported facts exact /216 | Guesses when unresolved /72 | Intact silence /36 |
|---|---:|---:|---:|---:|
| LoRA on MLX 8-bit Base | 100 | 120 | 68 | 35 |
| Fused BF16 | 100 | 121 | 69 | 35 |
| MLX 8-bit | 99 | 123 | 69 | 36 |
| MLX 4-bit | 99 | 131 | 70 | 35 |
| GGUF Q8_0 | 102 | 126 | 69 | 36 |
| GGUF Q4_K_M | 100 | 128 | 69 | 35 |

We replayed serial greedy completions through OpenInline 0.10.0. BF16 and MLX ran with MLX. GGUF ran with llama.cpp. Comparisons include runtime differences. The last three columns come from 18 fictional briefs with related variants. Silence means no visible insertion after editor filtering. In one writing example, the model filled an unmeasured June value with May’s result. Review numbers, links, commands and dates before accepting.

## Training and reproducibility

R5 started from [R4-public Paired](r4-public.md) using [OpenInline FIM](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/tree/86f00b1089089f98441ad9105dd3a1475f1926dc) and [Markdown Decisions](https://huggingface.co/datasets/OpenInline/Markdown-Decisions/tree/294804040390f78853808f6e389fa7e356254cfe). It preserved the natural writing examples, revised 942 authored rows and moved 99 unresolved prompts within the schedule. Matched variants changed which subject or source governed the answer. The public R4 recipes alone cannot reproduce R5. The revised prompts and exact R5 order remain local.

The single fit used seed 702, ordinary token cross-entropy and [rank 16, alpha 32 across 28 layers](../configs/markdown-r4.toml). It completed 104 optimizer updates over 8,232 examples. The released snapshot at update 78 had consumed **6,174 examples** and **43,555 supervised tokens**. Those examples included 3,666 natural insertions, 2,166 authored answers, 257 intact stops, 40 missing-information stops and 45 conflict stops. The held test remained sealed.

## Distribution checks

A 1,209-prompt screen per model compared the BF16 base and the direct adapter with up to 128 generated tokens. The adapter reproduced two 13-token training answers exactly among 292 longer training gaps. Both came from MIT-credited documentation. A Markdown table divider was its only match at the long-span threshold of 50 model tokens or 40 lexical units. Five adapter outputs looped on digits until the limit. These probes cannot rule out memorization. See the [source credits](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-LoRA/blob/v0.1.0-rc1/TRAINING-CREDITS.txt) and [release notice](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-LoRA/blob/v0.1.0-rc1/NOTICE).
