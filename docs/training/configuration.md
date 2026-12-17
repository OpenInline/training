# Trainer configuration

[Single-stage workflow](README.md) · [Research objectives](objectives.md) · [Command reference](../reference/commands.md)

## Match the configuration to the data

| Configuration | Purpose | Rank / final blocks | Updates | Warm-up | Validate every |
|---|---|---:|---:|---:|---:|
| [go-001](../../configs/go-001.toml) | Original pilot | 8 / 8 | 48 | 4 | 12 |
| [go-20k](../../configs/go-20k.toml) | G06 default | 16 / 12 | 320 | 27 | 64 |
| [go-g07](../../configs/go-g07.toml) | G07 mixed study | 16 / 12 | 320 | 27 | 80 |
| [markdown-10k](../../configs/markdown-10k.toml) | Earlier writing recipe | 16 / 12 | 120 | 10 | 30 |
| [markdown-full](../../configs/markdown-full.toml) | Custom study around 6,000 rows | 16 / 28 | 92 | 8 | 23 |
| [markdown-r4](../../configs/markdown-r4.toml) | R4 study | 16 / 28 | 104 | 9 | 26 |

All six configurations use two examples per microbatch, seed 702, Adam, a peak learning rate of 0.0001, cosine decay to 15% of peak and gradient clipping at 1.0. The default device is `mps`. For a supported custom run, copy the appropriate TOML and set `device` under `[run]` to `cpu` or `cuda`. Pass its path via `--config` and review preflight. The fixed `--g07` path rejects overrides.

## What changes the fit?

**Coverage.** The frozen BF16 base supplies the original weights. The trainer learns FP32 low-rank factors. In these configurations alpha is twice rank. The 28-block configurations include attention and MLP projections. The shallower configurations adapt attention only.

**Supervision.** Tokenize the prompt and insertion separately. Mask the prompt and include one end token in the target. For ordinary cross-entropy, sum the supervised token losses across the update and divide by the total supervised positions. Averaging microbatch means gives short targets a different influence. Explicit immediate stops have one supervised position.

**Order.** Length grouping reduces padding. To isolate one change in a custom Markdown study, [reuse the control groups](custom-datasets.md#keep-optimizer-groups-fixed) and verify the reported digest. If a recipe supplies an explicit optimizer order, use that order. Matching a row count and seed is insufficient.

**Memory.** Staging batches trades device memory for fewer transfers. Changing attention, precision or batch size can change the numerical result. See [measurements and timing boundaries](../getting-started/hardware.md) before comparing runs.

---

[Documentation](../README.md) · [Training](README.md) · [Command reference](../reference/commands.md)
