# OpenInline training

Reproduce the 6,000-example Go fill-in-the-middle pilot for [OpenInline](https://github.com/OpenInline/OpenInline). The intended base is [Qwen2.5-Coder-1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b). The experiment asks whether more correct suggestions can arrive within 250 ms.

This repository prepares and checks data only. No model weights are downloaded and no training runs.

## Quick start

Use Python 3.12 and Make. Allow about 1 GB of free space for source files, generated data and dependencies. The first download reads about 358 MB of public files from Hugging Face without a token.

```sh
git clone https://github.com/OpenInline/training.git
cd training
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
make test
make download
make prepare
make verify
```

Alternatively, run `make pilot` for the last three steps. Without Make, run each script in `scripts/` with the virtual environment's Python, starting with `download.py`, then `prepare.py` and `verify.py`. To use another volume, set `OPENINLINE_DATA` to the same absolute directory for all three steps.

- **Download** verifies each pinned artifact before installing it. Cached files with matching SHA-256 hashes need no network access.
- **Prepare** rebuilds the ordered gaps and checks licensing evidence, protected splits, Qwen tokenizer round trips and token limits. It verifies output hashes in a temporary directory before replacing local files.
- **Verify** checks the saved files, rebuilds the pilot offline and compares both copies with the committed hashes. It fails on missing or modified data. Run `make download` to repair a damaged input or `make prepare` to regenerate outputs.

## Local outputs

| File under `data/go-001/` | Contents |
| --- | --- |
| `train.jsonl` | 6,000 UTF-8 records with separate `prompt` and `completion` strings |
| `provenance.jsonl` | One record per training row, including repository, commit, path, license, source and gap hashes |
| `licenses.txt` | Exact-commit license and NOTICE records for the selected repositories |
| `summary.json` | Counts by gap type and license, token totals and maximum length |

Keep the entire data directory local. Read [dataset selection, commercial-use considerations and limits](DATASETS.md) before using the pilot. See the [OpenInline benchmarks](https://github.com/OpenInline/OpenInline/tree/main/benchmarks) for the evaluation harness.

The [MIT license](LICENSE) covers the repository software, including the prompt logic adapted from OpenInline. Downloaded artifacts and generated examples retain their upstream terms.
