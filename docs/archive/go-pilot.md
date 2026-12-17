# Original Go data pilot

Reproduce the 6,000-example Go fill-in-the-middle pilot for [OpenInline](https://github.com/OpenInline/OpenInline). The intended base is [Qwen2.5-Coder-1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b). The experiment asks whether more correct suggestions can arrive within 250 ms.

The data pilot runs without model weights. A separate command downloads or verifies the optional Base checkpoint. Only the explicit execution command at the end launches a fit.

## Quick start

Use Python 3.12 and Make. The requirements install the [Hugging Face CLI](https://huggingface.co/docs/huggingface_hub/guides/cli#hf-download) in the virtual environment. The public inputs need no token. Allow about 1 GB for the data pilot and another 3.1 GB for optional model files, plus temporary download space.

```sh
git clone https://github.com/OpenInline/training.git &&
cd training &&
python3.12 -m venv .venv &&
.venv/bin/python -m pip install -r requirements.txt &&
make test &&
make download-data &&
make prepare &&
make verify
```

Run `make pilot` for the last three steps. The old `make download` target remains an alias for `make download-data`. To keep the data on another volume, set `OPENINLINE_DATA` to the same absolute directory for all three steps.

- **Download** uses `hf download` with explicit filenames and commit revisions for Go Fix SFT and the Qwen tokenizer and license (about 358 MB total). It checks independent SHA-256 pins before installing files. Verified local files need no network access.
- **Prepare** rebuilds the ordered gaps and checks licensing evidence, protected splits, Qwen tokenizer round trips and token limits. It verifies output hashes in a temporary directory before replacing local files.
- **Verify** checks the saved files, rebuilds the pilot offline and compares both copies with the committed hashes. It fails on missing or modified data. Run `make download-data` to repair a damaged input or `make prepare` to regenerate outputs.

## Optional base model

For a managed copy in `models/Qwen2.5-Coder-1.5B/`, run these commands with `OPENINLINE_MODEL` unset. The first command fetches missing or damaged files and verifies the checkpoint. The second checks an existing copy offline.

```sh
make download-model &&
make verify-model
```

To reuse an existing model, point `OPENINLINE_MODEL` at the directory containing `model.safetensors`. A complete Hugging Face snapshot directory works.

```sh
export OPENINLINE_MODEL="/path/to/Qwen2.5-Coder-1.5B"
make verify-model
```

With this override, `make download-model` also performs verification only. A missing or mismatched file fails the command without changing the directory or downloading another copy. Run `unset OPENINLINE_MODEL` to return to the managed copy. Keep the model and data directories separate.

Both modes require the [pinned Base checkpoint](../../manifests/sources.json), including the weights, configuration, tokenizer files and license. Instruct and quantized conversions will fail the checks. The data and model steps can reuse matching local copies of the tokenizer and license in either order. Only `download-model` can fetch weights.

Without Make, use `.venv/bin/python scripts/download.py data`, `scripts/prepare.py` and `scripts/verify.py` with the same interpreter. For the checkpoint, use `.venv/bin/python scripts/download.py model` or `.venv/bin/python scripts/verify.py --model`.

## Local outputs

| File under `data/go-001/` | Contents |
| --- | --- |
| `train.jsonl` | 6,000 UTF-8 records with separate `prompt` and `completion` strings |
| `provenance.jsonl` | One record per training row, including repository, commit, path, license, source and gap hashes |
| `licenses.txt` | Exact-commit license and NOTICE records for the selected repositories |
| `summary.json` | Counts by gap type and license, token totals and maximum length |

Keep both the data and model directories local. Read [dataset selection, commercial-use considerations and limits](pilot-provenance.md) before using the pilot. See the [OpenInline benchmarks](https://github.com/OpenInline/OpenInline/tree/main/benchmarks) for the evaluation harness.

The [MIT license](../../LICENSE) covers the repository software, including the prompt logic adapted from OpenInline. Downloaded artifacts and generated examples retain their upstream terms.

## Training the original pilot

After data and model verification, install the [training dependencies](../../requirements-train.txt) and fetch the separate validation source. Use the read-only preflight first.

```sh
.venv/bin/python -m pip install -r requirements-train.txt &&
make download-validation &&
make preflight
```

The [original recipe](../../configs/go-001.toml) uses rank 8 and eight layers. To train it explicitly, use a new run directory.

```sh
.venv/bin/python scripts/train.py --execute --output outputs/go-001
```

---

[Documentation](../README.md) · [Archive](README.md)
