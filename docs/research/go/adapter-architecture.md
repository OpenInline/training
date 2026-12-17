# Full-depth Go adapters and distillation (G08)

**For a smaller adapter, try attention in every layer. For the highest observed source match, include the feed-forward projections too.** Both changes improved on the 1.5B control with two initializations. The extra gain from the feed-forward projections is less certain.

[G08 downloads and format results](../../models/go/v0.3.0.md) · [Released G07 checkpoints](../../models/go/v0.2.0.md) · [Public G07 recipe](../../training/recipes/go-g07.md) · [Experiment registry](../experiments.md)

## Keep the data fixed

We reused the G07 mixture, its 20,000 examples, 305,884 supervised positions including EOS, learning rates and order. Each fit started from BF16 Qwen2.5-Coder Base and ran 320 updates. The first control reproduced all four 1.5B G07 study checkpoints byte for byte. The replication changed only the initialization seed within each configuration. Changing matrix shapes changes the initialization even with a shared seed.

We scored greedy, serial completions on an MLX 8-bit base with separate adapters and the pinned G07 editor replay. The 534 natural selection cases and 1,536 natural validation cases come from different owners. Both panels had already been opened. We compare the fixed endpoint here, including when an earlier checkpoint scored better on selection. The counts measure exact visible insertions. Another valid edit can differ from the original.

## 1.5B at step 320

| Configuration | Attention layers | Rank | Seed 702 exact /1,536 | Seed 1702 exact /1,536 | Parse errors, 702 / 1702 | Incorrect copies, 702 / 1702 |
|---|---|---:|---:|---:|---|---|
| G07 control | Last 12 | 16 | 574 | 580 | 16 / 18 | 41 / 39 |
| Double rank | Last 12 | 32 | 581 | — | — | — |
| Depth | All 28 | 16 | 603 | 606 | 13 / 11 | 33 / 30 |
| Wide | All 28, plus MLP | 16 | 613 | 617 | 12 / 13 | 31 / 25 |

All configurations adapted the query, key, value and output projections. Wide also adapted the gate, up and down projections in each block. Alpha was twice the rank. A dash indicates that we did not run a second initialization for that arm.

With seed 702, wide added 72 exact answers and lost 33 against control. With seed 1702 it added 75 and lost 38. Of those changes, 60 gains and 28 losses occurred on the same requests across both seeds. At the second initialization, excluding similar-source cases left a 2.03 percentage point gain on 1,376 requests.

| Paired difference in source match | Mean across seeds | 95% owner bootstrap interval |
|---|---:|---:|
| Depth minus control | +1.79 pp | +0.74 to +2.80 |
| Wide minus control | +2.47 pp | +1.30 to +3.64 |
| Wide minus depth | +0.68 pp | −0.27 to +1.60 |

We averaged the paired change for each request across the two seeds before resampling the 219 owners. These intervals describe owner variation. Two initializations cannot characterize training variance. Depth captured most of the measured gain with about one quarter of the wide adapter storage. The additional cost buys an uncertain improvement over depth. On the separate missing-evidence diagnostic the second wide fit still offered text on all 72 requests.

## Token distillation

Unlike [teacher selection](../teacher-assisted-selection.md), this experiment changed the training loss. A frozen G07 7B step 240 adapter on the BF16 base saw each training prompt and the correct preceding tokens. At each target position we kept its top 32 probabilities and combined the remaining mass in one bin. The student used 75% ordinary cross-entropy and 25% teacher-to-student KL divergence over those 33 bins at temperature one.

At seed 702 the control moved from 574 to 577 exact insertions and wide from 613 to 611. The teacher adapter had trained on the first 15,016 of the 20,000 rows. The remaining 4,984 also trained the student. Neither subset is a test set. We found little reason to add this teacher pass to the default recipe. Other teacher choices, mixtures and selective application remain untested here.

## Transfer to 7B

After the 1.5B replication, we trained one new 7B model with the wide configuration and initialization 702. It ran for 320 updates. We compared four checkpoints with the 7B base and the released G07 adapter at step 240. Each row uses the same previously opened requests.

| 7B route | Screen exact /534 | Validation exact /1,536 | Parse errors | Severe repetition flags | Incorrect copies |
|---|---:|---:|---:|---:|---:|
| Base | 182 | 594 | 140 | 12 | 26 |
| G07 step 240 | 225 | 710 | 13 | 1 | 25 |
| G08 step 80 | 219 | 708 | 5 | 0 | 25 |
| G08 step 160 | 226 | 731 | 5 | 1 | 21 |
| G08 step 240 | 228 | 731 | 4 | 1 | 23 |
| G08 step 320 | 231 | 732 | 2 | 0 | 21 |

At matched step 240 the wider adapter added 21 exact suggestions. The screen selected step 320. Against the released G07 checkpoint it gained 54 and lost 32 correct insertions, a 1.43 percentage point improvement (95% owner bootstrap interval +0.08 to +2.69). Excluding similar-source requests left a gain of 1.38 points with the interval reaching zero. The last three checkpoints finished within one exact match of each other.

On 21 intact continuation cases, immediate stops fell from 18 to 16 and one unwanted offer reached the editor. The later checkpoint still suggested text on all 72 missing-evidence requests. On the constructed grounding questions it matched 52 answers, down from 56 for G07 and 66 for base. A parseable completion can still refer to the wrong value. The [v0.3.0 release](../../models/go/v0.3.0.md) uses step 320 at both sizes, with initialization 1702 at 1.5B and 702 at 7B. Review the [4-bit comparisons](../../models/go/v0.3.0.md#format-comparison) before upgrading from [v0.2.0](../../models/go/v0.2.0.md).

---

[Documentation](../../README.md) · [Research](../README.md) · [Reproducibility](../../reference/reproducibility.md)
