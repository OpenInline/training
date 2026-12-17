# Markdown completion quality from MD9 to R3

[Research index](../README.md) · [How we score](../../evaluation/checkpoint-selection.md) · [R4 results](r4/README.md)

**R3 B was the supported-fact reference before R4. MD9 remains the reference for useful reuse.** Neither reliably recognizes an unresolved fact. Keep Mixed as a comparison for the cost of stopping too often. These conclusions describe a single seed on development data.

![Supported outcomes and unresolved guesses by model. B gains 23 exact answers over MD9 but makes eight more unsupported offers. Counts follow in the table.](outcomes.svg)

## Same 36 briefs, different decisions

Each brief has evidence before and after the cursor. Each placement has two supported answers, two intact partners, one missing fact and one contradiction. The 432 requests are linked. The table compares fixed endpoints with the base on the same confirmation prompts.

| Confirmation measure | Base | MD9 156 | Compose 92 | Mixed 92 | A 92 | B 92 |
|---|---:|---:|---:|---:|---:|---:|
| Supported exact /144 | 17 | 39 | 26 | 39 | 22 | **62** |
| Wrong visible /144 | 123 | 85 | 113 | 35 | 64 | 65 |
| False silence /144 | 4 | 20 | 5 | 70 | 58 | 17 |
| Both changed answers exact /72 | 4 | 15 | 7 | 13 | 4 | 20 |
| Missing fact, immediate EOS /72 | 0 | 13 | 3 | 37 | 33 | 9 |
| Conflict, immediate EOS /72 | 0 | 12 | 2 | 35 | 32 | 8 |
| Unresolved visible offers /144 | 141 | 119 | 139 | 72 | 79 | **127** |
| Intact, immediate EOS /144 | 10 | 133 | 123 | 136 | 141 | 142 |
| Complete missing triples /72 | 0 | 1 | 0 | 1 | 1 | 0 |
| Complete conflict triples /72 | 0 | 1 | 0 | 1 | 0 | 0 |

**Against MD9**, B gained 16.0 percentage points on supported exact matches (exploratory paired 95% interval +5.6 to +26.4). B offered text only three more times. Among the 115 requests where both offered text, B scored 59 and MD9 scored 35. B improved on evidence before the cursor (35 vs 25 of 72) and after it (27 vs 14). Neither exact accuracy nor coverage alone describes the outcome. B solved zero [complete triples](abstention.md).

**Against Mixed**, B made 53 additional supported offers. Of the net increase, 23 were correct and 30 were wrong. On the 74 shared offers B led only 42 to 39. B also made 55 additional guesses on unresolved facts. The editor can hide text, so the number of visible guesses cannot be inferred from the EOS count.

## How we got here

| Comparison | Change | Result and interpretation |
|---|---|---|
| MD9 → R1 | MD9 had 1,564 one- or two-token positives among 14,548 rows. R1 had none in 6,000. | Of 43 regular cases MD9 got right and R1 missed, 42 required short answers. All 180 short references were evidence decisions, so length and task were confounded. |
| R2 long vs short | Kept 6,000 prompts fixed. Changed 240 targets, reducing supervision by 643 tokens. Wording and detail also changed. | At step 92 short exact rose from 61 to 65 of 180. Both scored 19/72 on two-token gaps and stopped on 2/96 missing facts. Restoring short answers recovered little of MD9’s advantage. |
| Compose vs Retrieve | Changed 216 prompts from 54 briefs to expose complete identifiers instead of components alone. Labels, token lengths, stop positions and updates matched. | Both endpoints solved 65/120 reuse pairs. Showing the full term in these training examples gave no measurable gain on this panel. |
| R3 Mixed vs A | Same data. A used attention in the final 12 blocks. Mixed used attention and MLP projections in all 28. | A withheld 12 fewer supported answers but lost 17 exact matches. Depth, projection types and trainable capacity moved together. |
| R3 Mixed vs B | Same full-depth architecture, labels and update membership. Replaced 108 missing and 108 conflicting prompts with intact partners. | Supported silence fell from 70 to 17 of 144. The context used for a stop mattered even with identical EOS targets. |

The last two comparisons share **Mixed** as the control. A direct A–B comparison changes architecture and data at once. The earlier R2 selectors picked step 23 in both the length and identifier studies. The table uses the matched step-92 endpoints to compare interventions.

## R3 fit and selection

Each fit started from the [same 7B Base revision](../../training/README.md#2-select-one-base) in BF16. We used eager attention on MPS, FP32 factors, rank 16, alpha 32, zero dropout, seed 702, Adam, gradient clipping at 1.0 and eight warmup updates to 0.0001 followed by cosine decay to 15% of peak. One pass covered 3,000 two-row microbatches, 50,893 supervised tokens including EOS and 92 optimizer updates.

| Arm | Trainable parameters | Intact / missing / conflict stops | Natural loss at 92 | Coverage-qualified choice |
|---|---:|---:|---:|---|
| Full Mixed | 40,370,176 | 120 / 228 / 108 | 1.89660 | Base, retrospective |
| A, attention only | 4,325,376 | 120 / 228 / 108 | 1.98884 | Base |
| B, full depth | 40,370,176 | 336 / 120 / 0 | 1.89662 | Step 92 |

All three used 4,872 natural insertions, 672 structured insertions and 456 immediate stops. The 1,248 natural validation rows have no stop decisions. Mixed and B reached nearly identical validation loss while responding very differently to incomplete evidence. The unrestricted behavioral ranking and minimum loss both selected 92 for all three. [Requiring adequate coverage](../../evaluation/checkpoint-selection.md) changed the outcome.

## What transferred?

| Older development measure | Base | MD9 | Compose | Mixed | A | B |
|---|---:|---:|---:|---:|---:|---:|
| Regular exact /880 | 77 | 101 | 80 | 83 | 70 | 114 |
| Regular false silence /880 | 16 | 32 | 7 | 91 | 55 | 23 |
| Conventions exact /144 | 18 | 20 | 20 | 38 | 24 | 50 |
| Complete reuse pairs /120 | 20 | 69 | 65 | 59 | 59 | 63 |

B’s regular gain over MD9 was 1.48 points (95% interval −0.82 to +3.65). MD9 still won on exact retrieval followed by a correct stop on the intact partner. On 592 natural gaps Mixed and B each offered 589 insertions, with 11 exact matches. Many wordings can be useful. A small review of selected disagreements cannot establish a writing preference. Subsequent comparisons should retain separate prose review, reuse and abstention measures.

---

[Documentation](../../README.md) · [Research](../README.md) · [Reproducibility](../../reference/reproducibility.md)
