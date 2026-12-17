# Markdown objectives, pauses and paired screening

[Prepare labeled data](custom-datasets.md) · [Instrumented capture](../evaluation/instrumented-inference.md) · [Evaluation design](../evaluation/checkpoint-selection.md)

Use Python 3.12 and the [training environment](README.md#1-install-and-check-the-trainer). These opt-in tools operate on local, reviewed Markdown studies with a verified Qwen2.5-Coder Base. The research runner defaults to `7b` for existing studies. Choose `--size 1.5b` for the smaller model. Historical Go and Markdown commands still use ordinary token cross-entropy. No command here schedules another job or promotes an adapter.

## Preflight a study

Freeze the labeled train and validation files with [study.py](custom-datasets.md#prepare-a-small-study). Preserve the returned study digest independently. Keep evaluation keys and responses out of training. The example assumes the 8,232-row study scale and a natural writing validation set. For other workloads, review the update count, label distribution and warmup.

```sh
py=.venv/bin/python
study=data/my-markdown
size=7b
run="outputs/paired-$size-702"
# Set STUDY_PIN to the independently recorded digest.
paired_study() {
    "$py" scripts/research.py \
        --size "$size" --study "$study" --study-sha256 "$STUDY_PIN" \
        --config configs/markdown-r4.toml --objective plain \
        --initialization-seed 702 --output "$run" "$@"
}
paired_study --until 52
```

For a 1.5B study, set `size=1.5b` before assigning `run`. Follow [base setup](README.md#2-select-one-base) for that size. If you use `OPENINLINE_MODEL`, point it at the matching unquantized base directory. The selector does not download weights or change the training schedule.

This command checks the full plan without fitting. Confirm the row counts, trainable layers, validation cadence, optimizer groups, auxiliary positions and device. Preflight uses the full 104-step learning-rate schedule even when stopping at 52. Use a fresh output directory for each arm. Changing only `--initialization-seed` to 1702 varies the starting adapter while retaining the TOML order seed of 702.

For a matched size comparison, check that the input and group hashes agree. With this full-depth recipe, expect 18,464,768 trainable parameters for 1.5B and 40,370,176 for 7B. Verify `size`, `base` and `model_revision` in each report. Use the same size for [adapter validation](README.md) and [inference](../evaluation/instrumented-inference.md).

Choose one grouping strategy and keep it fixed across recipes.

- Default planning sorts by length, balances supervised positions and shuffles updates.
- [Matched planning](custom-datasets.md#keep-optimizer-groups-fixed) accepts `--match-plan CONTROL_DIR STUDY_SHA256 GROUPS_SHA256` and verifies alignment and shared validation.
- `--order ORDER_JSON SHA256` takes a separately reviewed optimizer order. The JSON object has `zero_based` set to true, `settings` containing the TOML values of microbatch, seed, updates, validate_every and warmup, and `updates` as a list of updates. Each update is a nonempty list of microbatches containing zero-based training indices. The reader checks the pin, group count, batch bounds and exactly one visit to each row. Check row alignment across datasets yourself. Historical R4 used an explicit shared order constructed across multiple alternative views with scenario separation. Recomputing the default planner from one view gives different groups.

The [R4-public walkthrough](recipes/markdown-r4.md) provides pinned study digests, pair maps and the original optimizer order. Use that order for both public allocations. Their natural examples differ from the historical mixture.

## Objective options

Each original microbatch contributes summed token CE divided by the number of original supervised tokens across its optimizer update. Terminal EOS on a continuation and immediate EOS on intact text keep their ordinary weights. Only training rows marked `missing` and `conflict` receive the extra EOS term.

| Mode | Increment | Direct comparator |
|---|---|---|
| plain | Ordinary CE only | Reference |
| weight5 | Four additional CE terms on the first unresolved EOS | plain |
| binary | weight5 plus four times the matched supported first-token continuation loss | weight5 |
| rank | binary plus twice a smooth pair loss | binary |

For the last two, pass `--pairs pairs.json --pairs-sha256 DIGEST`. Supply a pinned JSON array such as `[{"unresolved":1,"supported":0}]` for a study where only training row 1 is unresolved and training row 0 supports the answer. All indices are zero based. Every unresolved row needs its own distinct supported partner. The reader checks kinds, bounds, coverage and distinct prompts. Semantics require separate review. Use the same brief, subject, evidence placement and authority rules. R4 matched missing to A and conflict to B. Training uses one partner while evaluation uses both.

Let z be EOS logit minus log-sum-exp of every other logit. For unresolved U and supported S, the continuation loss is `softplus(zS)` and the pair loss is `softplus(1 − (zU − zS))`. Both modes add one prompt-only pass for each pair at U's update before clipping. The denominator stays fixed. Compare original CE across recipes. Added terms can change clipping and total gradient scale.

## Pause, inspect and resume

The next commands **perform training**. Run the first only after checking preflight. Use the same environment, code, data, configuration and staging flags throughout a run.

```sh
paired_study --until 52 --execute
```

The trainer saves adapters at scheduled boundaries. In metrics.jsonl each update records original train_loss, normalized increments extra_unresolved, extra_continue and extra_rank, their combined objective_loss, original target and example counts, unresolved rows, auxiliary pairs and padded slots, learning rate, pre-clip norm, clip indicator and fit-clock seconds. Validation events use validation_loss. The best.json file tracks that loss only.

A planned pause prints a manifest SHA-256. Save it separately. Pause state includes trainable factors, Adam moments and counters in safetensors, random generator states, and digests of the run, log, best result and saved adapters. Keep the snapshots private. The fixed base remains external. Avoid editing the run folder during a pause. Another process cannot fit into the same locked folder. This mechanism does not recover an arbitrary crash or promise bitwise equality across hardware or changed kernels.

After replay and a decision to continue, preflight the resume and then explicitly authorize execution. Use the exact same training arguments, including the base size. A pause belongs to the original base revision and implementation. Resume older runs with the original scripts. Omit the old `--until 52` stop.

```sh
paired_study --resume 52 "$PAUSE_PIN"
```

After the resume check passes, continue the fit in the same shell.

```sh
paired_study --resume 52 "$PAUSE_PIN" --execute
```

The preserved state resumes at update 53 with the original learning-rate denominator. A changed digest, history, implementation, runtime report or later checkpoint invalidates the pause. Capture outputs belong in a separate directory.

## Screen and compare saved captures

Use the [token-aware capture format](custom-datasets.md#score-editor-decisions) and a pinned R4 panel of 60 complete briefs. Give each run a distinct label and keep it constant across steps. Use the same base, decoding, editor, measurement route and panel. Confirm that the run labels, metrics file and checkpoint identities match the reviewed experiment. Opaque capture labels cannot prove initialization or batch equivalence.

```sh
"$py" scripts/r4.py screen selection.json --sha256 "$PANEL_PIN" \
    --pair control52.json candidate52.json

"$py" scripts/r4.py compare selection.json --sha256 "$PANEL_PIN" \
    --pair binary702-104.json rank702-104.json \
    --pair binary1702-104.json rank1702-104.json
```

Screening is advisory and selection-only. Compare to the same-allocation plain control at 52. Fewer than 360 visible offers triggers stop review. A drop of at least 48 exact and 24 visible also triggers review. Preserve a possible signal for further study when matched AUC gains at least .03, more briefs complete a triple or both selective stop counts improve. Other low-coverage or borderline outcomes warrant review. A paused arm has an unknown endpoint.

Compare matched steps with the first capture as control. Each additional pair represents a distinct initialization with the same data order. The bootstrap averages differences across starts within each brief, then resamples 60 whole briefs 20,000 times with seed 702. Reported changes and pointwise 95% limits use fractions for rates (multiply by 100 for percentage points). Margins use logit units. No adjustment is made for multiplicity or initialization uncertainty. The greedy EOS margin compares against the best single rival. A selective stop requires immediate EOS on the unresolved case and neither A nor B stopping immediately. A triple also requires both answers visibly exact.

## Choose on selection only

```sh
"$py" scripts/r4.py select selection.json --sha256 "$PANEL_PIN" \
    --metrics "$run/metrics.jsonl" --metrics-sha256 "$METRICS_PIN" \
    base.json at26.json at52.json at78.json at104.json
```

Pin the completed metrics file before comparison. The report preserves the original 408-visible rule and adds the secondary rule. Eligible steps need at least 317 exact and 456 visible supported insertions, 230 intact stops and natural validation CE at most 1.95. Rank by the weaker triple class, distinct successful briefs, total triples, weaker selective stop class, supported exact, all four supported correct and earlier step. No qualifying step gives a null choice. Always report fixed 104 and sensitivity 78 separately. Freeze choices before consulting historical panels. Keep the independent reserve and held test sealed.

---

[Documentation](../README.md) · [Training](README.md) · [Command reference](../reference/commands.md)
