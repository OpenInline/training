# Finding useful training examples with source checks

A teacher can help us find examples where a small model fails. The source still determines what belongs at the cursor. In a 500-prompt Markdown study, two teachers together verified 455 cases, including 195 of the 210 that our R5 1.5B adapter missed. A later [matched training comparison](markdown/practice-and-rehearsal.md#r6-selecting-examples) tested the selection rule on a larger pool. The two adapters finished one correct field answer apart.

[How we design related examples](markdown/dataset-design.md) · [What counts as a stop](markdown/abstention.md) · [Java boundary study](java/completion-boundaries.md)

## Start with a question that can change the answer

Consider this illustrative document. The cursor is in the second line.

```text
[1] Use the signed count for Cedar. Ignore estimates.
[2] We packed ⟦CURSOR⟧ boxes.
[3] Cedar, estimate: 12
[4] Cedar, signed: 18
[5] Birch, signed: 11
```

| Change to the document | Expected behavior | Applicable data lines |
|---|---|---|
| None | Insert `18` | 4 |
| Change Cedar's signed count to 21 | Insert `21` | 4 |
| Remove Cedar's signed count | Stop immediately | None |
| Add a sixth line with a different signed count for Cedar | Stop immediately | 4 and 6 |
| Put `18` immediately after the cursor | Leave the finished sentence alone | None required |

A teacher that always returns the first number fails even when it occasionally gets the right answer. A teacher that always stops fails both supported variants. These cases also explain why banning every repeated string is too blunt. Retrieving `18` from a signed record is useful. Repeating `18` when the sentence already contains it is an error.

## Keep the teacher and student tasks separate

1. **Select training sources first.** Keep related files, owners and variants together. Pin the source, credit, cursor position and transformation. Use evaluation data only to exclude overlap. The [public FIM collection](../datasets/openinline-fim.md) and [Markdown Decisions](https://huggingface.co/datasets/OpenInline/Markdown-Decisions) provide different kinds of material.
2. **Freeze the reference before inference.** For a factual gap, resolve the subject, governing source and any required transformation. Distinguish missing records, conflicting records and an intact cursor. For code, recover the exact span from the original file and verify what the editor displays.
3. **Ask the teacher without disclosing the label.** For the Markdown study, chat models saw numbered text and a cursor. They returned a decision, an insertion and applicable evidence lines. The student used the native fill-in-the-middle prompt. Its training target is the insertion followed by EOS, or immediate EOS for a stop. It never has to print a citation or a rationale.
4. **Check a whole response.** Count a Markdown answer only if it parses, gives the right decision and exact insertion, and cites the exact set of data rows. A length cutoff is a failure. If one teacher gets the text and a different one gets the citations, the case still fails unless one response passes every check.
5. **Review the siblings.** Keep the source label. Track which cases the student already handled, which mistakes a teacher resolved and which errors would be introduced by copying a teacher. Keep all variants of a brief in the same split, even when a teacher only verifies some.

## What two teachers recovered

We selected 500 training-side prompts from 50 fictional briefs. Four briefs occurred in two cursor placements. Of 54 placements, 22 deliberately targeted cases where R5 answered the supported variants and recognized intact text but guessed on both missing and conflicting evidence. The other 32 covered comparison cases, permissions and trends. These counts describe a deliberately selected pool.

| Source-verified outcome | Inkling 2 Mini | Qwen4 on Studio | Either teacher |
|---|---:|---:|---:|
| Supported /338 | 270 | 276 | 308 |
| Missing /54 | 46 | 49 | 50 |
| Conflicting /54 | 49 | 52 | 53 |
| Intact /54 | 44 | 20 | 44 |
| All prompts /500 | 409 | 397 | 455 |
| R5 misses recovered /210 | 177 | 186 | 195 |
| Both facts and both unresolved variants /54 | 34 | 36 | 44 |
| Every variant at one placement /54 | 25 | 10 | 36 |
| Every placement of a brief /50 | 23 | 9 | 34 |
| Prompts inside complete briefs | 220 | 74 | 336 |

Both verified 351 prompts. Inkling alone verified 58 and Qwen4 alone verified 46. The second teacher added 11 complete briefs to Inkling's 23. Two were complete under Qwen4 alone. Nine needed different teachers for different prompts. A paired bootstrap over 50 briefs within source strata gave a 95% interval of +5.3 to +13.8 percentage points for the 9.2-point coverage gain over Inkling. Related prompts are not independent trials.

**The reference can be wrong or underspecified.** In four trend cases, both models got the direction right and cited two lines. One line contained the baseline and the instructions. The rubric accepted only the current value. We retained the original scores and flagged the mixed-purpose line for review. When authoring new examples, put the instruction and the two measurements on separate lines.

## Speed and coverage are different decisions

We also ran Qwen4 on a second deployment. All three runs used the same 500 source prompts. Both Qwen4 deployments used greedy generation, DFlash2 and a 512-token thinking budget with 608 total output tokens. Inkling used low reasoning effort and a 2,048-token total limit.

| Deployment | Concurrent requests | Seconds | Verified /500 | Verified per minute | Complete briefs /50 |
|---|---:|---:|---:|---:|---:|
| Qwen4-35B-A3B, NInfer on RTX 5090 | 4 | 134 | 375 | 168.5 | 5 |
| Qwen4-35B-A3B, oQ8e on Mac Studio | 16 | 393 | 397 | 60.5 | 9 |
| Inkling 2 Mini, Q8_0 on RTX 5090 | 1 | 1,665 | 409 | 14.7 | 23 |

Times exclude loading and transfer between machines. The first two use warm wall time. The last sums serial model calls. Quantization, batching, generated lengths and runtime differ. We selected four concurrent NInfer requests after a 20-case pilot. Eight were faster but verified fewer answers. The [hardware guide](../getting-started/hardware.md) describes how student training and inference differ.

Combining either Qwen4 deployment with Inkling covered 455 cases. The two pairs disagreed on 22 cases. Combining all three covered 466 cases and 36 whole briefs. Of the 11 additional cases, just two were R5 misses, and those already had a correct decision and insertion from another teacher. The extra value was in the citations. Before paying for another pass, count how many **new student mistakes** it could resolve.

## Larger Markdown selection study

The 500-case pilot is part of a larger training pool. We reused those predictions and scored another 3,580 structured cases with the same NInfer configuration. Across 260 briefs, the teacher verified 2,815 of 4,080 responses. Looking at each decision separately exposes a selection risk.

| Required response | Verified with evidence | What the check protects |
|---|---:|---|
| Supported insertion | 1,958 / 2,760 | Exact text grounded in the right records |
| Missing information | 353 / 440 | No invented answer when evidence is absent |
| Conflicting information | 398 / 440 | No arbitrary choice between equal authorities |
| Intact text | 106 / 440 | No duplicate insertion where the answer already exists |

The existing 1.5B R5 adapter stopped immediately on 433 of the 440 intact prompts. A chat teacher must also classify the case and return the requested structure. These tasks have different scoring rules. Replacing the student's intact examples with whatever the teacher handled would discard many useful controls.

For a data-only comparison, we prepared two 8,232-row mixtures. Both retain the natural writing, intact prompts and stop quotas from R5. Each uses 54 families of eight matched views from the same eligible pool. The control draws families under source and length constraints without seeing outcomes. The other arm prioritizes complete teacher verification of both changed facts and both unresolved decisions. Neither uses model-written targets.

The teacher verified all four core decisions for 31 of 54 control families and 44 of 54 selected families. This is expected from the selection rule. Only 216 training positions differ, and every paired position has the same number of supervised tokens. In [R6](markdown/practice-and-rehearsal.md#r6-selecting-examples) that improvement in teacher coverage yielded only one additional exact field answer out of 432 at the final update.

### A second teacher for unresolved cases

The archived pilots covered 2,908 of 4,080 prompts and 43 whole briefs when we counted a prompt if at least one complete teacher response passed. We sent 146 outstanding prompts to Inkling, prioritizing missing siblings in otherwise complete sets. This recovered 78 additional responses, including 51 the earlier R5 student missed. The combined archive covered 2,986 prompts and 71 whole briefs. Because we selected these difficult cases after seeing earlier answers, 78/146 is a recovery count on this queue. It is unsuitable for ranking the teachers. These extra responses stay outside the first matched student comparison.

## What changed on natural prose?

We asked the same Qwen4 deployment to complete 11,173 natural writing gaps using only the document context. Exact source wording appeared in 81 answers. Another 480 reproduced a shorter prefix at a word boundary. In 6,808 cases the teacher explicitly reported uncertainty. Multiple continuations can be useful, so a literal match confirms only that one reference wording was recovered. It cannot measure how many suggestions a user would accept.

A narrower task was more productive. With part of a word typed and the following context visible, the teacher supplied the exact one- or two-token ending in 515 of 743 cases. We also moved the answer into the suffix to test the same cursor with the word complete. The teacher recognized 620 intact controls, passed both views on 443 pairs and repeated visible suffix text on 64 controls. Some short gaps came from narrowing an earlier training span. They are training candidates, even when the prompt itself is new.

Keep these paired examples separate from the first factual selection study. Literal agreement concentrates on predictable edits and can alter the writing mix. A future comparison should preserve the balance of notes, reports and project documentation and check both short insertions and unnecessary offers.

## Publishing selected examples

Separate the source license, the model used to select an example and the artifact being distributed. Record the revision and terms of the teacher and any draft model before mining. Hosted inference may introduce additional output or training restrictions. Revisit those terms if the method begins using generated answers, traces or logits.

For reproducibility, a recipe can pin source IDs, offsets, transformations, selection order and checksums. That lets someone reconstruct the chosen examples without running the teacher. Preserve applicable project notices, change statements, database attribution and removal handling from the [FIM collection](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/blob/main/LICENSE.md). Keep the [Markdown Decisions license](https://huggingface.co/datasets/OpenInline/Markdown-Decisions/blob/main/LICENSE) with its authoring materials. The licenses of the training code and adapters apply to their respective artifacts. They confer no additional rights to third-party excerpts.

## How to test whether mining improves training

An experiment should compare a mined selection with a matched source-only selection from the same eligible pool. Preserve the base revision, adapter, training budget, prompt and target lengths, stop allocation, initialization and schedule. Record any mismatch. Where possible, match the source, operation, domain and evidence position within each replacement. Keep good answers as controls. A selection consisting mostly of mistakes can teach the model to stop everywhere.

Freeze the comparison before fitting. On separate prompts, measure supported insertions, false silence, missing and conflicting stops, intact decisions, suffix duplication and correct responses to changed facts. Report both raw model output and editor-visible behavior. For prose, use blinded review by domain and allow useful alternative wording. Evaluate on fresh source groups before making a release claim. See the [evaluation protocol](../evaluation/checkpoint-selection.md).

R6 changed just 216 training rows. This limits what we learned about more aggressive selection. R7 and R8 instead taught the student to answer different questions about the same fictional records. The [Go study](go/adapter-architecture.md#token-distillation) used a teacher distribution directly in the loss. These experiments test three different interventions. We report aggregate results and keep the raw teacher responses private.

---

[Documentation](../README.md) · [Research](README.md) · [Reproducibility](../reference/reproducibility.md)
