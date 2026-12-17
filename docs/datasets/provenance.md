# Datasets and review boundaries

The selected training recipes use [pinned manifests](../../manifests) and never need a previous experiment directory. Downloaded files and generated examples stay under `OPENINLINE_DATA`, which defaults to `data/`. The [expected digests](../../manifests/expected.json) cover the exact ordered prompt and completion values in canonical UTF-8 JSONL, including whitespace. Verification rebuilds the outputs offline and compares every file, including notices and evaluation inputs.

## Expanded research collection

See the [Corpus v2 inventory](corpus-v2.md) for the seven-language split counts, sources, optional tasks and [training evidence by selection](corpus-v2.md#which-selections-have-been-trained). The complete research collection stays local. A [public training subset](openinline-fim.md) is available with per-row terms, credits and a pinned importer. The historical G06 and 10,200-row Markdown recipes below use separate pinned inputs.

## Markdown Decisions and R4-public

[Markdown Decisions](https://huggingface.co/datasets/OpenInline/Markdown-Decisions) contains original training scenarios, ordered study manifests and 1,080 development prompts. The [R4-public guide](../training/recipes/markdown-r4.md) combines those scenarios with five Markdown shards from OpenInline FIM. Keep the FIM attributions with the reconstructed studies. The separate 10,200-row recipe below uses different sources.

## Go G08

[Go FIM v0.3.0](../models/go/v0.3.0.md) reuses the [G07 mixture](#go-g07) and optimizer groups. Both selected checkpoints consumed all 20,000 rows through update 320. The 7B package therefore covers 4,984 more training examples than its predecessor. Use the [existing preparation and verification commands](../training/recipes/go-g07.md#build-the-mixed-study). No additional dataset is required.

## Go G07

[Go FIM v0.2.0](../models/go/v0.2.0.md) combines 18,063 training gaps from the direct Go shard of [OpenInline-FIM](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/tree/86f00b1089089f98441ad9105dd3a1475f1926dc) with 1,937 from G06. The selection spans 3,674 projects. The direct shard starts at four answer tokens. Retaining 800 two-token and 1,050 three-token gaps plus 87 longer examples filled the deficits in the G06 length distribution. Lengths exclude EOS.

The 1.5B checkpoint used all 20,000 gaps. The 7B checkpoint used 13,533 OpenInline-FIM and 1,483 G06 gaps through update 240. Preserve the source credit IDs and the Go Fix SFT pair IDs. Each package includes training credits for the rows consumed by its selected checkpoint. The 512 loss-validation rows use different owners from both training sources. The separate editor panels remain local.

## Go, 20,000 examples

The [Go 1.5B v0.1.0 release](../models/go/v0.1.0-1.5b.md) uses G06. Review of the [earlier G04 selection](https://github.com/OpenInline/training/blob/3669bb2fb2bde3f649c61d3a9c322238a3e95353/manifests/go-train.tsv) identified 73 files across 53 projects with provenance, generated-code or license signals. We removed all 100 affected gaps and excluded their near-duplicate clusters. The replacements use different functions on 100 retained files across 91 projects outside those 53. Each preserves the original gap kind and repository license label.

The [exclusion manifest](../../manifests/go-exclusions.tsv) records one set of fingerprints per retired gap. Both preparation and offline verification reject matches on any source pair ID, file digest, hashed near-cluster ID, normalized function hash or rendered prompt hash in this list. The historical 6,000-example pilot is unchanged and predates that review.

The [selection](../../manifests/go-train.tsv) uses the same pinned Go Fix SFT revision and file and repository checks described below. Each row names a source pair, Unicode offset and length, gap kind and a precomputed normalized function hash. The function hashes record the original duplicate screen. Reconstruction checks separation of these stored hashes, upstream near-clone clusters, repositories, files and rendered prompts. The scripts reconstruct selected gaps and do not rerun the earlier function mining process.

Training covers 16,024 files from 1,213 repositories with a cap of 40 rows per repository. There are 6,668 blocks and 3,333 of each other kind. Of the selected rows, 5,876 also appeared in the earlier 6,000-example pilot. Recorded licenses cover 11,541 Apache-2.0, 8,186 MIT, 133 BSD-3-Clause, 116 ISC and 24 BSD-2-Clause rows.

Use [validation](../../manifests/validation.tsv) for checkpoint choice. It has 453 rows, including some from the upstream train split that are on the protected list. The [development](../../manifests/go-dev.tsv) and [final](../../manifests/go-final.tsv) panels contain 257 and 582 further examples. They are disjoint from each other and the 20,000 training rows. Do not concatenate upstream splits. Generated indices under `go-20k/` join each row to its file, commit, license and digests. The generated notice bundle covers the selected training and evaluation sources.

## Markdown, 10,200 examples

Each of developer documentation, notes and reports contributes 3,400 examples. Within each domain, 70% of gaps have a suffix and 30% are at the end of the document. An independent validation set has 150 rows per domain. Training contains 1,040 examples from Go module documentation, 288 new public prose excerpts and 8,872 authored examples. The mix is mostly synthetic. It should not be treated as representative of natural writing.

- [Go modules](../../manifests/modules.json) are fetched from the public Go proxy by version. The pipeline checks archive SHA-256, Go h1, document and legal-file digests, and normalized license text. It reads the archives without executing code. Module organizations used for validation are excluded from the training module set.
- [Additional articles](../../manifests/articles.json) include Go proposals, Rust compiler team notes and Kubernetes community records. The downloader retrieves only the selected sources and licenses at their recorded Git revisions. SHA-256 covers the original bytes. Offsets refer to text after CRLF conversion. Source records use BSD-3-Clause, MIT and Apache-2.0 respectively.
- [Recipe indices](../../manifests/markdown-train.tsv) map each generated row to the corresponding source. The final field holds JSON arguments. Module rows specify repository, path, line and span choice. Article rows specify blob ID, offset and three span lengths. Other rows select a deterministic generator, scenario or paired variant in [scripts/md](../../scripts/md). Preserve row order because some seeds include the row number.
- Explicit earlier matches are limited to 279 selected training cases where retrieval can be useful. The build checks that count and rejects copying the last inline code span. A separate pair of diagnostic panels is kept out of training.

The generated `markdown-10k/licenses.txt` retains module and article notices. The output contains third-party text. Keep it outside the repository.

## Markdown R8

[Markdown Practice](https://huggingface.co/datasets/OpenInline/Markdown-Practice/tree/849b9c6a11ad66fa0118664ff63d9aac7551fe97) provides 18,432 practice requests, 3,240 regular structured examples and 832 additional rehearsal examples under MIT. The 22,504 unique examples include 5,868 immediate stops. A second 832 rehearsal slots in the full schedule revisit earlier practice rows. Neither the natural text nor the tokenizer is bundled.

[Rebuild the R8 inputs](../models/markdown/v0.2.0.md#rebuild-the-training-inputs) using pinned versions of all three datasets. Keep the [upstream attribution requirements](https://huggingface.co/datasets/OpenInline/Markdown-Practice/blob/849b9c6a11ad66fa0118664ff63d9aac7551fe97/ATTRIBUTION.md) with the resulting natural data. Both models use the same practice order. Their regular stages have different amounts of rehearsal and different selected endpoints.

## Later Markdown experiments

The [dataset design notes](../research/markdown/dataset-design.md) explain the separate natural writing, factual completion and stop examples used after the public recipe. They cover source families, paired variants, contamination checks and the [R4 results](../research/markdown/r4/README.md). Keep the archived manifests above intact when experimenting. New source material needs its own provenance and redistribution review.

The [R6–R8 studies](../research/markdown/practice-and-rehearsal.md#reconstructing-the-data) use a different training schedule. The later practice and rehearsal stages revisit some examples deliberately. The [Java mixtures](../research/java/completion-boundaries.md) also use selected public gaps with additional source-derived edits. The public recipes here do not recreate those runs.

The earlier v0.1.0-rc1 [1.5B](../models/markdown/v0.1.0-rc1-1.5b.md#training-and-reproducibility) and [7B](../models/markdown/v0.1.0-rc1-7b.md#training-and-reproducibility) releases used R5, a revision of R4-public Paired. Of the same 8,232 scheduled examples, the released checkpoints saw 4,120 and 6,174 respectively. The [1.5B credits](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-LoRA/blob/v0.1.0-rc1/TRAINING-CREDITS.txt) cover sources through step 52 and the [7B credits](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-LoRA/blob/v0.1.0-rc1/TRAINING-CREDITS.txt) through step 78.

## Distribution review

These checks support provenance review. They cannot determine authorship of every passage, detect every nested license, or resolve rights in model outputs. Review source exceptions, notice obligations and substantial verbatim reproduction before distributing weights or generated data. The short-term repetition tests measure copying from the current input. They do not test whether an adapter recalls training passages. Retain source and base-model terms separately from the repository software license.

---

## Original Go FIM pilot 001

The pilot contains 6,000 gaps from 5,393 Go Fix source pairs in 1,214 repositories. No repository contributes more than ten gaps. The only training source is the fixed Go code in the [pinned Go Fix SFT revision](https://huggingface.co/datasets/sumpterc/go-fix-sft/tree/2437eac046ed6318d9b42d332b54ca516bdb5959). The input code, instruction fields, chat templates, earlier model outputs, CodeSearchNet, Exercism and benchmark answers are excluded.

### What the original pilot checks establish

The [1.5B Base license](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/blob/df3ce67c0e24480f20468b6ef2894622d69eb73b/LICENSE) is Apache-2.0. The five accepted source license families permit commercial use, subject to their terms. The [dataset card](https://huggingface.co/datasets/sumpterc/go-fix-sft) leaves each source under its own license. These counts describe the revised pilot only.

| Repository license | Examples | Conditions to review when distributing covered material |
| --- | ---: | --- |
| [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | 3,382 | License copy, change notices, attribution and applicable NOTICE material |
| [MIT](https://opensource.org/license/mit) | 2,537 | Copyright and permission notices |
| [BSD-3-Clause](https://opensource.org/license/bsd-3-clause) | 43 | Copyright, terms, disclaimer and non-endorsement |
| [ISC](https://opensource.org/license/isc) | 33 | Copyright and permission notices |
| [BSD-2-Clause](https://opensource.org/license/bsd-2-clause) | 5 | Copyright, terms and disclaimer |

### Why this selection differs from the initial pilot

The initial repository labels missed individual files carrying LGPL and MPL terms. Those licenses can permit commercial use, but they fall outside this pilot's five-license policy. We retained 5,347 original gaps and replaced 653 from the previously screened pool, preserving the gap categories and repository cap. Each rejected row has a single first reason. Conservative exclusions may reject acceptable material.

| First reason | Rows replaced |
| --- | ---: |
| Upstream API SPDX result did not confirm the label | 220 |
| Possible external or generated material | 194 |
| License text outside the accepted normalized variants | 190 |
| Secondary terms in the license or NOTICE | 37 |
| Source text indicating possible additional terms | 8 |
| File and repository license families differed | 4 |

[The screen](../../scripts/license_screen.py) checks each repository and commit against the pinned metadata, checks the actual license and notice bytes, and compares normalized license terms with a small set of accepted fingerprints. It also examines the entire fixed source file, including text outside the prompt, for conflicting SPDX tags, license references and other warning signs. The build retained 1,214 license files and 85 NOTICE records. The upstream dataset README hash in [sources.json](../../manifests/sources.json) reflects its actual pinned bytes because its bundled checksum list had a stale README entry.

**Limits.** No commercial-use ban was identified in the accepted license families or by these checks. The screen cannot certify title, detect every nested license, identify every copied snippet, or establish whether future weights or generated code contain protected expression. It uses the legal files supplied by the dataset producer. It does not independently crawl every upstream repository tree. The output is evidence for review, not a legal clearance of a future model.

Before a commercial release, review the retained evidence and any file-specific exceptions, preserve notices and change information for covered material, and test the trained model for substantial verbatim reproduction. Inspect both the model distribution and how completions will be used. Include the Qwen license with redistributed covered weights and document the changes. Seek qualified review for unresolved rights or release obligations.

### Original pilot reproduction and holdouts

[The ordered manifest](../../manifests/pilot-6000.tsv) is the selection authority. Each record contains a source pair ID, a zero-based Unicode code point offset and length in `output_content`, a category, and SHA-256 digests of the final prompt and completion. It contains no Go fragments. Rebuild by joining on the pair ID in the pinned train Parquet file. Do not train on the whole upstream split. It includes repositories reserved for OpenInline evaluation.

The [holdout index](../../manifests/holdouts.tsv) protects 695 lowercase repository names across the historical editor, general Go, body-development and VS Code panels. It also protects the 512 editor validation and 512 editor test prompts, their source files and their upstream near-clone clusters. Names and cluster IDs are hashed as UTF-8 strings. File and prompt hashes cover the corresponding UTF-8 text. These are checks against known overlap. They cannot rule out unrecognized forks, semantic duplication or base-model pretraining exposure.

The initial pool was screened for overlapping and repeated identifier-normalized functions and a maximum sequence length of 2,048 tokens. The selection contains 2,000 block gaps and 1,000 each of whole lines, indented lines, partial lines and identifier fragments. The public scripts reproduce this frozen selection from upstream, independent of the earlier experiment workspace. They do not mine new gaps.

### Prompt and token contract

The renderer follows [OpenInline's responsive Qwen prompt](https://github.com/OpenInline/OpenInline/blob/fd02070c2eb146a0a7c4d23885564447aa356dea/src/fim.ts) without cross-file context. It windows the source in UTF-16 code units, moves blank-line indentation into the answer and handles short and empty suffixes. Every prepared prompt and completion was compared against the extension's JavaScript implementation.

Use the [pinned base tokenizer](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b). The FIM markers are already in the prompt. Tokenize prompt and completion separately without automatic special tokens. Preserve whitespace, mask the prompt from the loss and append exactly one EOS (151643) to the target. EOS is counted in the summary and omitted from the JSON strings.

The checked pilot has 5,731,799 prompt tokens and 91,301 target tokens including EOS. The longest combined example has 1,981 tokens. The completion limit is 128 tokens before EOS. The [checksums](../../manifests/checksums.sha256) pin the inputs and generated files. Changing an example, renderer or tokenizer requires a new review and new checksums.
