# Your first training run

Start with a single-stage recipe. Both examples below separate downloading, offline reconstruction, preflight and fitting. You can stop after any step. If you want the published adapters, go straight to [model downloads](../models/README.md).

## 1. Verify one dataset

After [installation](installation.md), choose one path and keep the same data directory throughout.

| Goal | Recipe | Prepared train / validation |
|---|---|---:|
| Learn the Go workflow used before G07 | [Go G06](../training/recipes/go-g06.md) | 20,000 / 453 |
| Try a smaller writing experiment | [Early Markdown](../training/recipes/markdown-10k.md) | 10,200 / 450 |

Both recipes finish with an offline verification command. Investigate any checksum mismatch before continuing. For a specific model version, check the [reproduction guide](../reference/reproducibility.md).

## 2. Check the plan

[Install the trainer](../training/README.md#1-install-and-check-the-trainer), then [download or verify the 1.5B base](../training/README.md#2-select-one-base). For the Go example, run the following from the repository root.

```sh
.venv/bin/python scripts/experiment.py go --size 1.5b
```

For the writing example, substitute `markdown` for `go`. Confirm the input hashes, model size, update count and trainable layers. Expect 320 updates for Go or 120 for Markdown. Preflight can report `device_available` as false. Resolve the [device setting](../training/README.md#4-launch-explicitly) before execution.

## 3. Fit and check

When ready to allocate the device, run only the matching [explicit execution command](../training/README.md#4-launch-explicitly) with a new output directory. Training creates a run record, metrics and checkpoints. Check [the selected adapter](../training/README.md#5-check-the-selected-adapter) before evaluating it.

Use [one replay workflow](../evaluation/benchmarks.md) for both the base and the trained adapter. Compare the same prompts with identical settings. A lower loss alone cannot tell you whether the editor offers more useful insertions.

---

[Documentation](../README.md) · [Command reference](../reference/commands.md)
