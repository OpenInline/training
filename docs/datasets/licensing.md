# Licenses, credits and corrections

Identify the artifact you intend to share before collecting notices. A repository can contain material from several sources.

| Artifact | Where to find its terms |
|---|---|
| Training software | [MIT license](../../LICENSE) |
| Published weights | OpenInline contributions use Apache 2.0. Each [tagged model](../models/README.md) includes its license, changes and credits. |
| OpenInline FIM | [Pinned source terms](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/blob/86f00b1089089f98441ad9105dd3a1475f1926dc/LICENSE.md), [notices](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/blob/86f00b1089089f98441ad9105dd3a1475f1926dc/NOTICE.md) and attribution indexes identify the sources. |
| Authored Markdown scenarios | MIT covers the original authored material. See [Decisions credits](https://huggingface.co/datasets/OpenInline/Markdown-Decisions/blob/294804040390f78853808f6e389fa7e356254cfe/ATTRIBUTION.md) and [Practice credits](https://huggingface.co/datasets/OpenInline/Markdown-Practice/blob/849b9c6a11ad66fa0118664ff63d9aac7551fe97/ATTRIBUTION.md). Natural passages keep their upstream terms. |

## Preserve the evidence

When preparing a subset, retain the originating revision, row IDs, transformations, credits, license files and applicable notices. For a checkpoint selected before the end of a fit, identify the rows it actually consumed. In [G07](provenance.md#go-g07), the 7B package covered 15,016 rows while the 1.5B package covered all 20,000.

Before distribution, review [source exceptions](provenance.md#distribution-review), [teacher involvement](../research/teacher-assisted-selection.md#publishing-selected-examples) and [long matches against training data](../evaluation/release-validation.md). Screening cannot establish authorship of every passage or guarantee that outputs will never reproduce it.

## Corrections and removals

Check the [current dataset instructions](https://huggingface.co/datasets/OpenInline/OpenInline-FIM#corrections-concerns-and-removal-requests) before reusing an older revision. Include the dataset name, revision, affected row or source and reason for the request. For sensitive details, contact models@openinline.dev privately. Avoid posting private material in public issues.

---

[Documentation](../README.md) · [Datasets](README.md)
