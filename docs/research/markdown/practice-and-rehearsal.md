# Markdown R6–R8 · When should the editor fill a gap?

A project note lists two different limits for the same service. If the second entry is a signed correction, the editor should use it. If it is another unresolved claim, the editor should wait. Both documents contain two values. Teaching the model to stop whenever it sees a disagreement makes the first case worse.

**The largest improvement came from practicing related decisions before regular training and retaining some practice during the fit.** On the 7B model, changing what we rehearsed recovered many missed corrections. More cautious models still left useful formatting and writing suggestions blank. These are development results. [Markdown v0.2.0](../../models/markdown/v0.2.0.md) uses T78 and B104. The preceding release used [R5 at 1.5B](../../models/markdown/v0.1.0-rc1-1.5b.md) and [R5 at 7B](../../models/markdown/v0.1.0-rc1-7b.md).

## How to read the comparisons

The main panel uses 36 briefs with evidence before and after the cursor. There are 432 answerable questions and 144 with missing or conflicting information. Exact means the editor displayed the reference insertion. An unsupported offer is any visible suggestion on an unresolved question. A complete group requires two exact answers after changing a fact and two immediate end tokens when the fact is missing or disputed. An editor filter can hide a guess without the model stopping correctly.

We used greedy decoding, a 24-token cap and OpenInline 0.10.1 replay. Writing scores count suggestions an AI reviewer considered useful as written on 120 prompts. New alternatives were graded without model labels and identical suggestions on the same prompt kept their original grade. These counts do not measure user acceptance. We reused development panels to design subsequent studies. Related prompts, checkpoint selection and repeated inspection limit the conclusions.

## R6 selecting examples

Two 1.5B runs compared source-only selection with [teacher-assisted selection](../teacher-assisted-selection.md). Both kept the source answers, initialization, target lengths, number of stops and 104-update schedule fixed. Only 216 of 8,232 rows changed. At step 104 on CUDA BF16 the source-only model matched 198 answers and made 141 unsupported offers. Teacher selection gave 199 and 140. Neither passed any complete group. This small intervention gives little evidence for ranking examples by teacher agreement. It tells us little about distilling a teacher distribution or changing the task itself.

## R7 teaching and retaining the skill

We generated related lookup questions from fictional records. Several subjects share the same page. The same evidence can answer one question and leave another unresolved. A 192-update warm-up practiced these distinctions. We then kept the adapter weights, reset Adam and trained on a regular mixture of 8,232 Markdown requests in 104 updates. Rehearsal adds 16 practice requests per regular update.

| CUDA BF16 | Exact /432 | Supported offers /432 | Unsupported offers /144 ↓ | Complete groups /72 | Useful writing /120 |
|---|---:|---:|---:|---:|---:|
| 1.5B regular A | 210 | 424 | 136 | 0 | 89 |
| 1.5B more unresolved examples B | 171 | 364 | 115 | 0 | 83 |
| 1.5B shuffled practice only J | 246 | 379 | 9 | 28 | 10 |
| 1.5B practice then regular F | 276 | 416 | 104 | 3 | 91 |
| 1.5B practice then regular with rehearsal G | 276 | 392 | 57 | 11 | 88 |
| 7B regular Y | 317 | 420 | 130 | 2 | 94 |
| 7B practice then regular X | 370 | 420 | 74 | 12 | 101 |
| 7B practice then regular with rehearsal Z | 380 | 416 | 38 | 33 | 100 |

The specialist alone stayed silent on 103 of 120 writing prompts. Regular training restored writing but also restored many guesses. At 1.5B two initializations gave 66 and 62 extra correct answers from practice first. Rehearsal then removed a net 47 and 41 unsupported offers. It also reduced supported coverage. Adding penalties for first-token decision changes and stability in the regular fit gave 208 and 207 exact answers, close to A's 210.

At 7B we ran X after inspecting Z to separate the effects of warm-up and rehearsal. On a different set of 72 explicit corrections, X recovered 57 and Z recovered 39. Fourteen of the 18 net losses occurred when the decisive record came after the cursor. Practice adds training time and supervised positions. These comparisons cannot isolate the effect of example design from all effects of additional compute.

## R8 corrections and incomplete values

We changed eight of the 16 rehearsal examples in each update to include corrections, unresolved claims, partial values and answerable neighbors. Full rehearsal (A) preserved the previous set of supervised answers with their multiplicities within every update. Half rehearsal (B) used eight examples per update, reducing rehearsal supervision from 3,890 to 1,944 tokens including EOS. Both 7B fits started from the same warmed adapter. The 1.5B transfer (T) used the full schedule with its own warm-up. We did not run the half schedule at 1.5B.

| Serial MLX 8-bit base plus adapter | Exact /432 | Supported offers /432 | Unsupported offers /144 ↓ | Useful writing /120 | Correction after cursor /36 | Incomplete stops /72 |
|---|---:|---:|---:|---:|---:|---:|
| 1.5B R5 step 52 | 174 | 430 | 144 | 94 | — | — |
| 1.5B T78 | 271 | 384 | 67 | 90 | 27 | 28 |
| 7B R5 step 78 | 298 | 431 | 143 | 100 | 30 | 3 |
| 7B R7 Z104 | 380 | 415 | 38 | 100 | 10 | 24 |
| 7B A104 | 376 | 416 | 35 | 99 | 30 | 45 |
| 7B B104 | 376 | 419 | 47 | 104 | 26 | 40 |

The last two columns use a separate diagnostic. Dashes mark an unavailable matched MLX comparison. Compare rows within one size and backend. The MLX numbers can differ from CUDA BF16 even with identical adapter weights.

A104 met all seven exploratory targets. B104 missed the targets for unsupported offers and incomplete values but recovered five useful writing suggestions relative to A104, including three code fences. We advanced B104 for everyday editing and retained A104 for factual comparisons. At 1.5B we advanced T78. It suppressed 47 previously visible supported answers relative to R5, 12 of them correct. A higher exact count can coexist with less frequent assistance.

## A fresh check after selection

We added 72 natural passages, 132 fillable formatting tasks, 12 intact controls and 384 evidence requests from 24 fictional scenarios. These 600 requests were separate from checkpoint selection. The natural passages came from the public training pool with overlap checks. Source owners can recur. This is an additional development check. The held test remained sealed.

| CUDA BF16 base plus adapter | Useful writing /72 | Formatting exact /132 | Silent on formatting /132 | Supported exact /192 | Unsupported offers /192 ↓ |
|---|---:|---:|---:|---:|---:|
| 1.5B R5 | 37 | 73 | 14 | 133 | 192 |
| 1.5B T78 | 36 | 69 | 27 | 185 | 118 |
| 7B R5 | 46 | 90 | 11 | 144 | 187 |
| 7B B104 | 51 | 79 | 26 | 183 | 55 |

Both candidates recovered more facts and offered fewer unsupported insertions. Both left more formatting gaps empty. B104 completed six of 12 table separators versus 11 for R5. Allowing different source text with the same rendered markup still left B104 behind, 89 versus 99 visible matches out of 132. A small earlier fence advantage did not establish reliable formatting. Keep table structure, code fences, ordinary writing and factual decisions separate when judging improvements.

## What reached the editor?

To check whether the BF16 findings survived conversion, we replayed the same 600 requests through the Studio backends. These are paired observations of the same prompts. Each arrow compares R5 to R8 in the same format. The adapter rows use an unmodified MLX 8-bit base.

| Route | Useful writing /72 | Formatting exact /132 | Supported exact /192 | Unsupported offers /192 ↓ |
|---|---:|---:|---:|---:|
| 1.5B adapter | 36 → 36 | 75 → 68 | 131 → 185 | 192 → 119 |
| 1.5B MLX 8-bit | 35 → 35 | 75 → 69 | 133 → 184 | 192 → 120 |
| 1.5B MLX 4-bit | 26 → 27 | 70 → 63 | 120 → 173 | 190 → 115 |
| 1.5B GGUF Q8_0 | 35 → 34 | 92 → 84 | 133 → 186 | 192 → 120 |
| 1.5B GGUF Q4_K_M | 33 → 31 | 87 → 84 | 131 → 180 | 191 → 107 |
| 7B adapter | 46 → 50 | 90 → 80 | 144 → 184 | 187 → 54 |
| 7B MLX 8-bit | 46 → 50 | 91 → 81 | 145 → 185 | 188 → 57 |
| 7B MLX 4-bit | 43 → 46 | 94 → 85 | 147 → 181 | 188 → 76 |
| 7B GGUF Q8_0 | 46 → 49 | 107 → 99 | 147 → 183 | 188 → 57 |
| 7B GGUF Q4_K_M | 47 → 49 | 109 → 99 | 151 → 180 | 188 → 52 |

Every route improved on supported fields and reduced unsupported offers. Every route also lost exact formatting matches. The 1.5B results give little reason to expect better prose.

**One space changed the score.** The 7B GGUF Q8_0 build recovered 18 additional formatting references compared with 7B MLX 8-bit. On all 18 the generated token IDs matched. The MLX stream omitted a leading space, affecting 12 nested lists among other examples. On a nested bullet, both produced IDs 262, 353 and 151643. The full decode contained four spaces before the asterisk. The MLX stream supplied three.

We replayed the saved MLX streams, restoring one space only when decoding the complete token sequence confirmed it was missing. This raised R8 7B MLX 8-bit formatting from 81 to 99 and R5 from 91 to 108. The gap between releases remained. Across the 16 MLX configurations no displayed writing or evidence answer changed. This diagnostic uses access to token IDs. A text-only client cannot safely infer the missing space. Keep captured scores separate from this hypothetical replay and verify the serving runtime before changing any editor behavior.

## Reconstructing the data

The [Markdown Practice release](../../training/recipes/markdown-r8.md) contains 22,504 distinct fictional training requests. The regular mix combines 3,240 structured cases with 4,872 natural gaps and 120 intact views. Of the 1,664 full rehearsal slots, 832 reuse earlier practice rows. Concatenating unique rows would lose both order and repetitions.

| Stage | Unique fictional rows introduced | Presentations at T78 | Presentations at B104 |
|---|---:|---:|---:|
| Shuffled lookup practice | 18,432 | 18,432 | 18,432 |
| Regular, including gaps and intact views | 3,240 | 6,174 | 8,232 |
| Rehearsal | 832 | 1,248 | 832 |
| Total | 22,504 | 25,854 | 27,496 |

In the [public arrays](../../training/recipes/markdown-r8.md), J supplies both warm-ups. The 7B run called its warm-up W. The 1.5B T run uses the A schedule. T78 means the first 78 regular updates after 192 warm-up updates. B104 uses all 104 regular updates. The two checkpoints saw 92,000 and 105,886 supervised tokens respectively. Both used seed 702. The pinned Qwen2.5-Coder Base revisions were [1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B/tree/df3ce67c0e24480f20468b6ef2894622d69eb73b) and [7B](https://huggingface.co/Qwen/Qwen2.5-Coder-7B/tree/0396a76181e127dfc13e5c5ec48a8cee09938b02). Training used frozen BF16 weights, FP32 factors, rank 16 and alpha 32 on attention and MLP projections across 28 blocks. Sum the masked cross-entropy over answers and terminal EOS, then divide by the supervised positions in the entire optimizer update. Regular microbatches contain two examples and practice batches contain eight.

Two local rebuilds and a fresh download of Markdown Practice reproduced the ordered inputs byte for byte, including the 1,248 validation requests. The MIT package covers OpenInline's authored examples, manifests and reconstruction script. It references [OpenInline FIM](../../datasets/openinline-fim.md) and [Markdown Decisions](../../training/recipes/markdown-r4.md) separately. Natural text keeps its upstream terms. Teacher completions and evaluation answers are excluded from the training examples. The existing R4-public commands reproduce a different schedule. Rebuilding input arrays alone does not reproduce the weights.

---

[Documentation](../../README.md) · [Research](../README.md) · [Reproducibility](../../reference/reproducibility.md)
