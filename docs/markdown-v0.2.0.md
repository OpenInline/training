# Markdown FIM v0.2.0

Choose **7B B104** for drafting English documentation, notes and reports when memory permits. **1.5B T78** is the smaller alternative. Both are R8 adapters for Qwen2.5-Coder Base. Their clearest gain over v0.1.0-rc1 is using nearby evidence to fill short factual gaps. Both can still guess a missing value or leave a formatting gap blank.

| Size | Switchable | Transformers | Apple silicon | llama.cpp |
|---|---|---|---|---|
| 1.5B | [LoRA](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-LoRA/tree/v0.2.0) | [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-BF16/tree/v0.2.0) | [8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-MLX-8bit/tree/v0.2.0) · [4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-MLX-4bit/tree/v0.2.0) | [Q8_0 and Q4_K_M](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-GGUF/tree/v0.2.0) |
| 7B | [LoRA](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-LoRA/tree/v0.2.0) | [BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-BF16/tree/v0.2.0) | [8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-MLX-8bit/tree/v0.2.0) · [4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-MLX-4bit/tree/v0.2.0) | [Q8_0 and Q4_K_M](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-GGUF/tree/v0.2.0) |

## Choose a build

Load the LoRA on the matching unmodified [1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b) or [7B](https://huggingface.co/Qwen/Qwen2.5-Coder-7B/tree/0396a76181e127dfc13e5c5ec48a8cee09938b02) Base when switching adapters. Every standalone checkpoint already includes the update. For Apple silicon, prefer MLX 8-bit when it fits. For llama.cpp, select one GGUF file. Use Q8_0 for more precision or Q4_K_M for lower memory use.

The model cards include runnable examples. To download just the 7B adapter and verify its files, use a fresh directory and the Hugging Face CLI.

```sh
hf download OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-LoRA \
  --revision v0.2.0 --local-dir ./markdown-7b-v0.2.0

(cd markdown-7b-v0.2.0 && shasum -a 256 -c SHA256SUMS)
```

Use the raw fill-in-the-middle prompt, greedy decoding and a short generation limit. An immediate end token means no suggestion. Preserve whitespace around the gap. Check names, dates, URLs and commands before accepting an insertion.

## What changed

We compared the old and new adapters on a separate MLX 8-bit base at each size. The same 600 requests covered 72 natural excerpts, 132 formatting gaps, 12 intact cursors, 192 answerable fields and 192 unresolved fields. We replayed greedy responses through OpenInline 0.10.1 with a 24-token cap.

| Adapter | Useful writing /72 | Formatting exact /132 | Intact stops /12 | Supported exact /192 | Unsupported offers /192 ↓ |
|---|---:|---:|---:|---:|---:|
| 1.5B R5 step 52 | 36 | 75 | 10 | 131 | 192 |
| 1.5B R8 T78 | 36 | 68 | 12 | 185 | 119 |
| 7B R5 step 78 | 46 | 90 | 10 | 144 | 187 |
| 7B R8 B104 | 50 | 80 | 11 | 184 | 54 |

Writing scores are blinded AI judgments. Natural excerpts came from the public training pool after overlap checks. The evidence prompts share 24 scenarios. Treat these as development comparisons. No user acceptance rate or independent test score is implied.

The 7B adapter filled six of 12 table separators exactly, down from 11. On some list items, two backends emitted identical IDs but one omitted a leading space from the stream. [Format-specific results and replay](research/markdown-practice.md#what-reached-the-editor) separate these effects. For a formatting-heavy workflow you can still pin the earlier [1.5B](markdown-1.5b.md) or [7B](markdown-7b.md) tag.

## Rebuild the training inputs

[Markdown Practice](https://huggingface.co/datasets/OpenInline/Markdown-Practice/tree/849b9c6a11ad66fa0118664ff63d9aac7551fe97) contains 22,504 unique fictional training requests and the R8 order manifests. Start in a new working directory with Python 3.12 and `hf` available. No GPU or model weights are needed to rebuild the inputs.

```sh
hf download OpenInline/Markdown-Practice --repo-type dataset \
  --revision 849b9c6a11ad66fa0118664ff63d9aac7551fe97 \
  --local-dir ./practice

cd practice
shasum -a 256 -c SHA256SUMS
```

From that directory follow the [pinned reconstruction guide](https://huggingface.co/datasets/OpenInline/Markdown-Practice/blob/849b9c6a11ad66fa0118664ff63d9aac7551fe97/REPRODUCE.md) to install the requirements and download the five Markdown shards from OpenInline FIM, two Markdown Decisions manifests and the shared tokenizer. The rebuild verifies the inputs and outputs against [recorded hashes](https://huggingface.co/datasets/OpenInline/Markdown-Practice/blob/849b9c6a11ad66fa0118664ff63d9aac7551fe97/recipes/identity.json). Use the ordered arrays rather than concatenating the unique requests.

| Release | Warm-up | Second stage | Presentations | Supervised tokens |
|---|---|---|---:|---:|
| 1.5B T78 | All 192 updates of J | First 78 updates of A | 25,854 | 92,000 |
| 7B B104 | All 192 updates of J | All 104 updates of B | 27,496 | 105,886 |

Both models started independently at their own size. The 7B warm-up was called W during training. The input order is J for both sizes. Carry the adapter factors forward and reset Adam between stages. A includes 16 rehearsal examples per regular update and B includes eight. The validation array V contains 1,248 examples and never enters an optimizer update.

A clean download of all three datasets and the tokenizer reproduced the eight output files byte for byte against the original inputs. This rebuild covers the data and schedule. The repository's earlier [R4-public training commands](r4-public.md) do not implement the R8 two-stage fit. The [methods and limitations](research/markdown-practice.md) describe the training setup and checkpoint choices.

## Licensing and distribution checks

OpenInline model contributions use Apache 2.0. The authored Markdown Practice examples, manifests and rebuild script use MIT. Reconstructed natural text retains its [source terms](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/blob/86f00b1089089f98441ad9105dd3a1475f1926dc/LICENSE.md). The model repositories include credits and notices.

We screened 1,315 prompts against each adapter and the corresponding BF16 base with up to 128 generated tokens. Short source matches occurred. Neither adapter reached the long-match thresholds of 50 model tokens or 40 lexical units. One 7B probe repeated a digit up to the generation cap. These bounded checks do not rule out memorization. Keep suggestions short and review sensitive text.
