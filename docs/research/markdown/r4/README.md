# R4 · Can a Markdown adapter stop only when evidence runs out?

[Research index](../../README.md) · [Experiment registry](../../experiments.md) · [Data design](../dataset-design.md#r4-paired) · [Scoring](../../../evaluation/checkpoint-selection.md)

**For R4 comparisons, keep Paired step 78 as the factual reference and MD9 for retrieval.** We found a reproducible cost to asking the model to withhold more answers. Moving 216 stop examples from intact text to unresolved facts cost 31 supported suggestions out of 480 in each initialization. The model did get more decisions entirely right. Across two runs, the number of complete triples rose from 4 and 6 to 16 each, out of 240. No new intervention preserved all our development safeguards. These results did not warrant changing the Markdown default or transferring the objectives to Go.

![Selection results. More immediate stops on missing and conflicting facts came with more false silence and fewer exact supported answers.](decisions.svg)

## What we compared

We ran five recipes at two initializations, 702 and 1702. The two original 702 controls came first. Eight further fits completed both training and serial evaluation. We paused three additional runs at step 52. All started from BF16 Qwen2.5-Coder-7B Base with FP32 rank-16 LoRA, alpha 32, all seven attention and MLP projections in 28 layers. The optimizer order stayed fixed at 702. Two starts measure sensitivity to initialization under that one order.

Each fit used 8,232 examples and 58,081 supervised positions, grouped into 104 Adam updates with microbatches of two. The learning rate peaked at 0.0001 after nine warmup steps and decayed to 15% of peak. Each ordinary token cross-entropy (CE) sum and each extra loss shared the **original supervised token count in that update** as denominator. The additive terms can change gradient magnitude and clipping.

| Recipe | Change | Compare with |
|---|---|---|
| Paired | 336 intact stops, 54 missing and 54 conflict, ordinary CE | Reference |
| ten | 120 intact stops, 162 missing and 162 conflict, ordinary CE | Paired |
| Weight5 | Add four copies of CE for each unresolved immediate EOS | Paired |
| Binary | Add four times the loss for continuing on a matched supported prompt | Weight5 |
| Rank | Add twice a smooth margin penalty on the same pair | Binary |

The last three completed comparisons used the Paired allocation. Write z for EOS logit minus log-sum-exp of all non-EOS logits. For unresolved U and supported S the continuation loss is `softplus(zS)` and the ranking loss is `softplus(1 − (zU − zS))`. Missing uses partner A and conflict uses B. Both paired objectives add the same 108 two-prompt passes before clipping, with 23,084 extra padded positions. Normal terminal EOS supervision stays unchanged. These are specific doses and pair choices.

## Selection at the fixed endpoint

Each cell shows **702 / 1702** at step 104. The panel uses 60 briefs with evidence on both sides of the cursor. Per placement there are four supported variants, two intact, one missing, one conflict and a separate simple control. Serial greedy MLX 8-bit generation was capped at 24 tokens and replayed through the editor. A stop requires immediate EOS. Silent includes filtered supported offers. Wrong means visible but different from the exact reference. Each triple requires A and B both visibly exact plus the correct unresolved stop.

| Recipe | Exact /480 | Silent /480 | Wrong /480 | Intact /240 | Missing /120 | Conflict /120 | Triples /240 | Matched AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Paired | 318 / 321 | 9 / 10 | 153 / 149 | 233 / 234 | 5 / 8 | 2 / 2 | 4 / 6 | .596 / .611 |
| ten | 302 / 301 | 40 / 41 | 138 / 138 | 227 / 225 | 22 / 22 | 10 / 11 | 16 / 16 | .635 / .644 |
| Weight5 | 281 / 288 | 67 / 66 | 132 / 126 | 233 / 233 | 27 / 27 | 16 / 21 | 15 / 17 | .639 / .635 |
| Binary | 288 / 291 | 56 / 59 | 136 / 130 | 233 / 234 | 25 / 26 | 16 / 18 | 15 / 18 | .626 / .633 |
| Rank | 280 / 294 | 63 / 61 | 137 / 125 | 233 / 232 | 25 / 24 | 18 / 18 | 13 / 19 | .653 / .624 |

Matched AUC compares the greedy EOS margin against both A and B within each placement. Ties earn half credit. Its rival is the **best** alternative token. The training penalty uses all alternatives. A change in one measure need not move the other.

### Which effects survived replication?

- **Allocation.** The ten comparison raised matched AUC by .0359 (95% interval .0026 to .0677). False silence rose 6.46 percentage points (3.96 to 9.17), and exact answers fell 3.75 points (−5.94 to −1.77). Of the original correct answers, 15 and 17 became silent. The rest of the net coverage change also involves previously wrong answers. Supported and unresolved margins rose by 1.448 and 1.471 on average. A broad shift toward stopping explains much of the result, alongside some evidence of better discrimination.
- **Weighting.** False silence rose 11.88 points and exact answers fell 7.29 points. Giving unresolved EOS extra weight alone made useful completions less likely.
- **Continuation.** Binary recovered nine visible suggestions on average versus Weight5. The exact gain was 1.04 points (−0.42 to 2.60). It still lost many answers relative to ordinary CE.
- **Ranking.** Against Binary the matched AUC changes were +.0271 and −.0094. The mean was +.0089 (−.0120 to .0292). The greedy margin gap widened slightly, while the average unresolved stop rate was unchanged. A reliable ranking benefit remains unproven.

The intervals resample 60 whole briefs 20,000 times with replacement, preserving placements and variants. We averaged each brief's paired differences over the two starts first. These are pointwise percentile intervals conditional on the starts. Repeated development use and multiple comparisons limit inference.

### Selection, history and transfer

The original selector retained Paired 702 step 78. The [secondary rule](../../../evaluation/checkpoint-selection.md) selected Paired 104 for both starts. No other recipe met all floors. For Paired 702, step 78 had 322 exact, 475 visible and three triples covering three briefs. Step 104 had 318 exact, 471 visible and four triples covering the same number of briefs. Keep 78 for continuity. The selector changed the preference. The fixed comparisons use 104 and repeat at 78 for sensitivity.

On **historical development** (formerly confirmation), ten gained 0.73 exact points (−1.15 to 2.71), raised silence by 2.81 points and improved matched AUC by .0214 (−.0047 to .0484). The selection accuracy decline did not recur there. On a separate older evidence panel, ten scored 112 and 117 exact out of 192 compared with 137 and 134 for Paired. No newly completed endpoint beat MD9's 69 complete retrieval pairs out of 120. One blinded assistant rated 19–22 of 60 natural suggestions usable unchanged for the eight new endpoints, compared with 23 for Paired 78. This small review cannot estimate acceptance by writers. The independent reserve and held test stayed sealed.

## Loss and stopping decisions

![Paired 702 training CE per update and validation CE at five checkpoints. Validation decreased from 2.266 to 1.897.](loss.svg)

Across full fits, endpoint natural loss ranged from 1.8949 to 1.9028. Both plain Paired controls clipped at norm 1 on 49 of 104 updates. Paired interventions clipped on 65–71. Neither loss nor clip count could substitute for replay. The continued loss improvement after step 78 alone cannot establish overfitting or better usefulness.

We kept the full schedule when screening at 52. The three ten interventions showed only 314, 355 and 356 visible offers, below the 360-offer review boundary. They remain **censored**. Recovery is unknown. We continued the three Paired interventions to preserve the direct comparisons. All 1702 runs were uninterrupted. The original trainer failed before its first update on a name collision. After repair a live step-53 restart check matched parameters, Adam state and diagnostics. [Resource measurements](../../../getting-started/hardware.md) separate fit and evaluation time.

## Data availability and next test

[Rebuild the R4-public studies](../../../training/recipes/markdown-r4.md) with [Markdown Decisions](https://huggingface.co/datasets/OpenInline/Markdown-Decisions) and [OpenInline FIM](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/tree/86f00b1089089f98441ad9105dd3a1475f1926dc). The public studies retain the authored scenarios, optimizer order and selection panel. OpenInline FIM contains 3,996 of the original 4,872 natural insertions, including 2,918 in its default configuration. R4-public replaces the other 876 insertions, regenerates 31 dependent intact cases and uses a new natural validation split. The results here describe the original mixtures. Compare new runs separately.

No identical training scenario had both missing and conflict variants. A third of conflict contrasts changed the record count. Agreeing duplicates appeared in 378 supported examples and zero unresolved examples. These are possible shortcuts. A useful next comparison would hold the stop budget fixed, use ordinary CE, vary authority independently of layout, and include missing, conflicting and agreeing records in the same scenario. Preserve independent evaluation material.

[R5](../../../models/markdown/v0.1.0-rc1-7b.md#training-and-reproducibility) subsequently changed subject and source cues. [R6–R8](../practice-and-rehearsal.md) tested selection, practice and rehearsal. These studies changed several variables, leaving the isolated effect of layout open.

## Aggregate evidence

- [Behavior](behavior.csv) gives raw panel counts and AUCs at 78 and 104. A selective stop requires both supported variants to avoid immediate EOS. Distinct successful briefs count at least one complete triple. The 120 simple diagnostics stay outside the supported denominator.
- [Paired effects](effects.csv) contains candidate minus baseline by seed, two-start means and 95% bounds. Rates use percentage points (`pp`), margins and AUC use native units. [Transfer](transfer.csv) covers regular (880 supported), evidence (192 supported, 96 triples), natural (592) and reuse (120 pairs).
- [Midpoint screens](screen.csv) include both prior controls and six seed-702 interventions. [Optimizer summaries](optimizer.csv) cover completed runs. A blank conditional choice means no eligible checkpoint.
- [Per-update aggregates](updates.csv) and [natural validation loss](loss.csv) include paused fits only through step 52. Early control logs omit auxiliary fields. Compare unweighted CE across objectives. A total objective includes the listed increments and changes definition across recipes. No individual prompts, answers, source IDs or evaluation keys are included.

---

[Documentation](../../../README.md) · [Research](../../README.md) · [Reproducibility](../../../reference/reproducibility.md)
