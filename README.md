# OpenInline training

Train and evaluate experimental fill-in-the-middle (FIM) adapters for [OpenInline](https://github.com/OpenInline/OpenInline). The model sees text on both sides of an editor cursor and predicts the missing insertion. The same training code supports the 1.5B and 7B **Base** editions of Qwen2.5-Coder.

[Choose a Go checkpoint](docs/go-deployment.md) · [Plan training time and memory](docs/hardware.md) · [Browse the experiment registry](docs/research/experiments.md)

| Recipe | Train | Validation | Evaluation |
|---|---:|---:|---|
| [Go](configs/go-20k.toml) | 20,000 | 453 | 257 development gaps and 582 final gaps from separate repositories |
| [Markdown](configs/markdown-10k.toml) | 10,200 | 450 | Developer documentation, notes and reports, including paired prompts |
| [Markdown R4-public](docs/r4-public.md) | 8,232 per arm | 1,248 | 1,080 selection prompts across 60 briefs for Paired and ten |

**[Go FIM 1.5B v0.1.0](docs/go-1.5b.md)** uses the G06 training selection in this repository. The adapter improved exact matches from 221 to 280 on the 582-gap regression suite and from 100 to 118 on 200 additional gaps. [Download the adapter or fused checkpoints on Hugging Face](https://huggingface.co/collections/OpenInline/openinline-go-fim-15b-6b1d998a0118c08cae07283f).

**[Go FIM 7B v0.1.0-rc1](docs/go-7b.md)** uses the same G06 selection. The adapter improved exact matches from 303 to 345 on the regression suite and from 115 to 130 on the additional sample. [Browse the 7B collection](https://huggingface.co/collections/OpenInline/openinline-go-fim-7b-6b1dde33d5c4f52b0228a924).

**Markdown FIM v0.1.0-rc1** supports optional drafting in English documentation, notes and reports. Choose [1.5B](docs/markdown-1.5b.md) for a smaller download or [7B](docs/markdown-7b.md) for stronger writing. On [108 fresh prompts](docs/markdown-1.5b.md#fresh-writing-comparison), an AI reviewer rated 52 suggestions from the 1.5B adapter and 69 from 7B useful as written. Check facts carefully. Both models often guess when evidence is missing or contradictory.

**[Markdown research](docs/research/r4/README.md)** compares five recipes at two initializations. Moving 216 stops from intact text to unresolved facts improved complete triples but cost 31 supported suggestions out of 480 at both starts. We retained R4 Paired step 78 for factual comparisons and MD9 for retrieval. The [early benchmarks](docs/results.md) and later research use different data.

**[Corpus v2](docs/research/corpus-v2.md)** contains 321,112 natural training insertions across seven languages and 31,948 optional tasks. Only selected Markdown mixtures have completed training. The inventory lists the remaining experiments and separates the local collection from the public recipes above.

## Published training data

[OpenInline FIM on Hugging Face](https://huggingface.co/datasets/OpenInline/OpenInline-FIM) provides 287,211 training examples across seven languages. The default configuration includes 283,282. [Download, verify and prepare a Rust experiment](docs/openinline-fim.md). This is a filtered selection from Corpus v2. The Go and 10,200-row Markdown recipes use separate sources.

[Markdown Decisions on Hugging Face](https://huggingface.co/datasets/OpenInline/Markdown-Decisions) supplies 3,456 fictional examples and a separate development panel. [Rebuild R4-public Paired and ten](docs/r4-public.md) with natural writing from OpenInline FIM. Each study has 8,232 training examples. The public recipes use replacements for material excluded from the release.

## Quick start

Use Python 3.12 and Make. Run commands from the repository root. Data preparation needs the tokenizer and public sources. Full base weights and PyTorch are optional until training.

```sh
git clone https://github.com/OpenInline/training.git
cd training
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
```

For Go, download the pinned public data and validation files with the Hugging Face CLI, then build and independently verify the selected rows. If you previously prepared G04, rerun `make prepare-go` to replace the old files under `go-20k/`. Set `OPENINLINE_DATA` to a separate directory first if you want to keep both versions.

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

- [Training guide](TRAINING.md) covers existing model directories, preflight, explicit training and PEFT verification.
- [The matched Markdown guide](docs/markdown-methods.md#keep-optimizer-groups-fixed) explains how to keep batch order fixed when comparing two local datasets.
- [Benchmarks](benchmarks/README.md) covers prompt validation, serial replay, scoring and human review.
- [Instrumented inference](docs/inference.md) records first-token probabilities and replays editor decisions locally.
- [Dataset provenance](DATASETS.md) describes source selection, license screening and holdouts.
- [Reproduce Go v0.2.0](docs/go-g07.md) covers the G07 mixture, optimizer schedule and released checkpoints.
- [Original 6,000-example Go pilot](docs/pilot.md) retains the smaller workflow and `make pilot`.

The [MIT license](LICENSE) applies to repository software. The Go and Markdown models on Hugging Face use Apache 2.0 for OpenInline contributions. Third-party sources retain their own terms.
