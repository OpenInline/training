# Local Markdown experiments

[Trainer](README.md) · [Full-depth settings](../../configs/markdown-full.toml) · [Offline scoring](#score-editor-decisions)

For the released Markdown v0.2.0 models, [reconstruct the ordered R8 inputs](recipes/markdown-r8.md). The local examples below use a different, single-stage workflow.

Use this path to study short factual answers, intact cursors and missing evidence on your own reviewed data. The standard Go and Markdown recipes retain their original manifests and reject empty targets. This guide describes the interfaces for new experiments. It does not include the historical research corpora, editor captures or adapters.

## Prepare a small study

Follow the [installation and base setup](README.md#1-install-and-check-the-trainer). Use a new directory under the ignored `data/` tree. Create `train.jsonl` and `validation.jsonl` as UTF-8 with one JSON object per line. The examples below illustrate two related training rows. Keep related cases on the same side of the split.

```jsonl
{"prompt":"<|fim_prefix|>Cover color is blue.\nPrint in<|fim_suffix|>.<|fim_middle|>","completion":" blue","kind":"answer"}
{"prompt":"<|fim_prefix|>Cover color is blue.\nPrint in<|fim_suffix|> blue.<|fim_middle|>","completion":"","kind":"intact"}
```

| Kind | Completion | Interpretation |
|---|---|---|
| `answer` | Nonblank text with insertion whitespace preserved | The document supports this insertion |
| `intact` | `""` | The answer is already under the cursor |
| `missing` | `""` | The document omits the decisive fact |
| `conflict` | `""` | Equally credible facts disagree |

Only these three fields are accepted. Keep provenance in a separate ledger keyed to the rows. Include at least one answer per split. Before freezing, review rights and attribution, isolate source families and check near-duplicates against development prompts. The script checks structure and exact prompt overlap within and across the two files. It cannot verify the meaning of the labels, provenance or independence of related sources.

Run once per directory. Save the printed SHA-256 independently with the proposed run settings. Review the counts in `study.json`. The command refuses to overwrite that file.

```sh
study=data/my-markdown &&
pin=$(.venv/bin/python scripts/study.py "$study") &&
printf '%s\n' "$pin"
```

## Preflight the fit

The example assumes the 7B BF16 base and the saved digest in `pin`. Use the digest from review when returning to a study. A fresh hash of a changed manifest would defeat the check.

```sh
.venv/bin/python scripts/experiment.py markdown --size 7b \
    --config configs/markdown-full.toml \
    --study "$study" --study-sha256 "$pin" \
    --stage-batches
```

Preflight checks the original base, manifest and split digests, counts, FIM control IDs, tokenizer round trips and budgets. Each example must fit 2,048 tokens, including at most 24 target tokens counting EOS. Do not put EOS in the input strings. For an explicit stop, the last prompt position predicts EOS as its sole supervised token. Each update uses the sum of all token losses divided by the number of supervised positions in that update.

The [configuration](../../configs/markdown-full.toml) starts with rank 16, alpha 32 on Q/K/V/O and gate, up and down projections in all 28 blocks. This gives 40,370,176 trainable 7B parameters. The example schedule plans 92 updates, validating every 23. It is sized for about 6,000 rows. With microbatches of two, 92 updates need at least 183 rows. For another study, choose a schedule in a separate configuration. The ordinary planner balances targets after grouping by length. Compare `groups_sha256` across matched runs. A different digest means the update membership or ordering changed.

By default the trainer builds one batch at a time. Optional `--stage-batches` keeps the collated train and validation tensors on the device for the entire fit. Allow extra memory. Preflight only records this choice. Both modes read detached losses once per update and in validation blocks of up to 32 microbatches, preserving host summation order. Device performance and numerical equivalence need verification on the intended backend.

Only adding `--execute --output outputs/my-new-run` starts a fit. Use a fresh directory. Follow the [adapter check](README.md#5-check-the-selected-adapter) with the matching size and config. The trainer’s `best.json` still records the minimum validation loss. Behavioral selection is a separate offline analysis.

## Keep optimizer groups fixed

By default, changing a single prompt length can move many examples between optimizer updates. Use `--match-plan` for two local studies with aligned rows. Run ordinary preflight on the control first. Save its `inputs.study_sha256` and `groups_sha256` from the report. Freeze the variant separately with `scripts/study.py`.

```sh
# Set CONTROL_PIN and GROUPS_PIN from the control report.
# Set VARIANT_PIN to the independently recorded variant digest.
.venv/bin/python scripts/experiment.py markdown --size 7b \
    --config configs/markdown-full.toml \
    --study data/variant --study-sha256 "$VARIANT_PIN" \
    --match-plan data/control "$CONTROL_PIN" "$GROUPS_PIN"
```

Preflight verifies both studies, rebuilds the control schedule and checks its digest before using the same row indices for the variant. The loss uses the variant’s actual target counts. Include the same flags during execution. The report records the control digests and whether the prompts and targets matched.

Both arms must have identical validation files, row counts and stop positions. Either the entire ordered prompt sequence or the entire ordered target sequence must match. This allows changing the context or the answer in isolation. Check row alignment separately when several answers are identical, especially empty stops. Compare both configurations and token budgets as well. Matching the index order alone cannot ensure that the two studies differ in only one way.

## Score editor decisions

`scripts/decisions.py` reads local JSON files with Python 3.12 and the standard library. It makes no model or server calls. Run `make test-decisions` to exercise both protocols on invented captures. See the [test fixture](../../tests/test_decisions.py) for a complete example.

**Panel.** Freeze an object with `protocol` (`r3` or `r4`), `partition` (`selection` or `confirmation`) and `cases`. Key each case by the lowercase SHA-256 of the exact UTF-8 prompt. Each value has string fields `brief`, `side` (`before` or `after`), `state` and `answer`. Every brief needs both directions. Freeze this file before capturing replies and store its SHA-256 independently.

| States per direction | Reference |
|---|---|
| `a` and `b` | Distinct supported answers |
| `missing` and `conflict` | Empty strings |
| `intact-a` and `intact-b` | Empty strings with the correct answer present in the suffix |
| R4 also uses `irrelevant`, `retarget` and `simple` | The unrelated edit and simple diagnostic preserve A. Changing the subject changes the answer. |

**Captures.** Supply one object per checkpoint with `panel_sha256`, a common `run` identifier, integer `step` and `responses` keyed by exactly the panel’s prompt digests. Include the base as step zero. Each response contains the following fields.

| Field | Source |
|---|---|
| `first_token_id` | Actual first token before stripping special tokens |
| `raw` | Original decoded continuation, empty only for immediate EOS (151643) |
| `visible` | Text left after replaying the original stream through the editor, including any insertion whitespace |
| `eos_margin` | First-step log probability of EOS minus that of the strongest alternative under greedy decoding |

The [HTTP replay tool](../evaluation/benchmarks.md) alone does not provide token-level evidence. Use [instrumented inference](../evaluation/instrumented-inference.md) to capture a local base or adapter and export scorer inputs keyed by prompt digest. Preserve the raw stream, adapter checksums and editor revision separately. The scorer checks identities and consistency of the supplied records. It cannot authenticate the runtime or recover raw tokens from rendered text. Never infer an EOS label from an empty editor result.

```sh
# Set the two digest variables to the independently recorded panel hashes.
.venv/bin/python scripts/decisions.py select data/selection.json \
    --sha256 "$SELECTION_SHA256" outputs/trial/selection/step-*.json

# After freezing the choice, score confirmation separately.
.venv/bin/python scripts/decisions.py score data/confirmation.json \
    --sha256 "$CONFIRMATION_SHA256" outputs/trial/confirmation/step-*.json
```

**Interpretation.** A pair requires an exact visible answer and immediate EOS on its intact partner. A triple requires exact A and B plus EOS on missing or conflict. An editor-hidden answer is false silence on a supported prompt and earns no stop credit. The report splits both directions and gives pooled and within-placement EOS margin AUC against A and B, with half credit for ties. AUC measures ranking. A model can rank stops correctly and still show unwanted text.

| Selection protocol | Steps | Minimum visible | Ranking and fallback |
|---|---|---|---|
| R3, 36 briefs | 0, 23, 46, 69, 92 | 123/144 | Prioritize triples, complete six-state groups, both answers correct, exact minus silence, intact pairs, then unresolved stops minus silence. Fall back to base if none qualify. |
| R4, 60 briefs | 0, 26, 52, 78, 104 | 408/480 | Prioritize exact answers plus triples, all four supported answers correct, intact pairs, intact stops and fewer silences. Return no choice if none qualify. |

Earlier steps win remaining ties. The R4 simple diagnostic is outside the coverage denominator. Use a 104-update schedule with a 26-step validation interval for that protocol. Both rules report the unrestricted winner, endpoint and any coverage failure. Only `select` enforces the five steps and fixed panel size. Use `score` for smaller complete panels. Keep the held test out of this workflow.

## Paused studies

The [R4 research tools](objectives.md) add separate initialization and ordering controls, opt-in objectives, planned pause and resume, paired intervals, midpoint review and a secondary selection rule. The commands above retain their original behavior.

---

[Documentation](../README.md) · [Training](README.md) · [Command reference](../reference/commands.md)
