# OpenInline training

Train and evaluate experimental fill-in-the-middle (FIM) adapters for [OpenInline](https://github.com/OpenInline/OpenInline). The model sees text on both sides of an editor cursor and predicts the missing insertion. The same training code supports the 1.5B and 7B **Base** editions of Qwen2.5-Coder.

[Go](docs/models/go/v0.3.0.md) · [Markdown](docs/models/markdown/v0.2.0.md) · [Java](docs/research/java/completion-boundaries.md) · [Plan training time and memory](docs/getting-started/hardware.md) · [Browse the experiment registry](docs/research/experiments.md)

| Recipe | Train | Validation | Evaluation |
|---|---:|---:|---|
| [Go G08](docs/models/go/v0.3.0.md) | 20,000 | 512 | Same G07 data and order, with both editor panels reused for development |
| [Go G07](docs/models/go/v0.2.0.md) | 20,000 | 512 | 534 natural edits for selection and 1,536 for confirmation |
| [Go G06](configs/go-20k.toml) | 20,000 | 453 | 257 development gaps and 582 final gaps from separate repositories |
| [Markdown](configs/markdown-10k.toml) | 10,200 | 450 | Developer documentation, notes and reports, including paired prompts |
| [Markdown R4-public](docs/training/recipes/markdown-r4.md) | 8,232 per arm | 1,248 | 1,080 selection prompts across 60 briefs for Paired and ten |

**[Go FIM v0.3.0](docs/models/go/v0.3.0.md)** uses G08 step 320 at both sizes. On 1,536 natural validation edits, exact matches rose from 574 to 617 at 1.5B and from 710 to 732 at 7B with separate adapters on MLX 8-bit bases. Prefer 8-bit when memory permits. Both 7B 4-bit builds trailed v0.2.0 on the [smaller mixed panel](docs/models/go/v0.3.0.md#format-comparison). Review conditions and identifiers carefully.

**[Markdown FIM v0.2.0](docs/models/markdown/v0.2.0.md)** uses R8. Choose 7B B104 for general drafting or 1.5B T78 for a smaller download. On 192 unresolved fields the 7B adapter on MLX 8-bit reduced unsupported offers from 187 to 54 against R5. It also filled fewer formatting gaps exactly. Review insertions before accepting them.

**[Java FIM v0.1.0](docs/research/java/completion-boundaries.md)** uses J4-B at [1.5B step 160](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Java-FIM-LoRA/tree/v0.1.0) and [7B step 320](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Java-FIM-LoRA/tree/v0.1.0). Both recovered more source insertions and reduced parse errors on historical comparisons. Both also missed some facts the base model could use. Review comparisons and null checks before accepting them.

**Research findings.** [Markdown R6–R8](docs/research/markdown/practice-and-rehearsal.md) compares teacher selection, lookup practice and rehearsal. [Go G08](docs/research/go/adapter-architecture.md) tests how adapter placement, rank and distillation affect completions. These studies use development panels. The model links above point to published versions.

**[Corpus v2](docs/datasets/corpus-v2.md)** contains 321,112 natural training insertions across seven languages and 31,948 optional tasks. Selected Go, Java and Markdown mixtures have completed training. The inventory lists the remaining experiments and separates the local collection from the public recipes above.

## Published training data

[Markdown Practice](https://huggingface.co/datasets/OpenInline/Markdown-Practice/tree/849b9c6a11ad66fa0118664ff63d9aac7551fe97) adds 22,504 fictional training requests. [Reconstruct both R8 schedules](docs/models/markdown/v0.2.0.md#rebuild-the-training-inputs) using its manifests, Markdown Decisions and OpenInline FIM.

[OpenInline FIM on Hugging Face](https://huggingface.co/datasets/OpenInline/OpenInline-FIM) provides 287,211 training examples across seven languages. The default configuration includes 283,282. [Download, verify and prepare a Rust experiment](docs/datasets/openinline-fim.md). This is a filtered selection from Corpus v2. G07 and G08 combine the Go shard with selected G06 examples. The original G06 and 10,200-row Markdown recipes use separate sources.

[Markdown Decisions on Hugging Face](https://huggingface.co/datasets/OpenInline/Markdown-Decisions) supplies 3,456 fictional examples and a separate development panel. [Rebuild R4-public Paired and ten](docs/training/recipes/markdown-r4.md) with natural writing from OpenInline FIM. Each study has 8,232 training examples. The public recipes use replacements for material excluded from the release.

## Quick start

Use Python 3.12 and Make. Run commands from the repository root. Data preparation needs the tokenizer and public sources. Full base weights and PyTorch are optional until training.

```sh
git clone https://github.com/OpenInline/training.git
cd training
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
```

For the historical Go G06 recipe, download the pinned public data and validation files with the Hugging Face CLI, then build and independently verify the selected rows. If you previously prepared G04, rerun `make prepare-go` to replace the old files under `go-20k/`. Set `OPENINLINE_DATA` to a separate directory first if you want to keep both versions.

```sh
make download-data download-validation
make prepare-go
make verify-go
```

For the 10,200-row Markdown recipe, the downloader obtains the tokenizer with the Hugging Face CLI and checksum-pinned sources from the Go module proxy and GitHub.

```sh
make download-markdown
make prepare-markdown
make verify-markdown
```

Use `OPENINLINE_DATA` to put the cache and generated datasets on another volume. Keep its value consistent across commands. Downloads reuse valid files. Preparation and verification run offline. The manifests contain identifiers, offsets, generation parameters and checksums. Datasets, checkpoints, generated completions and model weights stay local.

Run `make test-docs` to check local Markdown links, headings and table widths offline using only Python.

## Next steps

- [Training guide](docs/training/README.md) covers existing model directories, preflight, explicit training and PEFT verification.
- [The matched Markdown guide](docs/training/custom-datasets.md#keep-optimizer-groups-fixed) explains how to keep batch order fixed when comparing two local datasets.
- [Benchmarks](docs/evaluation/benchmarks.md) covers prompt validation, serial replay, scoring and human review.
- [Instrumented inference](docs/evaluation/instrumented-inference.md) records first-token probabilities and replays editor decisions locally.
- [Dataset provenance](docs/datasets/provenance.md) describes source selection, license screening and holdouts.
- [Rebuild Markdown v0.2.0 inputs](docs/models/markdown/v0.2.0.md#rebuild-the-training-inputs) covers the two stages, intentional revisits and selected checkpoints.
- [Go v0.3.0 data and settings](docs/models/go/v0.3.0.md#training-data-and-settings) explains the shared G07 data and wider adapter.
- [Reproduce Go v0.2.0](docs/training/recipes/go-g07.md) covers the G07 mixture, optimizer schedule and released checkpoints.
- [Original 6,000-example Go pilot](docs/archive/go-pilot.md) retains the smaller workflow and `make pilot`.

The [MIT license](LICENSE) applies to repository software. The Go, Java and Markdown models on Hugging Face use Apache 2.0 for OpenInline contributions. Third-party sources retain their own terms.
