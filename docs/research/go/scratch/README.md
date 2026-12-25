# Go completion from scratch

[Experiment registry](../../experiments.md) · [Go50 pilots and rebuilds](go50.md) · [Calls and numbers](calls.md) · [Methods and offline checks](methods.md)

**A model can learn to fill a gap and still make the editor worse.** On the same 1,024 Go sites, a model trained with extra insertions filled 614 gaps but got just 101 sites fully right. Giving it both insertions and examples of when to stop raised that to 592, even though it filled six fewer gaps. That result changed how we compared models.

From December 19–25, 2026 we trained small dense models from random initialization. These are development experiments. For downloadable models see the [Go adapters](../../../models/go/README.md). The adapters use different data, models and benchmarks. Even the two panels with 1,536 gaps ask different questions.

## What did more parameters buy?

We held the training stream, peak learning rate and update budget fixed. A complete site requires an exact visible fill and valid silence at **both** cursor positions after restoring the missing text. Each request has 250 ms. The same Studio evaluated all three models. Timing is the 95th percentile across 6,303 editor requests.

| Model at step 33,792 | Complete / 1,536 | Exact / 1,536 | Quiet at both / 1,536 | Transfer / 512 | External / 800 | p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Go50 at 0.00060 | 894 | 920 | 1,465 | 208 | 63 | 28.74 |
| Go100 at 0.00060 | 957 | 991 | 1,465 | 213 | 82 | 37.87 |
| Go250 at 0.00060 | 984 | 1,012 | 1,468 | 219 | 84 | 47.14 |

- **Go50 → Go100.** Go100 gained 150 sites and lost 87. The change was +4.10 percentage points, with a paired 95% interval of +2.02 to +6.19. Most of the gain came from exact insertions. The 19-site external gain also held up after removing near matches.
- **Go100 → Go250.** Go250 gained 106 and lost 79. The change was +1.76 points (−0.07 to +3.62). Its lead of 27 fell short of the planned 31 sites. It also needed about 9 ms more at p95. We retained Go250 R1 as the control for further Go250 tests.
- **Loss.** Natural code improved from 0.557 to 0.532 to 0.513 bits per byte. Infill improved from 0.535 to 0.515 to 0.497. Neither measure exposed the failure on intact empty calls. Go250 R1 stopped immediately on **0 of 512** such requests.

![Paired 95% intervals for changes in complete sites. Go100 gained 63 over Go50. The other four intervals include zero.](../../figures/go-scratch.svg)

[Chart data](effects.csv). The size comparisons use 0.00060. The Go100 rate comparison uses 0.00075 against 0.00060. The last two rows compare each Go250 Calls run with its own control.

### Why we fixed the endpoint in advance

At 24,576 steps Go250 led Go100 by 102 sites. At 30,720 it trailed by nine. Choosing the biggest lead after looking at the scores would change the conclusion.

| Update | Go50 | Go100 | Go250 |
|---:|---:|---:|---:|
| 8,192 | 161 | 496 | 553 |
| 16,384 | 581 | 707 | 696 |
| 24,576 | 662 | 678 | 780 |
| 27,776 | 667 | 699 | 749 |
| 30,720 | 782 | 804 | 795 |
| 33,792 | 894 | 957 | 984 |

All entries count complete sites out of 1,536 at 0.00060. [Checkpoint data](checkpoints.csv) includes both alternative rates, the follow-up runs and two fixed weight averages.

## Learning-rate screens

The early **904-site** screen used a shorter schedule. We saved the optimizer before a 512-update cooldown and resumed longer runs from the uncooled state. Extending the cooled checkpoint would have changed the comparison. Counts below are complete sites at the end of the short branch.

| Training study | Steps | 0.00030 | 0.00045 | 0.00060 | 0.00075 | 0.00080 | 0.00100 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Go50 R6 | 4,608 | 91 | 97 | 75 | — | 102 | 65 |
| Go100 R1 | 2,816 | — | 92 | 78 | 99 | — | — |
| Go250 R1 | 2,816 | — | 30 | 36 | 73 | — | — |

[All 22 calibration observations](calibration.csv) include the points before cooldown. The separate Go100 feasibility run on Studio scored 55 against 59 for Go50 at 2,304 steps. The matched CUDA run scored 64 for Go100. All three got 169 gaps exactly right. Device and model size changed together in the first comparison.

**Go50.** The highest rate minimized token loss but produced 995 unwanted offers at 1,808 intact positions. We extended 0.00080. At 16,384 it trailed 0.00060 by 211 complete sites despite filling just five fewer gaps. At 33,792 it led 901 to 894, with 17 more unwanted offers. The small lead did not justify changing the reference.

**Go100.** The short 0.00075 lead had an uncertain lower bound. Both full runs completed. The higher rate scored 964 vs 957, a net seven from 104 gains and 97 losses (−1.41 to +2.38 points). It made fewer unwanted offers, 50 vs 70, but stopped on only 36 of 64 trailing numbers vs 55. We kept 0.00060 for matched experiments.

**Go250.** At 0.00075 the short run gained 47 sites and lost ten against 0.00060. Exact multiline answers dropped from 22 to 14 of 351, missing operator suggestions doubled from 14 to 28 of 202, and natural-code loss worsened. At 0.00045 token losses were lowest and exact gaps highest, but the model stayed quiet at both controls on only 133 sites. Only 0.00060 ran to the full endpoint. Its choice preserves a common comparison across sizes. The other full-rate outcomes remain unknown.

## What should change next?

The [call studies](calls.md) produced a repeatable improvement on real empty calls and exposed losses on intact numbers. The main panel has 75 gaps between parentheses and **no intact requests there**, so it cannot directly reward the new behavior. Keep those paired tests alongside the broad panel, and measure failures to terminate separately.

These are single-seed development results. The intervals describe variation across owners or linked families. Repeated use of the same panels and selection among several experiments limit the conclusions. No scratch checkpoint has passed independent release qualification.
