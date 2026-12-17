# Go G08 · Rebuild the data and verify the schedule

[Go v0.3.0](../../models/go/v0.3.0.md) · [Why full depth?](../../research/go/adapter-architecture.md)

**Public reproduction ends after schedule verification.** Complete the first two sections of G07 and stop before explicit training. The CLI [rejects](../../../scripts/experiment.py) `--g07` with `--config`. The G07 execution command fits the earlier adapter.

## Shared inputs

[Build and verify the G07 mixture](go-g07.md#build-the-mixed-study), then [check the shared optimizer schedule without training](go-g07.md#check-a-schedule-without-training). The group digest applies to both releases. The parameter counts and selected checkpoints in that preflight describe G07. Each checkpoint consumed 18,063 [OpenInline FIM](../../datasets/openinline-fim.md) examples and 1,937 retained [G06 examples](../../datasets/provenance.md#go-g07) from Go Fix SFT. Both reached all 20,000 rows, including the 4,984 rows after the previous 7B checkpoint. No supplemental dataset or teacher-generated targets are needed.

## Adapter and optimization

| Base | Initialization | Order seed | Parameters trained | Release |
|---|---:|---:|---:|---:|
| 1.5B | 1702 | 702 | 18,464,768 | Step 320 |
| 7B | 702 | 702 | 40,370,176 | Step 320 |

The G07 training command uses a different adapter. For G08, start from the [pinned BF16 base](../../models/go/v0.3.0.md#download-and-verify) and train FP32 factors at rank 16 and alpha 32 on all 28 blocks. Adapt `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj` and `down_proj`. Keep the example order at seed 702 even when the initialization seed is 1702. Use the original 10,000 two-row microbatches grouped into 320 updates, with 305,884 supervised tokens including EOS. The verified group digest is `0a99fb5f3900f78373b91f967f62fd37c854e4f5b9ea9cfaf5d21c6011c4a4d4`.

Use the G07 schedule with 27 warm-up updates, a peak learning rate of 0.0001 and a final rate of 0.000015. Clip the gradient norm at 1.0 and validate every 80 updates. The published adapters use ordinary token cross-entropy. The [distillation comparison](../../research/go/adapter-architecture.md#token-distillation) was a separate experiment. The public data recipe reconstructs the training inputs and schedule. The G08 experiment driver and selection panels are separate from that recipe.

---

[Documentation](../../README.md) · [Training](../README.md) · [Command reference](../../reference/commands.md)
