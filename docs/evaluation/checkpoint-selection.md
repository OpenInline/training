# Checkpoint selection and uncertainty

[Metric definitions](metrics.md) · [Release validation](release-validation.md)

The detailed selectors below belong to R3 and R4. For later decisions, compare [G07 loss and editor matches](../training/recipes/go-g07.md#explicit-training-and-midpoint-review), [R8 writing and evidence](../research/markdown/practice-and-rehearsal.md#r8-corrections-and-incomplete-values) and [Java stopping and repetition](../research/java/completion-boundaries.md).

## Freeze the decision before replay

1. Record the base revision, tokenizer, input hashes, training seed, optimizer groups, checkpoint steps and scoring rules. Keep a fixed endpoint so a better selector cannot masquerade as a better fit.
2. Use natural validation loss to monitor language modeling. Use a separate **selection** panel to rank behavior. Include step zero. Freeze eligible steps and winners before confirmation. Keep confirmation and all previously consulted panels in development. Leave the held test sealed.
3. For R3 we used isolated serial MLX 8-bit inference, a common unadapted base, greedy decoding capped at 24 tokens and replay of original chunks through OpenInline 0.7.0. Pin prompt bytes, context policy, editor version, adapter identity and decoding per comparison. Capture the [first token and visible insertion](../research/markdown/abstention.md) separately. The [instrumented workflow](instrumented-inference.md) provides an offline example.
4. Keep every answer and stop from one brief together. Report denominators, both evidence directions, wrong offers and false silence. Verify one complete capture per request and checkpoint before scoring.

## Selection rules differ by study

**R3 A and B.** At steps 0, 23, 46, 69 and 92 require at least 123 visible offers on 144 supported selection prompts. Among eligible steps prioritize complete triples, all six states correct, both supported answers correct and exact answers minus false silence. Retain the original tie-breaks. If no step qualifies, disclose the failure and fall back to the base. Applying this rule to the earlier Mixed run is retrospective. Report the unrestricted choice and the fixed endpoint too.

**Original R4 selector.** Each placement has four scored supported variants, a simpler diagnostic, two intact cases and two unresolved cases. At steps 0, 26, 52, 78 and 104 require 408 visible offers on 480 scored supported prompts. Rank by exact insertions plus complete missing and conflict triples. Break ties by all four answers correct, complete intact pairs, intact stops, fewer false silences and then earlier step. Report failure if no checkpoint qualifies. Keep the unrestricted winner and step 104 visible regardless. The 120 simple diagnostics are outside the coverage denominator.

**R4 secondary selector.** On selection require 317 exact, 456 visible, 230 intact stops and natural CE at most 1.95. Rank eligible steps by weaker triple class, distinct successful briefs, total triples, weaker selective stop class, supported exact, four correct and earlier step. Report no choice when all fail. These exploratory floors are distinct from the original selector and the halfway review. The [two-start analysis](../research/markdown/r4/README.md) compares fixed endpoints at 104 and a sensitivity check at 78 using 20,000 resamples of 60 briefs. The former confirmation panel is historical development data.

## When the score and the checkpoint disagree

- **[Java J5](../models/java/README.md).** On 1.5B at step 240, initialization 702 led 1702 by 0.18 OQS points. But the lower bounds of their supported coverage changes versus the previous release were −3.27 and −2.47 percentage points, respectively. We chose 1702 because its interval stayed within the three-point tolerance. At 7B the final step had lower validation loss, but step 240 matched 236 of 432 suffix facts versus 222 at step 320.
- **[Go G09-C](../research/go/ordinary-practice.md#matched-results).** Keep the fixed endpoint visible. At 7B the best exploratory step gained 0.63 points over G08 and the planned endpoint gained 0.38. Both paired intervals included zero. We retained G08 even though the 1.5B candidate advanced.

Check [OQS safeguards](oqs.md#compare-two-builds) before choosing between checkpoints. The maximum on a reused panel is vulnerable to selection bias.

## Separate selection from evaluation

[Teacher coverage](../research/teacher-assisted-selection.md) counts training examples for which an independent source check succeeded. A gain in that count can come from using more teachers on the same prompts. Evaluate the fitted adapter on different source groups before attributing any benefit to mining. The [Java checkpoint comparison](../research/java/completion-boundaries.md) shows why syntax, early stops and repetition can change in different directions.

## Estimate uncertainty at the right level

In R3, selection and confirmation each used 36 different briefs × two sides × six states. For each of 3,000 paired bootstrap draws, sample 36 briefs with replacement. Retain both sides and every variant for both models, compute the difference in rates, then use the 2.5th and 97.5th percentiles across draws. Treating 432 requests as independent would ignore their shared wording. These exploratory intervals describe brief sampling. They cannot account for seed variation, repeated panel use or exposure in pretraining.

Show a second comparison on prompts where both models offered text. It helps distinguish more offers from more accurate answers, but changes the mix of prompts. For an equal-count diagnostic, rank observed offers by increasing EOS margin, splitting boundary ties fractionally. Never impute a completion for a stop.

For natural prose, sample across documentation, notes and reports. Blind reviewers to model identity and distinguish useful as written, useful with edits and incorrect. Track copying, unsupported claims, overwritten text and damaged suffixes separately. Exact reference matches and overlap flags are insufficient to establish preference.

[Public replay guide](benchmarks.md) · [R3 results](../research/markdown/completion-quality.md)

---

[Documentation](../README.md) · [Evaluation](README.md) · [Glossary](../reference/glossary.md)
