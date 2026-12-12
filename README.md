# OpenInline training

Train and evaluate experimental fill-in-the-middle (FIM) adapters for [OpenInline](https://github.com/OpenInline/OpenInline). The model sees text on both sides of an editor cursor and predicts the missing insertion. The same training code supports the 1.5B and 7B **Base** editions of Qwen2.5-Coder.

| Recipe | Train | Validation | Evaluation |
|---|---:|---:|---|
| [Go](configs/go-20k.toml) | 20,000 | 453 | 257 development gaps and 582 final gaps from separate repositories |
| [Markdown](configs/markdown-10k.toml) | 10,200 | 450 | Developer documentation, notes and reports, including paired prompts |

On the final Go split, 1.5B improved from 221 to 276 exact matches out of 582. On 120 Markdown editor cases, 7B improved from 61 to 72 exact matches. A longer-context test erased the Markdown advantage on a separate diagnostic. See [results and limitations](docs/results.md) before drawing conclusions about interactive use.

## Quick start

Use Python 3.12 and Make. Run commands from the repository root. Data preparation needs the tokenizer and public sources. Full base weights and PyTorch are optional until training.

```sh
git clone https://github.com/OpenInline/training.git
cd training
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
```

For Go, download the pinned public data and validation files with the Hugging Face CLI, then build and independently verify the selected rows.

```sh
make download-data download-validation
make prepare-go
make verify-go
```

For Markdown, the downloader obtains the tokenizer with the Hugging Face CLI and checksum-pinned sources from the Go module proxy and GitHub.

```sh
make download-markdown
make prepare-markdown
make verify-markdown
```

Use `OPENINLINE_DATA` to put the cache and generated datasets on another volume. Keep its value consistent across commands. Downloads reuse valid files. Preparation and verification run offline. The manifests contain identifiers, offsets, generation parameters and checksums. Datasets, checkpoints, generated completions and model weights stay local.

## Next steps

- [Training guide](TRAINING.md) covers existing model directories, preflight, explicit training and PEFT verification.
- [Benchmarks](benchmarks/README.md) covers prompt validation, serial replay, scoring and human review.
- [Dataset provenance](DATASETS.md) describes source selection, license screening and holdouts.
- [Original 6,000-example Go pilot](docs/pilot.md) retains the smaller workflow and `make pilot`.

The [MIT license](LICENSE) applies to repository software. Downloaded inputs retain their own terms. The repository does not distribute trained adapters or grant rights to third-party source material.
