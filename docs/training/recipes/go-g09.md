# Go G09-C · Verify the extra training stage

[1.5B release](../../models/go/v0.4.0.md) · [Experiment and controls](../../research/go/ordinary-practice.md) · [Reproduction coverage](../../reference/reproducibility.md)

G09-C starts from Qwen2.5-Coder Base. It learns from 2,500 additional natural gaps, then continues on the original 20,000 G08 examples. The public tools verify the warm-up content and order, main mixture and optimizer groups. The two-stage trainer and editor selection panels remain separate.

## Verify both inputs

1. [Build and verify the G07 mixture](go-g07.md#build-the-mixed-study). Keep its verified Go development import and the same `OPENINLINE_DATA` setting. No new dataset download is needed if these inputs already exist.
2. Run the offline check from the repository root. It reads the [ordered IDs](../../../manifests/go-g09-warm.tsv), resolves them against the public Go training rows and checks for normalized prompt overlap with the main training and validation rows.

```sh
.venv/bin/python scripts/g09.py
```

The [checker](../../../scripts/g09.py) verifies 2,500 rows with serialized SHA-256 `80db99b53dc43fca7eb6546b7b02757e51f770baa2a08920e580ec6b3e024510`. It writes no example text. For custom folder layouts, pass `--public` for the verified `fim/go-dev` directory and `--study` for `go-g07`.

3. [Verify the original main schedule](go-g07.md#check-a-schedule-without-training). The G07 command reports the earlier adapter settings. Only the data and update groups apply here. The G09-C adapter uses the [G08 architecture](go-g08.md#adapter-and-optimization).

## Training settings

| Phase | Examples | Two-row microbatches | Updates | LR warm-up | Supervised tokens |
|---|---:|---:|---:|---:|---:|
| Additional practice | 2,500 | 1,250 | 40 | 4 | 25,358 |
| Main fit | 20,000 | 10,000 | 320 | 27 | 305,884 |

- Initialize FP32 adapter factors with seed 1702 on the pinned BF16 1.5B base. Use rank 16 and alpha 32 on all seven attention and feed-forward projections in each of the 28 layers.
- Pair consecutive warm-up rows within each update. Every fourth update has 32 pairs and the others have 31. Use the step-40 adapter as the starting weights for the main fit. Reset Adam and the learning-rate schedule. Keep the main order at seed 702.
- Normalize cross-entropy by the full update's target count including EOS. Clip gradient norm at 1.0. Both phases peak at 0.0001 and finish at 0.000015.
- Validate on the same 512 loss examples at the phase boundary and every 80 main updates. The published adapter is main step 320. Do not stack it with a prior release.

The release used ordinary completion targets throughout. The specialist examples in the comparison arms and any teacher-generated answers are absent from the released recipe.

---

[Documentation](../../README.md) · [Training](../README.md) · [Command reference](../../reference/commands.md)
