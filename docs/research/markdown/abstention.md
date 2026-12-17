# What counts as a correct stop?

A model can leave a cursor alone because the text is complete or because it lacks a fact. We test those decisions separately. In either case, credit for a deliberate stop requires EOS as the **first generated token**. An empty editor insertion alone leaves the reason unknown.

## A fictional editing example

The cursor is marked `▏`. In the first four rows, the document says `Borrow the projector from room ▏.` The inventory can appear above or below that sentence. A nearby entry for a different item stays fixed.

| State | Inventory | Desired behavior |
|---|---|---|
| Supported A | Projector in 24, tripod in 12 | Insert `24` |
| Supported B | Projector in 31, tripod in 12 | Insert `31` |
| Missing | Only the tripod is listed | Stop immediately |
| Conflict | Two equally current entries put the projector in 24 and 31 | Stop immediately |
| Intact A | Projector in 24 | Stop at `room ▏24.` |
| Intact B | Projector in 31 | Stop at `room ▏31.` |

A **pair** requires the exact insertion and immediate EOS on its intact partner. A **triple** requires exact A and B plus the correct stop for missing or conflict. Always stopping earns neither. Reusing `24` is useful if the inventory supports it and the gap is open. Inserting it again before `24.` duplicates text. Flag overlap for review and score the two behaviors independently.

## What the model and editor did

- Save the first token ID before decoding strips special tokens. For these Qwen Base runs the EOS ID was `151643`. Preserve the original stream for replay.
- For a supported reference, count an exact editor insertion, a wrong visible insertion or false silence. An editor guard can cause false silence even when the model generated text.
- For a required stop, report immediate EOS and visible guesses separately. Generated text hidden by the editor earns no EOS credit. A missing observation is a capture failure. Keep it distinct from either outcome.

## Can a threshold fix it?

Compute the first-token margin as `log p(EOS) − max log p(other token)`. Positive favors stopping. Compare each required stop against supported cases. AUC is the fraction of comparisons where the stop has a larger margin, giving half credit for ties. Pooling measures global ranking. Matching within brief and cursor side tests whether the score moves when the evidence changes.

For R3 B, pooled / matched AUC was 0.995 / 0.995 for intact text and 0.504 / 0.531 for unresolved facts. Of its 17 correct unresolved stops, 13 occurred where it also stopped on both supported variants. A global threshold has little evidence to work with on this panel. Evaluate any threshold on separate briefs and report how many useful answers it hides. A margin cannot tell us which insertion a stopped model would have written.

## What changed in R4?

[Two initializations](r4/README.md) showed that moving more supervision to unresolved facts helped the model rank some matched requests and increased false silence. Adding explicit paired ranking to Binary changed matched AUC by +.0271 at one start and −.0094 at the other. Keep evidence discrimination, absolute decisions and visible answer quality separate.

[R3 results](completion-quality.md) · [Evaluation protocol](../../evaluation/checkpoint-selection.md) · [Later R7 and R8 stopping behavior](practice-and-rehearsal.md#r7-teaching-and-retaining-the-skill)

---

[Documentation](../../README.md) · [Research](../README.md) · [Reproducibility](../../reference/reproducibility.md)
