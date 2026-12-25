# Can the model tell an empty call from a missing argument?

[Capacity study](README.md) · [Go50](go50.md) · [How to read the data](methods.md)

Consider two fictional files with the cursor at the vertical bar.

```go
func flush() {}
func closeLog() { flush(|) }
```

```go
func flush(buf []byte) {}
func closeLog(buf []byte) { flush(|) }
```

A model that always inserts something will break the first call. A model that always stops cannot supply `buf` in the second. The immediate tokens around both cursors are identical.

The **128 natural pairs** each require the exact argument at a real gap, silence inside an intact empty call and silence at the two controls after restoring the argument. The **512 empty calls** measure just the first stop on a separate derived panel. The **384 declaration groups** require four correct actions as the relationship between two names and their signatures changes. These are development tests.

## Go100 · Change the examples, then change their order

Each continuation restarted at step 27,776 of Go100 R1 at 0.00060. We retained 6,016 updates, the first 64 unchanged, and the final 1,024-step cooldown. We scored the endpoint at 33,792.

| Model | Complete / 1,536 | Natural pairs / 128 | Empty stops / 512 | Declaration groups / 384 | Long answers / 624 |
|---|---:|---:|---:|---:|---:|
| R1 | 957 | 0 | 11 | 0 | 262 |
| R2-A | 954 | 76 | 168 | 8 | 267 |
| R2-B Calls | 964 | 79 | 219 | 11 | 270 |
| R2-C | 936 | 85 | 246 | 27 | 257 |
| R3 | 949 | 89 | 229 | 1 | 267 |

**R2-A.** We replaced 512 infills with 256 natural direct-call pairs. Each pair matched the adjacent tokens and packed prompt lengths. In the full responsive editor window, however, the stop prompt was shorter in 179 pairs and longer in 75. A separate diagnostic found that the final model solved 166 of 576 compact signature swaps but zero of 576 spaced swaps. It relied heavily on familiar spelling.

**R2-B.** We used 128 natural pairs and 128 authored pairs, including methods, competing declarations and formatting changes. The matched natural and authored subsets each contained 64 direct and 64 method pairs. A literal empty-parentheses lookup got 254/256 natural training actions right but only 150/256 authored actions. A receiver-aware pattern still solved every authored call. On the separate development panel, B recovered 14 of the 15 header sites A lost by count relative to R1. The seven-site broad gain over R1 fell short of 31.

**Cooldown check.** On the same 768 two-state swaps, B stopped on both sides of 760 swaps at step 31,616 and only three at 31,872. Both steps were still at the peak rate. Lowering the rate cannot explain the onset of the swings.

**R2-C.** Reordering B preserved the exact sequence collection, per-update lengths, answer counts and padded batch sizes. In every aligned 64-, 128- and 256-update block, the numbers of call insertions and stops matched. The largest difference in a sliding 256-step window fell from 12 to three. But the longest stretch with neither action rose from 84 to 92 updates, and cooldown call-insertion labels fell from 157 to 147. C solved 16 method groups vs zero for B, yet lost 28 broad sites. Timing and effective exposure changed together.

**R3.** We kept B’s calls and replaced 20,000 expression and statement examples with cases containing a visible local binding and no verbatim answer in either view. Under the same checks 11,090 displaced examples had both properties plus a clean span. Replacements preserved the 5–16 pre-termination label budget including restored indentation. The prefix marker shifted in 19,761 rows. The answer mask stayed fixed. Local evidence does not establish that an entire package type-checks. R3 gained three statement sites and lost six expression sites relative to B. It gained ten natural pairs but lost ten declaration groups.

## Go250 · Repeat on two training systems

The original CUDA control and the full CUDA Calls run shared the step 27,776 parent. Studio restored the **R1 step 30,720** state for its own control, Calls and Combined. Cutting the existing Calls schedule there would have left 106 unpaired examples. We rematched 82 natural and 68 authored pairs, preserving the new common first 64 steps. Combined retained those 150 pairs and added 44 authored numeric pairs. Differences across systems include data placement, exposure length and backend.

| Endpoint | Complete / 1,536 | Transfer / 512 | External / 800 | Natural pairs / 128 | Empty stops / 512 | Trailing stops / 64 |
|---|---:|---:|---:|---:|---:|---:|
| R1 | 984 | 219 | 84 | 0 | 0 | 28 |
| CUDA Calls | 968 | 225 | 95 | 81 | 229 | 10 |
| Studio control | 955 | 219 | 95 | 0 | 0 | 17 |
| Studio Calls | 962 | 221 | 89 | 81 | 219 | 43 |
| Studio Combined | 970 | 220 | 93 | 78 | 169 | 56 |
| R1 + Studio control average | 986 | 224 | 88 | 0 | 0 | 21 |
| R1 + Studio Calls average | 988 | 226 | 92 | 28 | 50 | 26 |

The last two rows average corresponding parameters 50/50 without training. The best main count improved on R1 by four sites (−0.60 to +1.14 percentage points). Only three pairs passed both the natural task and all six formatting and parameter controls with that model.

### What repeated?

Both Calls models gained **81 natural pairs** over their own controls. They shared 74 successes. Each solved seven that the other missed. Their paired difference was zero with a 95% interval from −5.47 to +5.47 points. The [six-control check](robustness.csv) reduces those 81 to 21 for CUDA and 23 for Studio when the same pair must also pass every control. Of the 81 Studio successes, 44 also passed at both 31,744 and 32,768. The Studio pair counts at those checkpoints were 74 and 50.

The direct and method contrasts differed. CUDA Calls solved 25 of 192 direct groups and 17 of 192 method groups. Studio Calls solved 38 and zero. None of the endpoints solved a complete group on the 96 harder receiver contrasts. The [contrast table](contrasts.csv) separates these tests.

### Where did CUDA Calls lose ground?

At 30,720 the 5090 model led R1 on the main panel, 831 to 795. By 33,792 it had gained 47 sites and lost 63 against R1 (−1.04 percentage points, 95% interval −2.24 to +0.20). Gap-only transitions accounted for 14 net losses. It trailed on headers 194 to 201. Studio Calls gained 56 and lost 49 against its control. CUDA Calls led Studio Calls by six sites (−0.92 to +1.72 points). None of these comparisons establishes a broad improvement.

CUDA Calls got 52/80 arguments exactly right but started only 67/80 correctly against a minimum of 68. It gained 11 external sites over R1 (−0.12 to +2.89 points). Infill bits per byte rose 1.62%. On a separate 7,104-request grouped panel it hit the 128-token cap and missed the deadline 61 times vs six for R1. Removing the deadline alone changed neither main score.

## Why numeric examples need their own controls

CUDA Calls improved required digit endings from 4 to 18 of 128 against R1 but reduced correct stops on intact numbers from 551 to 509 of 597. Studio Combined improved trailing stops over Studio Calls, yet solved no complete four-way numeric group. A pure change in how often a model inserts can help one side and hurt the other.

In a separate first-token diagnostic on the training examples, Studio Calls chose the right two actions on 81 of its 82 assigned natural pairs and just three of 68 authored pairs. Combined got both actions right on zero of the 44 assigned numeric pairs. It chose an insertion at 20 gaps and stopped on 24 intact controls, but these successes occurred on different pairs.

The first natural training search verified 67 of a planned 128 numeric pairs. A rule copying the only compatible visible bracketed number solved all 134 original prompts. Resolving more standard-library types later invalidated four fixed pairs. Rematching yielded 66, or 67 with later inventory. Adding competing values prevented unique copying in the authored tests, but a text lookup from a receiver to its type and field still solved the training cases. Likewise, 301 cross-file call pairs in a separate feasibility test were all solvable by looking up the nearest matching signature.

Future comparisons should keep both plausible alternatives visible, check the effect of swapping only the relevant evidence and test simple lookup rules before fitting. The present results show useful stopping behavior. They leave semantic generalization unresolved.
