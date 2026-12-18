# Reading completion scores

[Evaluation workflows](README.md) · [Worked example](../research/markdown/abstention.md) · [Uncertainty](checkpoint-selection.md#estimate-uncertainty-at-the-right-level)

## Comparing whole builds

Use [OQS and OQS-250](oqs.md) for fixed, weighted suites. The guide gives the task denominators, a worked calculation, the deadline rule and paired uncertainty. Report the individual task counts as well. A natural-edit exact rate, a package replay total and an OQS score answer different questions.

## Answerable gaps

For an exact-match comparison, count each supported prompt once. **Exact visible matches + wrong visible insertions + false silences = supported prompts.** An alternative wording can miss the reference and still be useful. Report reviewed alternatives separately.

| Measure | Count or denominator | Interpretation |
|---|---|---|
| Exact match | Visible insertion equals the reference, including whitespace | Measures reconstruction |
| Coverage | Nonempty insertions / supported prompts | Measures how often help appears |
| False silence | Empty insertions / supported prompts | Includes editor suppression |
| Reviewed usefulness | Accepted as written / reviewed panel | Depends on the rubric and reviewer |
| Parse failures | Failed full-file parses among eligible cases | Syntax only. Record how empty offers were handled. |

A model that displays 90 of 100 answers, with 70 exact, has 90% coverage, 70% exact match and 10% false silence. Its 70/90 accuracy among offers answers a different question. Show both counts when coverage changes.

## Stops and evidence

An **intact** cursor already has the needed text. A **missing** case lacks a decisive fact. In a **conflict**, equally credible records disagree. Keep these categories separate.

- **Immediate EOS** means the first generated token is the end token. A hidden nonempty response fails this test.
- **Unsupported offer** means text reached the editor on an unresolved request. A suppressed guess can avoid a visible error without earning an immediate stop.
- **First-token margin** compares log probability of EOS to that of the strongest other token. Positive favors stopping under greedy decoding. AUC measures ranking across cases. It does not specify a usable threshold.
- **Matched success** requires correct decisions on all specified variants. R4 triples require two exact answers and one immediate stop. The [later practice study](../research/markdown/practice-and-rehearsal.md#how-to-read-the-comparisons) requires two answers and two stops for a complete group.

## Other measurements

Validation cross-entropy measures how well the model predicts supervised tokens. An editor shows one decoded sequence. A lower average loss can coincide with fewer exact insertions. For timing, report runtime, hardware, prompt caching, deadline and the count of correct completions delivered by that deadline. Offline editor replay alone cannot establish interactive latency or user acceptance.

---

[Documentation](../README.md) · [Evaluation](README.md) · [Glossary](../reference/glossary.md)
