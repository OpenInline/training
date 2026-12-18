# How we review a release

[Model formats](../models/README.md) · [Reproducibility limits](../reference/reproducibility.md) · [Credits and corrections](../datasets/licensing.md)

This is a guide to interpreting release evidence and planning equivalent checks. The public tools cover individual steps. Package construction, private panel replays and the full publication process are separate.

## Before packaging

1. **Freeze the candidate.** Record base and tokenizer revisions, ordered input hashes, adapter settings, selected step and selection rule. Preserve the reason for choosing it over the last step or the loss minimum.
2. **Trace the sources.** Review the consumed rows, credits, exclusions, notices and any teacher involvement. Distinguish selection of source answers from training on generated text.
3. **Check the adapter.** Verify architecture, dimensions and finite values against the matching base. For a supported recipe, use [the PEFT check](../training/README.md#5-check-the-selected-adapter).
4. **Compare recall with base.** Use the same prompts and decoding limits for both routes. Discount text visible in the prompt. Examine long matches, adapter-only matches, altered identifiers and excluded-source probes separately. Keep raw examples private.

The [Go 1.5B v0.4.0 checks](../models/go/v0.4.0.md#distribution-checks), [Go v0.3.0 checks](../models/go/v0.3.0.md#distribution-checks) and [Markdown v0.2.0 checks](../models/markdown/v0.2.0.md#licensing-and-distribution-checks) describe their sample sizes and thresholds. Passing a bounded probe cannot rule out memorization.

## Compare what users will load

| Comparison | Question |
|---|---|
| Separate adapter against the same base | What changes when the adapter is enabled? |
| Original pair against fused BF16 | Did merging change the behavior under review? |
| Each quantized build against its predecessor and, where available, a matched base | Which gains and regressions survive at the target memory budget? |
| Token IDs against streamed chunks and visible text | Did generation or editor processing cause the difference? |

Hold the runtime and precision fixed within a comparison. If they differ, name both. Include errors that the editor cannot reliably catch, such as an invented field or a comparison against the wrong operand. Report missing comparisons explicitly.

## Record the release

List each size, selected step, version, base revision, file checksums, limits and known regressions. Include source credits, applicable notices, conversion details and a tested FIM example. Check clean downloads against the tagged manifests and confirm the intended default revision when publishing. Keep prior tags available for comparisons.

---

[Documentation](../README.md) · [Evaluation](README.md) · [Glossary](../reference/glossary.md)
