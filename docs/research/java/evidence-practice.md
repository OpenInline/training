# Java J5 · Using facts on either side of the cursor

[Java v0.2.0](../../models/java/v0.2.0.md) · [Earlier Java studies](completion-boundaries.md) · [Experiment registry](../experiments.md#later-studies)

**Targeted practice improved completion when the answer was in the file.** In the 1.5B comparison, adding practice to a full-depth adapter improved the development score at all four checkpoints under both initializations. The model still guessed when a requirement was missing.

## What changed?

A Java method might return a number specified by a configuration record below the cursor. One way to test whether the model reads that record is to change the value while leaving the method unchanged. Remove the value and the safest behavior may be to offer nothing. We track these three outcomes together because a plausible default can match one variant by chance.

We first trained three 1.5B adapters on the same ordered [J4-B inputs](completion-boundaries.md#how-the-training-set-changed). All used rank 16, alpha 32, seed 702 and 320 updates. The control targeted attention in the last 12 layers. The depth variant targeted attention in all 28. The wide variant also targeted the gate, up and down feed-forward projections.

At step 160, the control, depth and wide variants scored 51.26, 52.12 and 52.81 respectively. Wide led at all four saves, yet even its best after-cursor result was 80/432 exact matches against 108/432 for Base. This motivated a separate data comparison.

## What did the practice add?

We replaced 2,100 ordinary examples in the 20,000-row schedule and kept all 3,396 specialist examples. The new exercises included changed facts, fallback choices, argument order and loops. Of the replacements, 300 required an immediate end token because evidence was missing or contradictory. The practice appeared throughout the fit.

The control and practice runs used the same wide architecture, update order, padded widths and cumulative supervised token counts at each save. Per-update target counts varied slightly. The second initialization changed the starting adapter factors while keeping the order fixed. Several types of practice changed together, so this comparison cannot isolate which one mattered most.

| Initialization | Step | Wide OQS | Wide with practice | Change |
|---|---:|---:|---:|---:|
| 702 | 80 | 52.11 | 54.77 | +2.66 |
| 702 | 160 | 52.81 | 54.14 | +1.33 |
| 702 | 240 | 52.74 | 55.52 | +2.78 |
| 702 | 320 | 52.60 | 55.49 | +2.89 |
| 1702 | 80 | 51.96 | 54.27 | +2.32 |
| 1702 | 160 | 52.39 | 54.49 | +2.10 |
| 1702 | 240 | 52.68 | 55.33 | +2.66 |
| 1702 | 320 | 52.48 | 54.90 | +2.42 |

Changes use unrounded scores. At step 320 the paired 95% intervals were +1.48 to +4.36 and +0.87 to +3.96. These describe variation across groups of related prompts. Two initializations with a fixed order give limited evidence about other training runs.

## Why step 240?

**1.5B.** Seed 702 scored slightly higher at step 240. Its lower confidence bound for the change in supported coverage was −3.27 percentage points compared with v0.1.0, beyond our −3 point tolerance. For seed 1702 the bound was −2.47 points. We selected 1702. It passed 137 functional checks, two more than that seed at step 320.

**7B.** We ran the practice recipe at seed 702. At step 240 the model matched 236 answers with evidence after the cursor, compared with 222 at step 320. It also passed one more functional case. Step 320 stopped on four more missing prompts and had lower validation loss. The overall score difference of +0.24 points in favor of step 240 was uncertain, with a paired interval from −0.29 to +0.83.

The 7B run exceeded our zero-retry target for CUDA memory allocation. Two retries occurred by initial validation and one each at updates 34 and 234. All 320 optimizer updates and five validations appeared in order, with finite losses and no out-of-memory errors. We accepted the run after inspecting the trace, checking the training inputs and verifying the selected adapter and fused tensors. We did not repeat the run under a different allocator configuration.

## What changed in editor replay?

The development comparison uses fused MLX 8-bit builds with OpenInline 0.11.0 and serial oMLX 0.8.5 on a Mac Studio. The OpenInline Quality Score (OQS) weights functional success at 35%, natural exact matches at 25%, contextual evidence and edits at 15% each, and stopping at 10%. OQS-250 counts only successful editor decisions completed within 250 ms on that setup.

| Size and build | OQS | OQS-250 | Functions /160 | Natural /512 | Evidence before /432 | Evidence after /432 | Missing stops /432 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1.5B Base | 50.72 | 50.30 | 130 | 159 | 115 | 108 | 15 |
| 1.5B v0.1.0 | 51.56 | 51.56 | 131 | 173 | 85 | 68 | 7 |
| 1.5B v0.2.0 | 55.33 | 55.33 | 137 | 174 | 147 | 126 | 15 |
| 7B Base | 61.63 | 57.34 | 144 | 190 | 264 | 190 | 0 |
| 7B v0.1.0 | 62.78 | 58.29 | 146 | 216 | 249 | 145 | 4 |
| 7B v0.2.0 | 67.19 | 62.74 | 150 | 217 | 329 | 236 | 10 |

Both sizes gained just one natural exact match over v0.1.0. On the 432 prompts where the decisive fact followed the cursor, the gains were 58 exact matches at 1.5B and 91 at 7B. In contrast to the matched 1.5B practice experiment, the release comparison changes both adapter coverage and training data. We have no equivalent 7B wide control on the old data.

**A correct answer still gives little assurance that the model will stop when the evidence disappears.** At 1.5B, none of the 432 groups combined two exact supported answers with a correct stop on the missing variant. At 7B, both supported answers were exact in 225 groups, but only two also had the correct stop. Compiler checks cannot tell whether an invented default is appropriate.

Against v0.1.0, the paired OQS changes were +3.77 points at 1.5B (95% interval +2.34 to +5.27) and +4.40 at 7B (+2.48 to +6.32). These are reused development panels. See the [separate checks by format](../../models/java/v0.2.0.md#format-comparison) for regressions and the [reproducibility guide](../../reference/reproducibility.md) for public coverage. The exact exercise set, order and evaluation inputs remain private.

---

[Documentation](../../README.md) · [Research](../README.md) · [Java releases](../../models/java/README.md)
