# Source selection and provenance

[Published datasets](README.md) · [Source terms and notices](licensing.md) · [Research inventory](corpus-v2.md)

For the original Go and Markdown recipes, [manifest pins](../../manifests) identify inputs and [expected digests](../../manifests/expected.json) cover ordered UTF-8 JSONL, including whitespace. The verification commands reconstruct files offline. Set `OPENINLINE_DATA` before using Make to move generated data outside the default `data/` tree. The manual R4 and R8 walkthroughs choose their own working directories.

## Go G09

[Go 1.5B v0.4.0](../models/go/v0.4.0.md) adds 2,500 previously unused OpenInline FIM training gaps before the [G08 main stage](#go-g08). The additional rows include 1,472 MIT, 1,009 Apache-2.0, 15 BSD-3-Clause and four BSD-2-Clause records. Across both stages, 20,563 OpenInline FIM gaps and 1,937 Go Fix SFT gaps span 3,784 projects. The additional rows introduce 110 projects. The same public datasets suffice.

The [ordered IDs](../../manifests/go-g09-warm.tsv) identify the first stage without copying training text. The [verification recipe](../training/recipes/go-g09.md) checks the input hashes, split, order and normalized prompt separation. Keep the source credits for both stages. Each 1.5B package contains the updated notices.

## Go G08

[Go FIM v0.3.0](../models/go/v0.3.0.md) reuses the [G07 mixture](#go-g07) and optimizer groups. Both selected checkpoints consumed all 20,000 rows through update 320. The 7B package therefore covers 4,984 more training examples than its predecessor. Use the [existing preparation and verification commands](../training/recipes/go-g07.md#build-the-mixed-study). No additional dataset is required.

## Go G07

[Go FIM v0.2.0](../models/go/v0.2.0.md) combines 18,063 training gaps from the direct Go shard of [OpenInline-FIM](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/tree/86f00b1089089f98441ad9105dd3a1475f1926dc) with 1,937 from G06. The selection spans 3,674 projects. The direct shard starts at four answer tokens. Retaining 800 two-token and 1,050 three-token gaps plus 87 longer examples filled the deficits in the G06 length distribution. Lengths exclude EOS.

The 1.5B checkpoint used all 20,000 gaps. The 7B checkpoint used 13,533 OpenInline-FIM and 1,483 G06 gaps through update 240. Preserve the source credit IDs and the Go Fix SFT pair IDs. Each package includes training credits for the rows consumed by its selected checkpoint. The 512 loss-validation rows use different owners from both training sources. The separate editor panels remain local.

## Markdown R8

[Markdown Practice](https://huggingface.co/datasets/OpenInline/Markdown-Practice/tree/849b9c6a11ad66fa0118664ff63d9aac7551fe97) provides 18,432 practice requests, 3,240 regular structured examples and 832 additional rehearsal examples under MIT. The 22,504 unique examples include 5,868 immediate stops. A second 832 rehearsal slots in the full schedule revisit earlier practice rows. Neither the natural text nor the tokenizer is bundled.

[Rebuild the R8 inputs](../training/recipes/markdown-r8.md) using pinned versions of all three datasets. Keep the [upstream attribution requirements](https://huggingface.co/datasets/OpenInline/Markdown-Practice/blob/849b9c6a11ad66fa0118664ff63d9aac7551fe97/ATTRIBUTION.md) with the resulting natural data. Both models use the same practice order. Their regular stages have different amounts of rehearsal and different selected endpoints.

## Markdown Decisions and R4-public

[Markdown Decisions](https://huggingface.co/datasets/OpenInline/Markdown-Decisions) contains original training scenarios, ordered study manifests and 1,080 development prompts. The [R4-public guide](../training/recipes/markdown-r4.md) combines those scenarios with five Markdown shards from OpenInline FIM. Keep the FIM attributions with the reconstructed studies. The separate 10,200-row recipe below uses different sources.

## How the study mixtures differ

The [dataset design notes](../research/markdown/dataset-design.md) explain the separate natural writing, factual completion and stop examples used after the early 10,200-row recipe. They cover source families, paired variants, contamination checks and the [R4 results](../research/markdown/r4/README.md). Keep archived manifests intact when experimenting. New source material needs its own provenance and redistribution review.

The [R6–R8 studies](../research/markdown/practice-and-rehearsal.md#reconstructing-the-data) use a different training schedule. The later practice and rehearsal stages revisit some examples deliberately. The [R8 recipe](../training/recipes/markdown-r8.md) recovers the two-stage inputs.

The earlier v0.1.0-rc1 [1.5B](../models/markdown/v0.1.0-rc1-1.5b.md#training-and-reproducibility) and [7B](../models/markdown/v0.1.0-rc1-7b.md#training-and-reproducibility) releases used R5, a revision of R4-public Paired. Of the same 8,232 scheduled examples, the released checkpoints saw 4,120 and 6,174 respectively. The [1.5B credits](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Markdown-FIM-LoRA/blob/v0.1.0-rc1/TRAINING-CREDITS.txt) cover sources through step 52 and the [7B credits](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Markdown-FIM-LoRA/blob/v0.1.0-rc1/TRAINING-CREDITS.txt) through step 78.

## Java J5

The [J4-B selection](../research/java/completion-boundaries.md#how-the-training-set-changed) used Java gaps from [OpenInline FIM](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/tree/86f00b1089089f98441ad9105dd3a1475f1926dc) and edits derived from the same source text. For [J5](../research/java/evidence-practice.md#what-did-the-practice-add) we kept the specialist examples and replaced 2,100 ordinary examples with original exercises. The source-derived targets came from the files. The additional exercises came from independently written generators.

| Training scope | Source-derived | Original exercises | Total |
|---|---:|---:|---:|
| Full schedule, 320 updates | 17,900 | 2,100 | 20,000 |
| Both released checkpoints, 240 updates each | 13,425 | 1,575 | 15,000 |

Each released adapter saw the same 207,090 supervised positions, including end tokens. The 1,575 exercises included 1,350 answers and 225 immediate stops for missing or contradictory information. We verified the input tokens, supervision positions and labels against both runs.

The [training credits](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Java-FIM-LoRA/blob/v0.2.0/TRAINING-CREDITS.txt) cover 12,328 distinct source credits from 1,571 projects. Multiple edits can share a credit. Source works retain their original terms. The exercise set, selected edits and exact order remain private. Importing the Java shard alone produces a different training set.

## Rust RS2-B

[Both Rust releases](../models/rust/v0.1.0.md) start with 1,500 public gaps and 1,000 original exercises. The main schedule mixes 17,900 public gaps and 2,100 exercises. Each row below includes warm-up and only the main updates through the selected checkpoint.

| Size and credits | Main step | Crate gaps | GitHub gaps | Exercises | Total | Source projects |
|---|---:|---:|---:|---:|---:|---:|
| [1.5B](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Rust-FIM-LoRA/blob/v0.1.0/TRAINING-CREDITS.txt) | 320 | 15,352 | 4,048 | 3,100 | 22,500 | 3,171 |
| [7B](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Rust-FIM-LoRA/blob/v0.1.0/TRAINING-CREDITS.txt) | 160 | 8,234 | 2,230 | 2,050 | 12,514 | 2,854 |

The two sizes share examples. A single credited source can supply multiple gaps. The [public Rust shard](openinline-fim.md#prepare-a-rust-experiment) excludes the original exercises and the training order.

## TypeScript TS2

Both [TypeScript releases](../models/typescript/v0.1.0.md) used the same 7,480 presentations and 110,959 supervised positions including EOS. The [public snapshot](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/tree/86f00b1089089f98441ad9105dd3a1475f1926dc) supplies 7,000 gaps from 1,843 projects. The remaining 480 original exercises and the exact ordering are private. JavaScript and JSX were evaluated separately for transfer.

The 6,803 credits include sources under MIT, Apache 2.0, BSD and ISC terms. Review the [1.5B credits](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-TypeScript-FIM-LoRA/blob/v0.1.0/TRAINING-CREDITS.txt) or [7B credits](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-TypeScript-FIM-LoRA/blob/v0.1.0/TRAINING-CREDITS.txt) for source attribution and file notices.

## Historical Go G06

The [Go 1.5B v0.1.0 release](../models/go/v0.1.0-1.5b.md) uses G06. Review of the [earlier G04 selection](https://github.com/OpenInline/training/blob/3669bb2fb2bde3f649c61d3a9c322238a3e95353/manifests/go-train.tsv) identified 73 files across 53 projects with provenance, generated-code or license signals. We removed all 100 affected gaps and excluded their near-duplicate clusters. The replacements use different functions on 100 retained files across 91 projects outside those 53. Each preserves the original gap kind and repository license label.

The [exclusion manifest](../../manifests/go-exclusions.tsv) records one set of fingerprints per retired gap. Both preparation and offline verification reject matches on any source pair ID, file digest, hashed near-cluster ID, normalized function hash or rendered prompt hash in this list. The historical 6,000-example pilot is unchanged and predates that review.

The [selection](../../manifests/go-train.tsv) uses the same pinned Go Fix SFT revision and [file and repository checks](../archive/pilot-provenance.md). Each row names a source pair, Unicode offset and length, gap kind and a precomputed normalized function hash. The function hashes record the original duplicate screen. Reconstruction checks separation of these stored hashes, upstream near-clone clusters, repositories, files and rendered prompts. The scripts reconstruct selected gaps and do not rerun the earlier function mining process.

Training covers 16,024 files from 1,213 repositories with a cap of 40 rows per repository. There are 6,668 blocks and 3,333 of each other kind. Of the selected rows, 5,876 also appeared in the earlier 6,000-example pilot. Recorded licenses cover 11,541 Apache-2.0, 8,186 MIT, 133 BSD-3-Clause, 116 ISC and 24 BSD-2-Clause rows.

Use [validation](../../manifests/validation.tsv) for checkpoint choice. It has 453 rows, including some from the upstream train split that are on the protected list. The [development](../../manifests/go-dev.tsv) and [final](../../manifests/go-final.tsv) panels contain 257 and 582 further examples. They are disjoint from each other and the 20,000 training rows. Do not concatenate upstream splits. Generated indices under `go-20k/` join each row to its file, commit, license and digests. The generated notice bundle covers the selected training and evaluation sources.

## Early Markdown, 10,200 examples

Each of developer documentation, notes and reports contributes 3,400 examples. Within each domain, 70% of gaps have a suffix and 30% are at the end of the document. An independent validation set has 150 rows per domain. Training contains 1,040 examples from Go module documentation, 288 new public prose excerpts and 8,872 authored examples. The mix is mostly synthetic. It should not be treated as representative of natural writing.

- [Go modules](../../manifests/modules.json) are fetched from the public Go proxy by version. The pipeline checks archive SHA-256, Go h1, document and legal-file digests, and normalized license text. It reads the archives without executing code. Module organizations used for validation are excluded from the training module set.
- [Additional articles](../../manifests/articles.json) include Go proposals, Rust compiler team notes and Kubernetes community records. The downloader retrieves only the selected sources and licenses at their recorded Git revisions. SHA-256 covers the original bytes. Offsets refer to text after CRLF conversion. Source records use BSD-3-Clause, MIT and Apache-2.0 respectively.
- [Recipe indices](../../manifests/markdown-train.tsv) map each generated row to the corresponding source. The final field holds JSON arguments. Module rows specify repository, path, line and span choice. Article rows specify blob ID, offset and three span lengths. Other rows select a deterministic generator, scenario or paired variant in [scripts/md](../../scripts/md). Preserve row order because some seeds include the row number.
- Explicit earlier matches are limited to 279 selected training cases where retrieval can be useful. The build checks that count and rejects copying the last inline code span. A separate pair of diagnostic panels is kept out of training.

The generated `markdown-10k/licenses.txt` retains module and article notices. The output contains third-party text. Keep it outside the repository.

## Distribution review

These checks support provenance review. They cannot determine authorship of every passage, detect every nested license, or resolve rights in model outputs. Review source exceptions, notice obligations and substantial verbatim reproduction before distributing weights or generated data. The short-term repetition tests measure copying from the current input. They do not test whether an adapter recalls training passages. Retain source and base-model terms separately from the repository software license.

The [original pilot review](../archive/pilot-provenance.md) records the 6,000-row license screen, exclusions and token contract.

---

[Documentation](../README.md) · [Datasets](README.md)
