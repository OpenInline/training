# What improved inline completion?

[Research by question](README.md) · [Experiment registry](experiments.md) · [Public reproduction](../reference/reproducibility.md)

These development comparisons include Qwen2.5-Coder Base adapters and Go models trained from scratch. They help choose an experiment or a build. They do not estimate how often a developer accepts a suggestion. The [chart data](figures/comparisons.csv) includes denominators and a source for every row.

For a practical comparison of architecture, ordinary warm-ups and specialist practice, see [what to try in the next fit](lessons.md).

## Go · Do more correct fills make a better editor?

[Training from scratch](go/scratch/README.md) gave us a way to measure the effect of model size at a fixed data budget. Going from 49M to 100M parameters gained 63 complete sites out of 1,536. Moving to 247M gained 27 more, with an interval that included zero. Each site also required the model to leave two intact cursors alone.

The strongest change on [natural call pairs](go/scratch/calls.md) came from changing the examples. Two Go250 continuations each solved 81 of 128 pairs against zero for both controls. Neither produced a clear overall gain. The adapter results below use a different benchmark.

## Go · Where should the adapter spend its parameters?

![Exact matches out of 1,536 natural Go edits. Base, G06, G07 and G08 scored 454, 538, 574 and 617 at 1.5B and 594, 665, 710 and 732 at 7B.](figures/go-releases.svg)

The [G07 comparison](../models/go/v0.2.0.md#validation-after-selection) changed the data mix. [G08](../models/go/v0.3.0.md#adapter-comparison) kept that mix and update order but changed adapter coverage. The figure joins the two comparisons on the same 1,536 natural edits. It uses the released checkpoints, including 7B G07 at 240 and G08 at 320. This panel had already informed research by G08.

**Try depth before increasing rank.** At 1.5B, adapting attention throughout the model improved exact matches by 1.79 percentage points on average across two initializations. Adding the MLP projections brought the total gain to 2.47 points over the same control. The extra gain beyond depth alone was uncertain. Doubling rank on the shallow adapter yielded a net gain of seven exact matches at one seed. [Architecture and paired uncertainty](go/adapter-architecture.md#15b-at-step-320)

**Extra practice helped most at 1.5B.** On a different, weighted development suite, [G09-C](go/ordinary-practice.md) gained 2.16 points at the released initialization. The gain was smaller at a second initialization and at 7B. The chart above ends at G08 because the new evaluation used different cases and fused weights.

**Retest each deployment.** Both 7B 4-bit builds lost matches on the smaller mixed panel even as the separate adapter improved on natural edits. The mixed panel puts more weight on identifiers and factual lookups. [Matched 4-bit results](../models/go/v0.3.0.md#comparing-4-bit-models-with-the-base)

## Markdown · Can the model answer without guessing?

![On the 7B Markdown panel, supported exact increased from 144 to 184, unsupported offers fell from 187 to 54, and formatting exact fell from 90 to 80.](figures/markdown-evidence.svg)

**Practice the decision and keep revisiting it.** In the [7B R7 comparison](markdown/practice-and-rehearsal.md#r7-teaching-and-retaining-the-skill), regular training alone produced 130 unsupported offers out of 144. A lookup warm-up reduced that to 74. Rehearsal reduced it to 38 but hurt some corrections. Practice also adds compute. The [R8 release comparison](../models/markdown/v0.2.0.md#what-changed) above used a different panel and different rehearsal content. Its writing scores are blinded AI judgments.

**Measure false silence separately.** Changing which cases received stop targets in [R4](markdown/r4/README.md) improved some matched decisions while suppressing supported suggestions. [Output replay](markdown/practice-and-rehearsal.md#what-reached-the-editor) also found cases where identical tokens led to different visible spacing. First-token EOS, empty visible output and exact text answer different questions.

## Java · Can better syntax hide a factual regression?

![Java J4-B improved source matching and reduced parse errors in both sizes. On 144 evidence questions it fell from 39 to 23 matches at 1.5B and from 84 to 76 at 7B.](figures/java-boundaries.svg)

**Check both sides of a boundary.** Stopping after `null` can prevent an extra condition or cut a required one short. Pair terminal and continuing cases. Score the whole insertion and inspect changed operands. The [Java studies](java/completion-boundaries.md) show why parse checks alone miss these errors. [Release details](../models/java/v0.1.0.md)

On a separate development suite, the [1.5B J5 model](java/evidence-practice.md) matched 126 of 432 answers with evidence after the cursor, up from 68 with J4-B. It stopped just 15 times on 432 missing-information cases. Evaluate both the changed answer and the decision to stop.

## Python and Rust · Does the model know which value applies?

On Python, the model often repeated the revised value but missed the instruction to invert a Boolean. On Rust, added practice improved factual matches by 94 and 84 across two seeds. Both runs lost 16 correct explicit overrides. A model that learns the common fallback can look better on average while missing a less frequent instruction that changes the answer.

[Python and Rust comparisons](python-and-rust.md) · [Rust release qualification](../models/rust/v0.1.0.md#fresh-qualification)

## TypeScript · Does the improvement carry over to JavaScript?

Both sizes passed 14 more plain JavaScript functions out of 120. But when a fact appeared after the cursor, the 7B model recovered only 69 of 288 plain JavaScript answers, down from 117 for base. Separate those cases from JSX and ordinary source completions before deciding where to use the adapter.

[JavaScript and JSX transfer](../models/typescript/v0.1.0.md#javascript-and-jsx) · [Why TS2 shipped at step 80](../models/typescript/v0.1.0.md#why-step-80)

## Which shortcuts did we test?

| Question | Observation | What remains open |
|---|---|---|
| Can we select the minimum loss? | [G07 7B](../training/recipes/go-g07.md#explicit-training-and-midpoint-review) lost seven exact matches on the selection screen while loss continued to fall. | Which behavior to prioritize depends on the task. |
| Can a teacher pick better examples? | [R6](markdown/practice-and-rehearsal.md#r6-selecting-examples) changed 216 rows and gained one correct answer at the fixed endpoint. | A larger intervention could behave differently. [Mining coverage](teacher-assisted-selection.md) measures a different outcome. |
| Does teacher-token distillation help? | At one seed the [Go comparison](go/adapter-architecture.md#token-distillation) added three matches for the control and lost two for the wider adapter. | This tests one teacher and loss mixture. |

For additional evidence see [R4 loss and stopping](markdown/r4/README.md#loss-and-stopping-decisions), [training time and memory](../getting-started/hardware.md) and [G06 latency by deadline](go/deployment.md).

---

[Documentation](../README.md) · [Research](README.md) · [Reproducibility](../reference/reproducibility.md)
