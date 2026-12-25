# Install the tools

Use Python 3.12, Git and Make. Examples use a POSIX shell. Run commands from the repository root and keep the same shell for examples that set variables.

```sh
git clone https://github.com/OpenInline/training.git &&
cd training &&
make test-offline PYTHON=python3.12 &&
python3.12 -m venv .venv &&
.venv/bin/python -m pip install -r requirements.txt &&
make test
```

For the [synthetic token pool](../datasets/token-pool.md), you can stop after `make test-offline`. It uses the Python standard library, including SQLite. The optional PyTorch packing test skips here.

The remaining commands install the Hugging Face CLI, tokenizer and data tools and run the preparation tests. Tests requiring training dependencies can skip at this stage. Preparation does not need a GPU or base weights. If a guide uses the bare `hf` command, activate the environment first or use `.venv/bin/hf` from the repository root.

```sh
. .venv/bin/activate
hf --version
```

## Choose where files go

| Location | Default | Override |
|---|---|---|
| Downloaded sources and prepared datasets | `data/` | Set `OPENINLINE_DATA` before running the Make targets. Keep it set for verification and training. |
| Managed BF16 checkpoints | `models/` | Set [OPENINLINE_MODEL](../training/README.md#2-select-one-base) to one existing snapshot of the appropriate size. |
| Fits and replay captures | Choose an unused path under `outputs/` | Pass the specific path required by the command. |

To use a separate data volume, set `OPENINLINE_DATA` to a nonempty path before downloading or preparing files. Run `unset OPENINLINE_DATA` to restore the default. An empty value is an error. Custom directories inside the checkout may fall outside the repository's Git ignore rules. Check `git status --short` before staging changes.

The manual R4 and R8 guides set working directories explicitly. Keep source trees and generated files separate. When testing a different recipe, use a fresh directory to protect previous builds.

## Install only what you need

- **Prepare data** with the environment above. [Choose a first recipe](first-training-run.md).
- **Preflight or fit** with [the training dependencies](../training/README.md#1-install-and-check-the-trainer) and a verified BF16 base. See [hardware measurements](hardware.md) before downloading weights.
- **Replay through the editor** with Node.js 22, npm and the specific extension revision in the [evaluation guide](../evaluation/README.md). The HTTP Go suite also needs Go and `gofmt`.

## Troubleshoot a first checkout

| Symptom | What to check |
|---|---|
| Make cannot find `.venv/bin/python` | Use `make test-offline PYTHON=python3.12` for the standard-library checks. For other commands, create the environment in the repository root or pass `PYTHON` with its interpreter path. |
| Some tests skip | The offline suite disables installed packages. The preparation environment also skips trainer tests. [Install the trainer](../training/README.md#1-install-and-check-the-trainer) and run `make test` to include them. |
| `hf` is missing | Run `.venv/bin/hf --version`. If that works, activate the environment before using bare `hf`. |
| A file fails verification | Check the recipe, model size and directory overrides first. Keep the existing files for inspection. Compare the expected revision and download to a fresh location if needed. Preserve the published checksum. |
| A command refuses an existing output | Choose a new path. For a supported resume, follow the [Go G07](../training/recipes/go-g07.md#explicit-training-and-midpoint-review) or [Markdown](../training/objectives.md#pause-inspect-and-resume) checkpoint instructions. |

---

[Documentation](../README.md) · [Command reference](../reference/commands.md)
