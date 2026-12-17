# Training and checking a LoRA

Start with a verified Go or Markdown dataset from the [quick start](../../README.md). The recipes use a frozen BF16 Qwen2.5-Coder Base checkpoint and FP32 low-rank factors. The reference runs used Apple silicon with PyTorch MPS. The [Go 1.5B v0.1.0 release](../models/go/v0.1.0-1.5b.md) uses the G06 dataset. The [Go 7B release candidate](../models/go/v0.1.0-rc1-7b.md) uses the same selection with a different validation schedule. The [earlier 7B Go results](../archive/early-experiments.md) used G04.

[Markdown FIM v0.2.0](../models/markdown/v0.2.0.md) uses R8 with a separate lookup warm-up and rehearsal. The [input rebuild](../models/markdown/v0.2.0.md#rebuild-the-training-inputs) reconstructs the ordered batches. The single-stage recipes below do not train those checkpoints.

The earlier v0.1.0-rc1 Markdown releases used R5 [1.5B step 52](../models/markdown/v0.1.0-rc1-1.5b.md) and [7B step 78](../models/markdown/v0.1.0-rc1-7b.md). Both checkpoints came from 104-update fits. The [R4-public guide](recipes/markdown-r4.md) reproduces the earlier studies. R5 changed the prompts and optimizer order.

**[Go FIM v0.3.0](../models/go/v0.3.0.md)** uses G08. Both sizes reuse the [G07 data preparation](recipes/go-g07.md#build-the-mixed-study) and train attention and MLP projections across all 28 blocks. See [initialization, batching and checkpoint selection](../models/go/v0.3.0.md#training-data-and-settings) before using the earlier commands.

For **[Go FIM v0.2.0](../models/go/v0.2.0.md)**, G07 uses a mixed training set, 512 loss-validation examples and an editor screen every 80 steps. The Go commands and lowest-loss selection below describe G06. The lowest-loss 7B G07 checkpoint came after the selected adapter.

## Which training plan?

Use the [Apple silicon hardware guide](../getting-started/hardware.md) to estimate elapsed time and memory. The [experiment registry](../research/experiments.md) identifies the dataset and adapter settings behind each result.

The numbered steps below describe the checked-in Go and Markdown recipes. The [later Markdown studies](../research/markdown/completion-quality.md) also tested all 28 layers with attention and MLP projections, explicit immediate stops and [behavioral checkpoint selection](../evaluation/checkpoint-selection.md). Those data and checkpoint choices are separate from the public recipes.

In both settings the objective sums completion and EOS losses and divides by the number of supervised positions across the entire optimizer update. With varying answer lengths, averaging microbatch means would change the weight of a short answer. Later runs staged inputs and grouped transfers of detached loss values to reduce host synchronization. They preserved the microbatch order, gradient accumulation and precision. Changing the attention implementation or batch size requires a fresh numerical comparison.

## 1. Install and check the trainer

```sh
.venv/bin/python -m pip install -r requirements-train.txt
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

Switch the variable when changing size or run `unset OPENINLINE_MODEL` to return to the managed copies.

## 3. Run preflight

Select the language and size you have prepared. These examples show two of the four supported combinations.

```sh
.venv/bin/python scripts/experiment.py go --size 1.5b
.venv/bin/python scripts/experiment.py markdown --size 7b
```

Preflight verifies source manifest pins, checks the ordered train and validation data against their expected hashes, checks the model files, compares every tensor header against a shape-only model and plans one pass over the data. It reports device availability without loading the base into accelerator memory. Training requires `device_available` to be true. The default recipes use MPS. A separate TOML passed with `--config` can select CUDA or CPU. Those backends have no published performance results here.

## 4. Launch explicitly

Run one command at a time, with the matching base selected. Choose a fresh output path for each experiment. Only the explicit execution command runs the optimizer.

```sh
.venv/bin/python scripts/experiment.py go --size 1.5b --execute --output outputs/go-small
.venv/bin/python scripts/experiment.py go --size 7b --execute --output outputs/go-large
.venv/bin/python scripts/experiment.py markdown --size 1.5b --execute --output outputs/md-small
.venv/bin/python scripts/experiment.py markdown --size 7b --execute --output outputs/md-large
```

| Parameter | Go | Markdown |
|---|---:|---:|
| Updates | 320 | 120 |
| Warmup updates | 27 | 10 |
| Validation interval | 64 | 30 |
| Supervised tokens, including EOS | 305,884 | 73,487 |

Both recipes use seed 702, microbatches of two, Adam, a peak learning rate of 0.0001, cosine decay to 15% of peak and gradient clipping at 1.0. LoRA covers the Q, K, V and output projections in decoder layers 16–27 at rank 16, alpha 32 and zero dropout. This gives 1,867,776 trainable parameters for 1.5B and 4,325,376 for 7B. Length grouping reduces padding and each update is balanced by supervised tokens. Only completion tokens and one EOS contribute to the loss.

Each run writes `run.json`, `metrics.jsonl`, checkpoint directories and `best.json`. Select the lowest validation loss, retaining the earlier checkpoint on a tie. Step zero is the unadapted base. If `adapter` is null, the base won. Do not select a checkpoint using the final panel. Exact optimizer trajectories may vary by platform and dependency versions.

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

See the [benchmark guide](../evaluation/benchmarks.md) and [distribution review](../datasets/provenance.md). A successful load establishes compatibility with the tested path. It does not establish model quality, release clearance or production readiness.

## Optional Markdown research tools

The [local experiment guide](custom-datasets.md) covers custom pinned splits, explicit immediate stops, full-depth attention and MLP adapters, optional input staging and offline checkpoint comparisons.

## Research runs

[Reproduce Go v0.2.0](recipes/go-g07.md) to build G07, verify its schedule, pause and resume at step 160, and select the released checkpoint for each model size.

[Reproduce R4-public](recipes/markdown-r4.md) to rebuild both 7B Markdown studies from Hugging Face, check the shared training schedule and compare checkpoints on the published development panel.

The [R4 tooling guide](objectives.md) covers opt-in Markdown objectives, optimizer state, update telemetry and paired screening on local development panels. The existing recipe commands keep ordinary cross-entropy and require explicit execution.
