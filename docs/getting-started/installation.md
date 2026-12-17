# Install the tools

Use Python 3.12, Git and Make. Examples use a POSIX shell. Run commands from the repository root and keep the same shell for examples that set variables.

```sh
git clone https://github.com/OpenInline/training.git &&
cd training &&
python3.12 -m venv .venv &&
.venv/bin/python -m pip install -r requirements.txt &&
make test
```

This installs the Hugging Face CLI, tokenizer and data tools. Tests requiring training dependencies can skip at this stage. Preparation does not need a GPU or base weights. If a guide uses the bare `hf` command, activate the environment first or use `.venv/bin/hf` from the repository root.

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

The manual R4 and R8 guides set working directories explicitly. Keep source trees and generated files separate. When testing a different recipe, use a fresh directory to protect previous builds.

## Install only what you need

- **Prepare data** with the environment above. [Choose a first recipe](first-training-run.md).
- **Preflight or fit** with [the training dependencies](../training/README.md#1-install-and-check-the-trainer) and a verified BF16 base. See [hardware measurements](hardware.md) before downloading weights.
- **Replay through the editor** with Node.js 22, npm and the specific extension revision in the [evaluation guide](../evaluation/README.md). The HTTP Go suite also needs Go and `gofmt`.

---

[Documentation](../README.md) · [Command reference](../reference/commands.md)
