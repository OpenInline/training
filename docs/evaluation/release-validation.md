# How we review a release

[Model formats](../models/README.md) · [Reproducibility limits](../reference/reproducibility.md) · [Credits and corrections](../datasets/licensing.md)

This is a guide to interpreting release evidence and planning equivalent checks. The public tools cover individual steps. Package construction, private panel replays and the full publication process are separate.

## Before packaging

1. **Freeze the candidate.** Record base and tokenizer revisions, ordered input hashes, adapter settings, selected step and selection rule. Preserve the reason for choosing it over the last step or the loss minimum.
2. **Trace the sources.** Review the consumed rows, credits, exclusions, notices and any teacher involvement. Distinguish selection of source answers from training on generated text.
3. **Check the adapter.** Verify architecture, dimensions and finite values against the matching base. For a supported recipe, use [the PEFT check](../training/README.md#5-check-the-selected-adapter).
4. **Compare recall with base.** Use the same prompts and decoding limits for both routes. Discount text visible in the prompt. Examine long matches, adapter-only matches, altered identifiers and excluded-source probes separately. Keep raw examples private.

The [Go 1.5B v0.4.0 checks](../models/go/v0.4.0.md#distribution-checks), [Go v0.3.0 checks](../models/go/v0.3.0.md#distribution-checks) and [Markdown v0.2.0 checks](../models/markdown/v0.2.0.md#licensing-and-distribution-checks) describe their sample sizes and thresholds. Passing a bounded probe cannot rule out memorization.

## Verify the files that ship

For each model size, start with a new directory. Keep a read-only copy of the selected adapter and a manifest outside the package. An export that loads successfully can still have the wrong weights.

| Build | Check before measuring quality |
|---|---|
| PEFT LoRA | Match the base revision, target modules, layer indices, rank and scale. Compare the saved factors with the selected checkpoint. |
| Fused BF16 | Reload the weights. For our standard LoRA, recompute each modified matrix as `W + (alpha / rank) × B × A` in FP32 and round once to BF16. Verify unchanged tensors and tied embeddings separately. |
| MLX 8-bit and 4-bit | Check every shard against its index, the quantization mode, group size and tokenizer. When claiming a benchmark for the same build, compare the actual tensors against that build. |
| GGUF Q8_0 and Q4_K_M | Check architecture, model version, special tokens, tensor shapes and quantization types. For a metadata-only change, verify that the tensor payload is unchanged. |

A hash identifies a particular serialization. If only the headers differ, compare names, shapes, dtypes and tensor bytes before concluding the model changed. Different precisions need their own behavior checks.

## Compare what users will load

| Comparison | Question |
|---|---|
| Separate adapter against the same base | What changes when the adapter is enabled? |
| Original pair against fused BF16 | Did merging change the behavior under review? |
| Each quantized build against its predecessor and, where available, a matched base | Which gains and regressions survive at the target memory budget? |
| Token IDs against streamed chunks and visible text | Did generation or editor processing cause the difference? |

Hold the runtime and precision fixed within a comparison. If they differ, name both. Include errors that the editor cannot reliably catch, such as an invented field or a comparison against the wrong operand. Report missing comparisons explicitly.

### Check the first space

For a gap after `return a +`, compare the token IDs, full decode, streamed text and final insertion. Test a single leading space, a space-only completion, indentation already in the buffer and a multi-byte character split across chunks. A missing space in streamed text can change exact match even when a Java expression still compiles.

In a saved Java replay, 1,967 of 17,584 streams omitted an initial space relative to full decoding. Preserving it changed 104 visible insertions and recovered 65 exact matches, all on continuations. These are repeated prompts across related builds. We kept the original grades. This diagnostic applies to the tested decoder and does not establish how another endpoint handles whitespace.

Keep the original stream and record discrepancies separately. A space token followed by EOS is different from immediate EOS. The [instrumented MLX check](instrumented-inference.md#mlx-decoder-check) restores one leading ASCII space only when the token IDs confirm it. Other decoder discrepancies block scoring. Record the policy alongside the results. Never infer a missing space from streamed text alone.

## Record the release

List each size, selected step, version, base revision, file checksums, limits and known regressions. Include source credits, applicable notices, conversion details and a tested FIM example. Check clean downloads against the tagged manifests and confirm the intended default revision when publishing. Keep prior tags available for comparisons.

1. Inventory the allowed files and hashes. Include the card, licenses, notices and training credits in the checksum manifest. Keep prompts, captured outputs, optimizer files and private review material outside the upload.
2. Download the tagged release anonymously into an empty directory. Verify the manifest and run the card example. Record whether the check covered every weight byte or only server hashes, sizes and selected byte ranges.
3. Resolve the tag and the default branch separately. Check the previous tag, rendered card and links to sibling formats. Track pending hosting scans separately from local verification.

For example, the [Java release](../models/java/README.md) uses separate adapter and standalone repositories. At v0.2.0 we fully downloaded both adapters. For standalone weights we checked the Hub SHA-256, file size and byte ranges at the beginning, middle and end.

---

[Documentation](../README.md) · [Evaluation](README.md) · [Glossary](../reference/glossary.md)
