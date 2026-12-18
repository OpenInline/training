# Go G09 · Did extra practice help?

[Go models](../../models/go/README.md) · [G09-C recipe](../../training/recipes/go-g09.md) · [Earlier architecture comparison](adapter-architecture.md)

**The ordinary control became the 1.5B release.** Extra Go practice improved the smaller model against the published G08. At 7B, loss fell slightly at every checkpoint but the editor gains were too small to justify a new version. Both sizes kept the same rank, layer coverage, main data and update order as G08.

## What we changed

We tried to improve everyday edits without teaching the model to guess facts it could not know. Four 1.5B arms used a 40-update first stage followed by a fresh optimizer and the same 320-update main schedule. Each first stage had 2,500 examples and 25,358 supervised tokens. Main-stage target counts matched at each checkpoint.

| Arm | First stage | Specialist rows in main | Last evaluated step |
|---|---|---:|---:|
| C | Additional natural Go gaps | 0 | 320 |
| A | 2,000 authored cases and 500 natural gaps | 0 | 320 |
| B | Same parent as A | 1,000 | 160 |
| D | Same parent as A | 2,000 | 160 |

At step 160, D stopped correctly on 117 of 432 unresolved prompts. In 94 of those groups it also stopped on both answerable variants. Coverage fell to 1,344 of 1,568 supported cases, compared with 1,565 for G08. B also lost coverage. We stopped both arms. Without continued specialist practice, A ended with no correct unresolved stops and seven severe repetition flags. C ended with four, matching G08. Neither A nor C solved unsupported guessing.

## How we measured improvement

The OpenInline Quality Score (OQS v0.1) is a development measure on 2,096 disjoint Go cases. The score sums weighted success rates on a 0–100 scale.

| Component | Cases | Weight | Success |
|---|---:|---:|---|
| Functional | 107 | 35% | Stable across three attempts and verified correct |
| Natural | 405 | 25% | Visible insertion matched the source |
| Evidence | 864 | 15% | Exact answer, equally weighted before and after the cursor |
| Edits | 192 | 15% | Exact partial and suffix-aware edits, weighted equally |
| Abstention | 528 | 10% | Valid silence, equally weighted between 432 missing and 96 intact cases |

OQS-250 gives credit only for a correct final editor decision within 250 ms, keeping the same denominators. The functional timing uses the median of three attempts. Other cases use one attempt. Timeouts earn no credit. We used fused MLX 8-bit models, serial greedy inference on a Mac Studio with oMLX 0.8.5 and OpenInline 0.11.0. The panels are private. Compare scores within this suite only.

## Matched results

Each row compares main step 320 against G08 at the same initialization. Estimates use 10,000 paired cluster bootstrap draws. The second 1.5B control is an experimental G08 run, distinct from the published seed 1702.

| Size and seed | G08 OQS | G09-C OQS | Change and 95% interval | Functional /107 | Natural /405 |
|---|---:|---:|---:|---:|---:|
| 1.5B · 1702 | 45.35 | 47.51 | +2.16 [0.47, 4.00] | 47 → 51 | 242 → 246 |
| 1.5B · 702 | 46.87 | 47.81 | +0.94 [−0.79, 2.83] | 52 → 53 | 238 → 245 |
| 7B · 702 | 57.80 | 58.18 | +0.38 [−0.88, 1.73] | 65 → 66 | 274 → 275 |

At 1.5B, seed 1702 retained 849 of 1,503 intended characters across 15 scripted applications, up from 798 for G08. The seed-702 candidate retained 795. Seed 1702 also made fewer syntax errors than that candidate, though it increased errors from 51 to 53 against the published model. The two 1.5B releases scored 45.35 and 47.51 at 250 ms. At 50 ms the newer one lost 0.16 points. Simulated edits do not measure user acceptance.

At 7B, we required at least one point of improvement with a positive lower confidence bound for a clear development win. The best exploratory result, step 240, gained 0.63 [−0.74, 2.09] and lost 0.06 at 250 ms. The prespecified step 320 endpoint gained 0.37 at 250 ms. It fixed two severe repetitions but lost five retrieval cases and answered six fewer after-cursor facts correctly. G08 and C320 retained the same 1,027 scripted characters. We kept [7B v0.3.0](../../models/go/v0.3.0.md).

The first stage changes the examples, total compute, learning-rate schedule and optimizer history together. A second seed with a smaller gain and several checkpoint comparisons limit what we can infer about the cause.

## Fresh check

After selection we compared the 1.5B models on 480 additional prompts. We drew a natural gap and an intact counterpart from each of 192 owners outside the selected training and validation owners. The sources came from the same public collection. Sixteen new briefs supplied two evidence directions with two supported answers and one missing case each.

| Correct decisions | Base | G08 | G09-C |
|---|---:|---:|---:|
| Natural /192 | 58 | 84 | 85 |
| Intact stops /192 | 141 | 156 | 155 |
| Evidence before /32 | 24 | 28 | 28 |
| Evidence after /32 | 16 | 22 | 19 |
| Missing stops /32 | 3 | 3 | 2 |

The three new factual misses were numeric literals determined by later evidence. All correct G08 and G09-C answers here also arrived within 250 ms. Valid editor suppression can count as silence. These small diagnostics do not independently reproduce the OQS gain. For format-specific warnings and recall checks see [1.5B v0.4.0](../../models/go/v0.4.0.md).

---

[Documentation](../../README.md) · [Research](../README.md)
