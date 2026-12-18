# Go G07 · Reproduce the v0.2.0 recipe

For [Go v0.3.0](go-g08.md) and [1.5B v0.4.0](go-g09.md), use the mixed study preparation and schedule check below. The G07 training and checkpoint selection commands reproduce the earlier adapter configuration.

Both [1.5B](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-LoRA/tree/v0.2.0) and [7B](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-LoRA/tree/v0.2.0) use G07. You can rebuild the ordered training data, loss validation, attribution and optimizer schedule from public inputs. The editor panels used for checkpoint selection and confirmation remain private. A new fit can differ numerically from the published weights.

## Build the mixed study

Start with the [Python 3.12 environment](../../getting-started/installation.md). Run commands from the repository root. Use a fresh `OPENINLINE_DATA` directory if you want to preserve earlier builds. Keep it set throughout. Skip preparation steps for inputs you already have and run their verification commands.

```sh
make download-data download-validation &&
make prepare-go &&
make verify-go &&
make download-fim FIM_CONFIG=go &&
.venv/bin/python scripts/fim.py prepare --config go --development &&
.venv/bin/python scripts/fim.py verify --config go --development &&
.venv/bin/python scripts/g07.py prepare &&
.venv/bin/python scripts/g07.py verify
```

The [selector](../../../scripts/g07.py) reads only the original G06 training file and its index from `go-20k`. It checks both hashes, the Qwen tokenizer and the [pinned Go development import](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/tree/86f00b1089089f98441ad9105dd3a1475f1926dc). The ordinary `experiment.py go` command still uses G06. A direct `--fim` experiment uses the public import alone.

- Match the original histogram of answer lengths before EOS. Prefer public rows in each bucket. Fill deficits with G06 rows of that length. Order candidates and the final selection by SHA-256 of `g07-v1|` followed by the hexadecimal prompt digest.
- Drop incoming prompt collisions after removing whitespace and case folding. Reserve loss-validation owners outside the selected training set and the entire G06 training pool.
- Keep 18,063 OpenInline FIM examples and 1,937 G06 examples. The latter include 800 two-token and 1,050 three-token completions.
- Keep both aligned indexes under `go-g07` alongside the data, `study.json` and `audit.json`. Verification checks the pinned audit and all five file digests offline. Preserve the original [source credits and notices](../../datasets/openinline-fim.md) and [G06 provenance](../../datasets/README.md) when reusing the data.

## Check a schedule without training

Install the training dependencies and choose the matching unmodified BF16 Base. For a local snapshot, [set OPENINLINE_MODEL](../README.md#2-select-one-base) to the corresponding directory. For 7B, change `size` to `7b` and use `make download-7b`.

```sh
.venv/bin/python -m pip install -r requirements-train.txt &&
size=1.5b &&
make download-model &&
.venv/bin/python scripts/experiment.py go --size "$size" --g07
```

The [configuration](../../../configs/go-g07.toml) uses MPS, seed 702, rank 16, alpha 32 and the last 12 layers of attention projections. Inputs are staged on device. Both schedules use 10,000 microbatches of two examples across 320 updates. The training budget is 305,884 supervised tokens, including EOS. Loss validation uses 512 examples and 7,474 supervised tokens.

Check `device_available` before launching. The optimizer group SHA-256 must be `0a99fb5f3900f78373b91f967f62fd37c854e4f5b9ea9cfaf5d21c6011c4a4d4`. Preflight also reports the released prefix of that schedule.

| Size | Trainable parameters | Release directory | Rows consumed | Supervised tokens |
|---|---:|---|---:|---:|
| 1.5B | 1,867,776 | `step-0320` | 20,000 | 305,884 |
| 7B | 4,325,376 | `step-0240` | 15,016 | 229,458 |

**Rebuilding G08 inputs? Stop here.** [G08 uses a different adapter](go-g08.md). The commands below train G07.

## Explicit training and midpoint review

Only run the next commands if you intend to train. Choose a new directory. The first invocation saves checkpoints every 80 updates and pauses after update 160 on the full 320-update learning-rate schedule.

```sh
run="outputs/go-g07-$size"
.venv/bin/python scripts/experiment.py go --size "$size" --g07 --output "$run" --execute
```

Save the printed manifest SHA-256 at the pause. Review the run, then set `pin` to that recorded value. The first command below checks the snapshot and run identity without continuing. The second resumes through update 320. Keep the same environment, base, data and output directory.

```sh
pin='replace-with-the-recorded-midpoint-sha256'
.venv/bin/python scripts/experiment.py go --size "$size" --g07 --output "$run" --resume "$pin"
```

After the resume check passes, continue the fit in the same shell.

```sh
.venv/bin/python scripts/experiment.py go --size "$size" --g07 --output "$run" --resume "$pin" --execute
```

Select the directory in the table for a release comparison. The trainer records minimum loss in `best.json`. On 7B, step 320 reduced validation loss but exact visible insertions fell from 225 to 218 on 534 natural development edits. The release used step 240.

```sh
case "$size" in
  1.5b) step=step-0320 ;;
  7b)   step=step-0240 ;;
esac
.venv/bin/python scripts/check_adapter.py "$run/$step" --size "$size" --config configs/go-g07.toml
```

## What the scores measure

The [offline scoring helpers](../../../scripts/g07_scores.py) accept aligned cases and already filtered editor responses. They count exact visible text, flag literal repeats on mismatches and distinguish immediate EOS from a blank response. For natural edits, compare the same cases in the same order. The paired bootstrap samples owners with replacement 10,000 times using seed 702 and reports case-weighted differences in percentage points. A nonmatch can still be a valid alternative.

[Tests](../../../tests/test_g07.py) use synthetic cases. The 512 public loss-validation examples cannot substitute for the private editor screen or the separate 1,536-edit confirmation set. For a new experiment, choose checkpoints on a separate development panel and lock the choice before confirmation.

---

[Documentation](../../README.md) · [Training](../README.md) · [Command reference](../../reference/commands.md)
