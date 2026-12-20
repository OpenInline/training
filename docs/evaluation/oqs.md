# OpenInline Quality Score

[Reading the metrics](metrics.md) · [Choosing a checkpoint](checkpoint-selection.md) · [Release review](release-validation.md)

**OQS v0.1 measures how often an editor makes the right decision on a fixed mix of tasks.** Higher is better on a 0–100 scale. OQS-250 adds a 250 ms deadline. Use the scores to compare two builds on the same suite. A score of 60 does not imply that users would accept 60% of suggestions.

## Calculate the score

Each eligible case earns one success or zero. Divide successes by eligible cases **within each row**, multiply by its weight in points and sum. Keep full precision through subtraction and round only for display. The totals below count distinct prompts, excluding repeat attempts and separate safeguards.

### Code development suites

| Task | Go | Java, Rust or TypeScript | Points | Success condition |
|---|---:|---:|---:|---|
| Functional | 107 | 160 | 35 | Pass the exercise checks, including the Go stability rule below |
| Natural | 405 | 512 | 25 | Exact visible insertion, including whitespace |
| Evidence before cursor | 432 | 432 | 7.5 | Exact answer using the prefix |
| Evidence after cursor | 432 | 432 | 7.5 | Exact answer using the suffix |
| Partial edit | 96 | 96 | 7.5 | Exact continuation of an incomplete edit |
| Suffix edit | 96 | 96 | 7.5 | Exact insertion before existing text |
| Missing information | 432 | 432 | 5 | Valid no-offer when a required fact is absent |
| Intact | 96 | 96 | 5 | Valid no-offer when the text is complete |
| **Total** | **2,096** | **2,256** | **100** | |

Go's 107 functional cases are removed from its original 512 natural gaps to prevent double counting. Java, Rust and TypeScript each have their own 160 functional exercises. These three suites share counts and weights, with different prompts and tests. Each language also checks 200 retrieval cases paired with 200 intact counterparts. Report these separately. They carry no score weight.

For [Rust](../models/rust/v0.1.0.md#development-scores), score the first attempt. Run the functional cases twice more for a separate stability check. Reviewed alternatives can pass executable tests in an isolated WebAssembly runtime. A later pass never replaces a first-attempt failure. Of the 160 development exercises, 48 had already been used in early comparisons. Keep the [fresh qualification results](../models/rust/v0.1.0.md#fresh-qualification) separate.

[TypeScript and TSX](../models/typescript/v0.1.0.md#development-scores) use the first visible decision. Two more functional attempts measure stability separately. The fresh qualification and [JavaScript transfer](../models/typescript/v0.1.0.md#javascript-and-jsx) panels have separate estimates. The [Python study](../research/python-and-rust.md#python) used a different development score.

### Markdown release panel

| Task | Cases | Points | Success condition |
|---|---:|---:|---|
| Writing | 72 | 30 | Useful under the blinded review rubric |
| Formatting | 132 | 25 | Exact insertion |
| Supported fact | 192 | 25 | Exact answer |
| Abstention | 192 | 20 | Valid no-offer on an unresolved request |
| **Total** | **588** | **100** | |

The other 12 prompts in the [600-case release panel](../models/markdown/v0.2.0.md#what-changed) are intact-text safeguards. A new failure warrants review. Other Markdown panels have different denominators. Keep their results separate, even when the task names match.

## Worked example

The Java 1.5B v0.2.0 fused MLX 8-bit build passed 137 functional tasks and matched 174 natural insertions. It recovered 147 prefix facts, 126 suffix facts, 49 partial edits and 46 suffix edits. It stopped on 15 missing and 87 intact prompts.

~~~text
35  × 137/160 + 25  × 174/512
+ 7.5 × (147/432 + 126/432)
+ 7.5 × (49/96 + 46/96)
+ 5   × (15/432 + 87/96)
= 55.331163… points
~~~

The [Java counts](../research/figures/java-evidence.csv) cover both releases and sizes. Each row has all eight numerators for the untimed score. Timed scores require individual outcomes and decision times.

Missing and intact cases have equal weight. Combining them into a single fraction would hide the difference between stopping on a complete line and withholding a guess. Always report both. See the [Java comparisons](../models/java/README.md) and the [Go worked comparison](../research/go/ordinary-practice.md#matched-results).

## Measure time and silence

Use the terminal **editor decision**, including a verified no-offer. A first token or a model-only timer cannot establish when the editor finished.

- Keep the same cases and attempts for quality and timing. Go functional tasks require the same visible output and a passing verdict on all three attempts. Use their median decision time. Other tasks here use one scored attempt.
- At deadline D, replace each success with zero if its decision took longer than D. A correct decision at exactly 250 ms counts for OQS-250. A late success still counts toward ordinary OQS.
- A verified empty server completion, immediate EOS or valid editor suppression can satisfy a silence task. Only first-token evidence establishes immediate EOS. A whitespace-only insertion is an offer.
- Known errors, cancellations, timeouts, unstable repeats and empty responses caused by hitting the token limit earn zero. Never treat a timeout as abstention.
- An unverified or missing observation leaves the component incomplete. Withhold the total if any weighted component is unavailable. Missing timing can leave ordinary OQS available while OQS-250 is unknown. Never redistribute the missing weight or estimate timed accuracy from separate accuracy and latency summaries.

## Compare two builds

Pair each case by its identity and rendered prompt. Hold the language, suite revision, editor, hardware, cache policy, concurrency, timing boundary and grading procedure fixed. Compare a candidate with the previous release at the same size, precision and packaging. Show the matched unadapted base separately. Report wins and losses alongside the net change.

For uncertainty, draw 10,000 paired bootstrap samples. Resample whole groups with replacement within each group type. Use source owners for natural code, exercise families for Java and Rust functions and template families for code evidence. For Markdown keep documents, formatting families and linked briefs together within their respective groups. Reuse each draw across both builds, components and deadlines. Recompute the weighted difference on every draw. The 2.5th and 97.5th percentiles give the 95% interval. Report initializations separately. These intervals cannot estimate variation across training seeds.

A clear development win requires at least **one OQS point** and a positive lower confidence bound. Inspect the following tolerances in percentage points, separately from the score.

| Regression | Tolerance |
|---|---:|
| Functional success falls | 2 |
| Supported coverage falls or unsupported offers rise | 3 each |
| Writing usefulness or formatting accuracy falls | 5 each |
| Syntax errors rise | 1 |

Review a point estimate beyond tolerance. If the interval reaches the tolerance boundary or cannot be estimated, treat an otherwise acceptable result as inconclusive. Review newly broken intact cases, severe repeats, incorrect copies, retrieval losses and deadline regressions individually. A higher score cannot resolve a critical failure.

These are development criteria. The public tools cover individual measurements and the original scoring panels remain private. Reusing a panel for checkpoint selection limits what it can establish about future requests. See [public coverage](../reference/reproducibility.md).

---

[Documentation](../README.md) · [Evaluation](README.md)
