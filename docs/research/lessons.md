# What to try in the next LoRA fit

[Research index](README.md) · [Experiment registry](experiments.md) · [Scoring rules](../evaluation/oqs.md)

A model completes a limit correctly when the file says `30`. Now change the limit to `45`. Then remove the decision entirely. Those three requests distinguish a model that follows the file from one that always supplies a plausible value. They also expose a model that learned to stay silent on every difficult prompt.

Across Go, Java and Markdown, the most useful control depended on the failure. The comparisons below use different panels. Read each change **within its own experiment**.

## When the adapter misses useful context

**Try adapting more layers before increasing rank.** In the 1.5B Go G08 study, extending attention updates from the last 12 blocks to all 28 added 29 and 26 exact matches on 1,536 natural edits at two initializations. Adding feed-forward projections gained another 10 and 11. Doubling rank on the shallow model gained seven at the one initialization tested. The additional benefit of feed-forward updates over depth alone was uncertain. [Architecture comparison](go/adapter-architecture.md#15b-at-step-320)

**Then hold the architecture fixed and change the examples.** At 1.5B, the wide Java adapter still missed facts after the cursor. Replacing 2,100 of 20,000 examples with exercises improved [OQS](../evaluation/oqs.md) at all four saves under two initializations. The gains at step 320 were 2.89 and 2.42 points over the matched wide controls. The two seed-702 validation losses were only 0.00005 apart.

![Java supplied facts improved from 153 to 273 at 1.5B and 394 to 565 at 7B out of 864. Stops when information was missing improved from 7 to 15 and 4 to 10 out of 432.](figures/java-evidence.svg)

The chart compares [released Java models](../models/java/README.md), which changed both architecture and training data. It cannot isolate the effect of the exercises. At 7B, the new model answered both changed variants correctly in 225 groups. Only two of those groups also had a correct stop. [Chart counts and score components](figures/java-evidence.csv)

## When a specialist loses a useful behavior

A warm-up teaches a skill before ordinary training. Rehearsal keeps some of those exercises in the later updates. In the [Markdown R7 study](markdown/practice-and-rehearsal.md#r7-teaching-and-retaining-the-skill), the 7B runs illustrate why both the specialist task and everyday writing matter.

| 7B schedule | Exact /432 | Supported offers /432 | Unsupported offers /144 ↓ | Useful writing /120 |
|---|---:|---:|---:|---:|
| Regular training | 317 | 420 | 130 | 94 |
| Practice, then regular training | 370 | 420 | 74 | 101 |
| Practice, then regular training with rehearsal | 380 | 416 | 38 | 100 |

Practice added compute. Rehearsal reduced unsupported offers by another 36 but also withheld four more supported offers. The effects depend on what the model rehearses. At 1.5B, the specialist alone stayed silent on 103 of 120 writing prompts.

For Go, an ordinary-data warm-up was more promising. One specialist variant stopped correctly on 117 of 432 missing cases at the midpoint, but on 94 of those it also suppressed both answerable variants. We stopped that arm. [Go schedule comparison](go/ordinary-practice.md#what-we-changed)

![At main step 320, G09-C gained 2.16 OQS points at 1.5B seed 1702, 0.94 at 1.5B seed 702 and 0.38 at 7B seed 702. Only the first interval excludes zero.](figures/go-practice.svg)

The [Go comparison](go/ordinary-practice.md#matched-results) includes additional examples, a learning-rate restart and a fresh optimizer. It measures that whole change. The 7B result did not justify replacing G08. [Chart data](figures/go-practice.csv)

## When the loss and the editor disagree

In [Markdown R5 at 1.5B](../getting-started/hardware.md#markdown-r5-at-two-model-sizes), validation loss fell from 2.120 to 2.092 between steps 52 and 104. Useful suggestions fell from 94 to 83 of 120. In Java J5 at 7B, loss also fell between 240 and 320 while after-cursor matches dropped from 236 to 222. The overall score difference was uncertain.

For the next experiment, decide in advance which measurements would change the decision.

1. Pick a specific failure and include variants where the correct behavior changes. Track correct insertions, wrong offers and false silence together.
2. Keep the same base, prompt rendering and serving route. Match update groups and supervised token counts where possible. If a warm-up adds compute, include an ordinary-data control.
3. Save a midpoint on the original schedule and retain the planned endpoint for comparisons. A shorter decay schedule answers a different question.
4. Repeat promising comparisons at another initialization. Keep related prompts together when estimating uncertainty. Recheck the [actual distribution formats](../evaluation/release-validation.md) before drawing conclusions about deployment.

These results come from development comparisons. They do not measure user acceptance, establish a universal best architecture or replace independent qualification.

---

[Documentation](../README.md) · [Research](README.md) · [Checkpoint selection](../evaluation/checkpoint-selection.md)
