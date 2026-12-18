# Go pilot source review

[Original pilot](go-pilot.md) · [Current provenance guide](../datasets/provenance.md#go-g09)

The pilot contains 6,000 gaps from 5,393 Go Fix source pairs in 1,214 repositories. No repository contributes more than ten gaps. The only training source is the fixed Go code in the [pinned Go Fix SFT revision](https://huggingface.co/datasets/sumpterc/go-fix-sft/tree/2437eac046ed6318d9b42d332b54ca516bdb5959). The input code, instruction fields, chat templates, earlier model outputs, CodeSearchNet, Exercism and benchmark answers are excluded.

## What the original pilot checks establish

The [1.5B Base license](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/blob/df3ce67c0e24480f20468b6ef2894622d69eb73b/LICENSE) is Apache-2.0. The five accepted source license families permit commercial use, subject to their terms. The [dataset card](https://huggingface.co/datasets/sumpterc/go-fix-sft) leaves each source under its own license. These counts describe the revised pilot only.

| Repository license | Examples | Conditions to review when distributing covered material |
| --- | ---: | --- |
| [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | 3,382 | License copy, change notices, attribution and applicable NOTICE material |
| [MIT](https://opensource.org/license/mit) | 2,537 | Copyright and permission notices |
| [BSD-3-Clause](https://opensource.org/license/bsd-3-clause) | 43 | Copyright, terms, disclaimer and non-endorsement |
| [ISC](https://opensource.org/license/isc) | 33 | Copyright and permission notices |
| [BSD-2-Clause](https://opensource.org/license/bsd-2-clause) | 5 | Copyright, terms and disclaimer |

## Why this selection differs from the initial pilot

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

## Original pilot reproduction and holdouts

[The ordered manifest](../../manifests/pilot-6000.tsv) is the selection authority. Each record contains a source pair ID, a zero-based Unicode code point offset and length in `output_content`, a category, and SHA-256 digests of the final prompt and completion. It contains no Go fragments. Rebuild by joining on the pair ID in the pinned train Parquet file. Do not train on the whole upstream split. It includes repositories reserved for OpenInline evaluation.

The [holdout index](../../manifests/holdouts.tsv) protects 695 lowercase repository names across the historical editor, general Go, body-development and VS Code panels. It also protects the 512 editor validation and 512 editor test prompts, their source files and their upstream near-clone clusters. Names and cluster IDs are hashed as UTF-8 strings. File and prompt hashes cover the corresponding UTF-8 text. These are checks against known overlap. They cannot rule out unrecognized forks, semantic duplication or base-model pretraining exposure.

The initial pool was screened for overlapping and repeated identifier-normalized functions and a maximum sequence length of 2,048 tokens. The selection contains 2,000 block gaps and 1,000 each of whole lines, indented lines, partial lines and identifier fragments. The public scripts reproduce this frozen selection from upstream, independent of the earlier experiment workspace. They do not mine new gaps.

## Prompt and token contract

The renderer follows [OpenInline's responsive Qwen prompt](https://github.com/OpenInline/OpenInline/blob/fd02070c2eb146a0a7c4d23885564447aa356dea/src/fim.ts) without cross-file context. It windows the source in UTF-16 code units, moves blank-line indentation into the answer and handles short and empty suffixes. Every prepared prompt and completion was compared against the extension's JavaScript implementation.

Use the [pinned base tokenizer](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b). The FIM markers are already in the prompt. Tokenize prompt and completion separately without automatic special tokens. Preserve whitespace, mask the prompt from the loss and append exactly one EOS (151643) to the target. EOS is counted in the summary and omitted from the JSON strings.

The checked pilot has 5,731,799 prompt tokens and 91,301 target tokens including EOS. The longest combined example has 1,981 tokens. The completion limit is 128 tokens before EOS. The [checksums](../../manifests/checksums.sha256) pin the inputs and generated files. Changing an example, renderer or tokenizer requires a new review and new checksums.

---

[Documentation](../README.md) · [Archive](README.md)
