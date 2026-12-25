# Train and verify a single-stage adapter

This walkthrough fits a new LoRA adapter to a pretrained Qwen2.5-Coder Base checkpoint using **Go G06** or **early Markdown** at either size. Start with the [verified data](../getting-started/first-training-run.md). Check the [reproducibility matrix](../reference/reproducibility.md) first if your goal is a particular release.

| Other goals | Guide |
|---|---|
| Train a tiny Go decoder on CPU | [Pack ordinary and infill rows, run two updates and verify replay](go-scratch.md) |
| Build the Go release mixture | [G07 fit and resume](recipes/go-g07.md) · [G08 architecture and public limits](recipes/go-g08.md) · [G09-C warm-up order](recipes/go-g09.md) |
| Study evidence and abstention | [R4-public](recipes/markdown-r4.md) · [R8 ordered inputs](recipes/markdown-r8.md) |
| Use another language or new examples | [Rust from OpenInline FIM](../datasets/openinline-fim.md#prepare-a-rust-experiment) · [Custom Markdown](custom-datasets.md) |
| Plan an experiment | [Configuration](configuration.md) · [Time and memory](../getting-started/hardware.md) · [Objectives and resuming](objectives.md) |

## 1. Install and check the trainer

```sh
.venv/bin/python -m pip install -r requirements-train.txt &&
make test
```

The CPU unit tests cover masking, padding, update planning and a tiny randomly initialized model. They do not launch a full fit.

## 2. Select one base

| Size | Exact upstream revision | Managed download | Offline check |
|---|---|---|---|
| 1.5B | [df3ce67](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b) | `make download-model` | `make verify-model` |
| 7B | [0396a76](https://huggingface.co/Qwen/Qwen2.5-Coder-7B/tree/0396a76181e127dfc13e5c5ec48a8cee09938b02) | `make download-7b` | `make verify-7b` |

With `OPENINLINE_MODEL` unset, managed copies live under `models/Qwen2.5-Coder-1.5B` and `models/Qwen2.5-Coder-7B`. Allow approximately 3.1 GB or 15.3 GB respectively for the base, plus temporary space and room for datasets and outputs. The downloader invokes the pinned `hf` CLI and checks all expected files, including the 7B shard index and four shards.

To point at an existing BF16 snapshot instead, set the variable for that size before checking it. The model download targets then verify the supplied directory without writing to it. Instruct, quantized or merged checkpoints will fail verification.

```sh
export OPENINLINE_MODEL="/path/to/Qwen2.5-Coder-7B"
make verify-7b
```

Use a separate folder for each base and keep adapters elsewhere. Verification rejects extra SafeTensors files or indexes, PyTorch model binaries and adapter configuration in the base directory. For example, a loose `model.safetensors` can take precedence over the four verified 7B shards. If verification lists unexpected files, point `OPENINLINE_MODEL` at a clean snapshot. The downloader leaves conflicting files untouched. Cache metadata and symlinks to verified files are fine.

Switch the variable when changing size or run `unset OPENINLINE_MODEL` to return to the managed copies.

## 3. Run preflight

Select the language and size you have prepared. These examples show two of the four supported combinations.

**Go · 1.5B**

```sh
.venv/bin/python scripts/experiment.py go --size 1.5b
```

**Markdown · 7B**

```sh
.venv/bin/python scripts/experiment.py markdown --size 7b
```

Preflight verifies source manifest pins, checks the ordered train and validation data against their expected hashes, checks the model files, compares every tensor header against a shape-only model and plans one pass over the data. It reports device availability without loading the base into accelerator memory. Training requires `device_available` to be true. The default recipes use MPS. A separate TOML passed with `--config` can select CUDA or CPU. We timed these default configurations on MPS. The [CUDA timings](../getting-started/hardware.md#later-cuda-studies) cover different Markdown studies.

## 4. Launch explicitly

Run one command at a time, with the matching base selected. Choose a fresh output path for each experiment. Only the explicit execution command runs the optimizer.

**Go · 1.5B**

```sh
.venv/bin/python scripts/experiment.py go --size 1.5b --execute --output outputs/go-small
```

**Go · 7B**

```sh
.venv/bin/python scripts/experiment.py go --size 7b --execute --output outputs/go-large
```

**Markdown · 1.5B**

```sh
.venv/bin/python scripts/experiment.py markdown --size 1.5b --execute --output outputs/md-small
```

**Markdown · 7B**

```sh
.venv/bin/python scripts/experiment.py markdown --size 7b --execute --output outputs/md-large
```

### Single-stage defaults

The historical [G06 7B fit](../models/go/v0.1.0-rc1-7b.md#rebuild-the-inputs) validated at steps 0, 160 and 320. Both sizes use the 64-step interval in the checked-in Go configuration.

| Parameter | Go | Markdown |
|---|---:|---:|
| Updates | 320 | 120 |
| Warmup updates | 27 | 10 |
| Validation interval | 64 | 30 |
| Supervised tokens, including EOS | 305,884 | 73,487 |

Both recipes use seed 702, microbatches of two, Adam, a peak learning rate of 0.0001, cosine decay to 15% of peak and gradient clipping at 1.0. LoRA covers the Q, K, V and output projections in decoder layers 16–27 at rank 16, alpha 32 and zero dropout. This gives 1,867,776 trainable parameters for 1.5B and 4,325,376 for 7B. Length grouping reduces padding and each update is balanced by supervised tokens. Only completion tokens and one EOS contribute to the loss.

Each run writes `run.json`, `metrics.jsonl`, checkpoint directories and `best.json`. The trainer records the lowest validation loss and retains the earlier checkpoint on a tie. For a release, also check [editor behavior](../evaluation/checkpoint-selection.md). At 7B, [G07](recipes/go-g07.md#explicit-training-and-midpoint-review) shipped step 240 even though loss fell again at 320. Step zero is the unadapted base. If `adapter` is null, the base won. Do not select a checkpoint using the final panel. Exact optimizer trajectories may vary by platform and dependency versions.

## 5. Check the selected adapter

For example, after the Go 1.5B run, use the directory named in `best.json`. The command below exits if the base won.

```sh
run=outputs/go-small
step=$(.venv/bin/python -c '
import json, sys
with open(sys.argv[1]) as f:
    step = json.load(f)["adapter"]
if not step:
    sys.exit("Base won")
print(step)
' "$run/best.json") &&
.venv/bin/python scripts/check_adapter.py "$run/$step" --size 1.5b --config configs/go-20k.toml
```

The checker validates the base identity and revision, layer selection, factor shapes, dtype and finite values. Add `--load` to load the local BF16 model on CPU through standard PEFT and compare every factor with its saved tensor. This needs enough RAM for the full base. Use the corresponding size and exact configuration for any other recipe.

For testing, pair `adapter_config.json` and `adapter_model.safetensors` with the corresponding unadapted base. Keep Go and Markdown in separate directories. A 1.5B adapter cannot be applied to 7B. Avoid applying an adapter twice to a fused checkpoint.

See the [benchmark guide](../evaluation/benchmarks.md) and [release validation](../evaluation/release-validation.md). A successful load establishes compatibility with the tested path. It does not establish model quality, release clearance or production readiness.

---

[Documentation](../README.md) · [Command reference](../reference/commands.md)
