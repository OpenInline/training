# Designing Markdown data around the cursor

See the [seven-language inventory](../../datasets/corpus-v2.md) for natural writing sources, selection sizes and which Markdown mixtures have completed a fit.

## Separate the decisions

Preserve natural English documentation, notes and reports for style and fluency. Add a separately counted factual set with concise answers, literal retrieval and values assembled from evidence. Count target lengths with the pinned tokenizer before appending EOS. A blanket novelty rule can remove the very answers an editor needs.

For each fictional brief, change one decisive fact and verify that the answer changes. Remove or contradict the evidence and require an immediate stop. Restore the correct answer in the suffix for an intact partner. Include both evidence directions, irrelevant edits and nearby distractors. Check the actual serialized context after truncation. A missing fact created accidentally by clipping is a labeling error.

Keep related variants together across splits. In a controlled comparison record which prompts, targets, lengths, loss positions, update membership and padding changed. Separate new examples from the frozen control. Combining mutually exclusive variants would oversample shared text and mix incompatible comparisons.

[Teacher-assisted selection](../teacher-assisted-selection.md) checks answers against source records and counts complete groups of related variants.

## R4 Paired

**[Completed Paired and ten comparisons](r4/README.md).** R3 B recovered supported answers but missed most opportunities to abstain on unresolved facts. In R4 we asked whether more factual practice with a small number of unresolved prompts could preserve those gains and distinguish missing evidence.

| Rows per alternative | R4 ten | R4 Paired |
|---|---:|---:|
| Natural insertions | 4,872 | 4,872 |
| Factual insertions | 2,916 | 2,916 |
| Intact stops | 120 | 336 |
| Missing stops | 162 | 54 |
| Conflict stops | 162 | 54 |
| Total | 8,232 | 8,232 |

The first fit used Paired. The separate ten comparison keeps the same targets, 58,081 supervised positions and 104 update groups. Paired replaces 216 unresolved prompts with intact partners across 108 combinations of task, domain and presentation. Prompt lengths and padding can change. A direct comparison with R3 also changes the task mix and training duration. The [selection rule](../../evaluation/checkpoint-selection.md) changes with the new panel.

## Provenance and separation

- Inherited natural examples trace 4,992 rows, including 120 intact cases, to 4,530 files. Keep each row’s digest, source identifier, revision, transformation, license choice and notices. Track dataset-level terms separately from file-level terms. Sources span software repositories and public writing with different attribution requirements.
- The structured material uses 180 original fictional briefs rendered into 540 related scenarios. Earlier results inform task categories only. Keep evaluation prompts, templates, answers and model replies out of training. Rebuild and lock training before authoring new development panels.
- Screen across owners and source families, exact prompts, protected 32-word spans, answer-touching 16-word spans of at least 64 bytes and long answer containment in both directions. Record common short labels separately. Sharing a short word alone is weak evidence of leakage.
- The combined R4 review covered 9,528 distinct training views across alternatives, separate development panels and older validation inputs. It found no prohibited overlaps under those checks. The held test stayed closed. Paraphrases, semantic resemblance and pretraining exposure remain possible.
- Keep credit records, raw data and captures outside the source repository. Screening supports internal review. Any release still needs its own rights, attribution, removal and memorization review.

[Public dataset recipes](../../datasets/README.md) · [Worked example](abstention.md)

[Later experiments with practice and rehearsal](practice-and-rehearsal.md) · [Public R8 schedule](../../training/recipes/markdown-r8.md)

---

[Documentation](../../README.md) · [Research](../README.md) · [Reproducibility](../../reference/reproducibility.md)
