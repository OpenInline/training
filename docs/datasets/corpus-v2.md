# Corpus v2 · Seven-language dataset inventory

**Corpus snapshot · 16 December 2026** · [Public recipes](README.md) · [Markdown results](../research/markdown/practice-and-rehearsal.md) · [Evaluation methods](../evaluation/checkpoint-selection.md)

**Go, Java, Markdown, Rust and TypeScript have releases based on this collection.** [G08](../models/go/v0.3.0.md) and [G07](../models/go/v0.2.0.md) used a mixture of public Go rows and G06 examples. Markdown used the original `decisions-6k` selection and later variants. Java used custom selections of public FIM rows. Rust and TypeScript combined public source gaps with original exercises. The inventory distinguishes development studies from published models.

The [public dataset](https://huggingface.co/datasets/OpenInline/OpenInline-FIM) is a filtered training edition with 283,282 default and 287,211 total examples. The larger inventory below describes the local parent collection. Its optional tasks and evaluation panels are excluded from the release. The [first training run](../getting-started/first-training-run.md) uses separate historical Go and Markdown inputs.

## Inventory

A natural gap is an insertion removed from an existing source file. The three natural columns count gaps. Optional training tasks use separate files for unit tests or structured Markdown. Counts exclude alternative training views and extra evaluation cursors.

| Language | Natural train | Natural validation | Natural held test | Optional train | Corpus v2 training evidence |
|---|---:|---:|---:|---:|---|
| Go | 65,346 | 2,070 | 4,510 | 10,000 | G07 and G08 mixture, plus [G09 practice](provenance.md#go-g09) at both sizes |
| Rust | 50,134 | 2,411 | 3,482 | 1,510 | [RS2-B](../models/rust/v0.1.0.md), custom mixture at both sizes |
| Python | 40,081 | 2,136 | 3,550 | 3,328 | [PY1–PY3](../research/python-and-rust.md#python), development only |
| Java | 47,316 | 1,973 | 3,274 | 5,029 | [J1 through J4](../research/java/completion-boundaries.md) and [J5](../research/java/evidence-practice.md), custom mixtures |
| JavaScript and JSX | 36,737 | 2,369 | 4,921 | 3,397 | [Transfer from TS2](../models/typescript/v0.1.0.md#javascript-and-jsx), no dedicated fit |
| TypeScript and TSX | 57,772 | 2,343 | 5,585 | 7,389 | [TS2](../models/typescript/v0.1.0.md), custom mixture at both sizes |
| Markdown | 23,726 | 1,248 | 2,798 | 1,295 | Selected mixtures only |
| **Total** | **321,112** | **14,550** | **28,120** | **31,948** | |

The natural training files total 966.4 MB in JSONL. They contain 215,164,360 prompt tokens and 4,752,602 supervised tokens including end-of-sequence (EOS) markers. The model processes the full context. Only the supervised tokens contribute directly to the loss.

### Which selections have been trained?

Of the original 48 training selections, **one has a completed fit**. A selection counts as trained when a run used it for optimizer updates. Shared rows, successful preflight, editor replay and benchmark runs alone do not qualify. Each selection is a complete alternative. Concatenating the files would duplicate many examples.

| Selection | What it tests | Evidence so far |
|---|---|---|
| `6k`, `20k`, `50k`, `all` | Natural examples at increasing scale. All seven languages have nested 6k and 20k subsets. Go, Rust and TypeScript also have 50k. | No standalone fits at any size, including the full Markdown pool. |
| `context-6k` | Swap 900 pilot positions for stronger local clues. Total prompt and supervised token counts match the ordinary pilot. Sources can change. | No fits in any language. |
| `closed-6k` | Replace 240 pilot positions with intact cursors that require immediate EOS. | No standalone fits. Its effect relative to the natural pilot remains unknown. |
| `tasks` | Complete unit tests in code or lists, headings and tables in Markdown. | None of the 31,948 supplementary tasks has been evaluated as a training selection. |
| Markdown `balanced` and `workplace` | Give documentation, notes and reports equal weight. | Neither selection has a fit. Results on prose validation panels do not test these training mixes. |
| Markdown `decisions-6k` | Combine 5,520 natural insertions, 240 supported decisions, 120 intact stops and 120 missing facts. | R1 completed. It scored 78/880 exact regular insertions against 77 for base and 101 for MD9. |

### Go release mixture

G07 used 18,063 public Go examples and 1,937 retained G06 gaps. It is a [separate selection](provenance.md#go-g07) outside the original 48. The [G08 capacity study](../research/go/adapter-architecture.md) kept the same examples and training order. [G09-C](../research/go/ordinary-practice.md) added 2,500 ordinary gaps before this stage. These studies do not test the standalone Go `20k` subset.

### Java research mixtures

The [Java studies](../research/java/completion-boundaries.md) used 20,000 examples per full fit. The mixtures include shorter spans reconstructed from public source gaps. They are separate from the original 48 selections. The [teacher-assisted selection study](../research/teacher-assisted-selection.md) distinguishes finding missed examples from establishing a gain after training.

### Later Markdown experiments

The [study results](../research/markdown/completion-quality.md) cover seven further fits on overlapping data. R3 Mixed was trained twice with different adapter architectures. All eight fits from R1 through R3 reached step 92. The comparisons test specific interventions and leave the effect of individual sources and genres open.

| Study | Completed fits (7B unless noted) | Prepared alternatives without a fit |
|---|---|---|
| R2 | `matched-long`, `matched-short`, `compose` and `retrieve` | `same-prompts`, `compose-missing`, `retrieve-missing` and `unmarked` |
| R3 | `mixed` with full-depth and attention-only adapters, and `intact` with a full-depth adapter | `facts`, `absent` and `conflict` |
| [R4](../research/markdown/dataset-design.md#r4-paired) | [Paired and ten](../research/markdown/r4/README.md) plus three Paired objective variants, two starts each | `positive`, `twenty` and `third` |
| [R5](../models/markdown/v0.1.0-rc1-1.5b.md#training-and-reproducibility) | 1.5B and 7B on revised R4-public Paired data, seed 702 | Second initialization deferred |
| [R6](../research/markdown/practice-and-rehearsal.md#r6-selecting-examples) | Two matched 1.5B selections using source labels | No 7B transfer |
| [R7 and R8](../research/markdown/practice-and-rehearsal.md) | 1.5B and 7B regular mixtures plus staged lookup practice | R8 half-dose rehearsal tested only at 7B |

The full Markdown pool contains 17,814 documentation gaps, 1,901 notes and 4,011 reports. Research abstracts account for 3,034 of those reports. A gain on that mix could hide weak performance on everyday notes or project updates. The 5,700-row `balanced` subset includes abstracts. The 1,152-row `workplace` subset excludes them and samples one gap per document. A direct comparison also changes size and selection criteria.

## Collection and review

- **Sources.** We used pinned GitHub revisions, Rust crates, Python source distributions and project files discovered through Hugging Face and checked against upstream revisions. Markdown also draws from technical proposals, research abstract metadata and English public-sector writing. The language screen targets substantial non-English passages and comments.
- **Provenance.** Row indexes link selected gaps to source revisions, file or article identifiers, transformations, hashes and applicable notices. Recorded terms include MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, CC0-1.0 and OGL-UK-3.0. We record project and dataset terms separately. For Hub project files we check the selected bytes at the upstream revision and retain the applicable license texts and notices. Keep disputed examples out of fits and review rights, attribution, withdrawals and memorization before any release.
- **Separation.** A shared owner registry keeps related projects together across languages and respects earlier training and evaluation reservations. We compare file fingerprints and normalized passages across partitions, earlier datasets and public benchmark references. These include HumanEvalPack, MultiPL-E and HumanEval Infilling. Owner identity is an imperfect proxy for independence. Exposure during base pretraining remains unknown.
- **Quality checks.** Filters target generated and vendored text, conflicting notices, sensitive strings and ambiguous source records. We check Qwen token budgets, loss masks and reference insertions through OpenInline replay. Reader checks passed for 62 training and validation files. These checks establish that the selected inputs can be read and scored. Model behavior requires a fit and a comparison.

**Repetition remains an open question.** Across the natural training pool, no complete target appeared on either visible side after case folding and whitespace removal. Partial matches remain. This filter can also exclude useful identifier retrieval. Later Markdown variants deliberately test that behavior. Measure correct reuse in an open gap alongside immediate EOS when the term is already present.

## What would establish a gain?

For each programming language, compare an unadapted base and a fresh natural `6k` fit on identical validation requests. Report editor-visible accuracy, useful offers lost to silence, intact stops and functional outcomes separately. For Go, include G07 and G06 as additional references and disclose the different training budgets. For JSX and TSX, report component edits separately from ordinary script edits.

Additional cursor positions and authored controls bring the main evaluation to 25,638 validation requests and 55,480 held requests. Several requests can share one source. Keep linked variants together when estimating uncertainty. Use validation for development and keep the held test sealed until the comparison is fixed.

For Markdown, compare `closed-6k` with `decisions-6k` to estimate what changed when explicit factual decisions replaced some intact and natural examples. Review documentation, notes and reports separately. Track [correct stops and false silence](../research/markdown/abstention.md) alongside exact answers. A completed fit alone cannot establish that a mix improves the editor.

---

[Documentation](../README.md) · [Datasets](README.md)
