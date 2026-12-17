# Reproduce the R4-public Markdown studies

[Markdown Decisions](https://huggingface.co/datasets/OpenInline/Markdown-Decisions/tree/294804040390f78853808f6e389fa7e356254cfe) · [OpenInline FIM](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/tree/86f00b1089089f98441ad9105dd3a1475f1926dc) · [Historical results](../../research/markdown/r4/README.md)

For Markdown FIM v0.2.0, [rebuild the R8 inputs](markdown-r8.md). The earlier v0.1.0-rc1 candidates used [R5 step 52 for 1.5B](../../models/markdown/v0.1.0-rc1-1.5b.md) and [step 78 for 7B](../../models/markdown/v0.1.0-rc1-7b.md). R5 changed 942 authored examples and the order of selected stops, so use this guide for the public R4 variants only.

**Start with Paired and ten.** Each study has 444 immediate end-of-sequence (EOS) targets. In 216 of those positions, Paired shows intact text while ten asks for a fact with missing or conflicting evidence. The comparison asks whether the model learns to withhold unsupported suggestions without going silent on answerable gaps.

| Per training study | Paired | ten |
|---|---:|---:|
| Natural insertions | 4,872 | 4,872 |
| Supported factual insertions | 2,916 | 2,916 |
| Intact text | 336 | 120 |
| Missing evidence | 54 | 162 |
| Conflicting evidence | 54 | 162 |
| **Total** | **8,232** | **8,232** |

**What reproduces exactly?** The commands below reconstruct the published study files and original optimizer order. They preserve the historical authored views and supervised length at every training position. The public edition replaces 876 natural insertions, rebuilds 31 dependent intact prompts and uses different natural validation data. The [published scores](../../research/markdown/r4/README.md) describe the original runs. Report new measurements under R4-public.

## 1. Download the pinned inputs

From the repository root, create the [Python 3.12 environment](../../getting-started/installation.md). The preparation steps need only `requirements.txt` and the tokenizer. Use a fresh directory under the ignored `data/` tree. Keep the source [terms and credits](https://huggingface.co/datasets/OpenInline/Markdown-Decisions/blob/294804040390f78853808f6e389fa7e356254cfe/ATTRIBUTION.md) with the reconstructed studies. MIT covers the original Markdown Decisions material. The external excerpts retain their own terms.

```sh
py=.venv/bin/python
hf=.venv/bin/hf
work=data/r4-public
md=$work/decisions

"$hf" download OpenInline/Markdown-Decisions --repo-type dataset \
    --revision 294804040390f78853808f6e389fa7e356254cfe --local-dir "$md" &&
"$hf" download OpenInline/OpenInline-FIM --repo-type dataset \
    --revision 86f00b1089089f98441ad9105dd3a1475f1926dc \
    data/direct/markdown.parquet data/government/markdown.parquet \
    data/abstracts/markdown.parquet data/proposals/markdown.parquet \
    data/stack-v3/markdown.parquet attribution/projects.jsonl.gz \
    attribution/sources.jsonl.gz README.md NOTICE.md LICENSE.md SHA256SUMS \
    --local-dir "$work/fim"
```

The default Decisions table contains 3,456 unique views across both arms. Its ordered manifests choose 3,240 per arm. The default FIM configuration supplies only one of the five required shards. Download the listed shards even if you have already prepared the separate 10,200-row Markdown recipe.

If you have an existing [7B Base directory](../README.md#2-select-one-base), set `OPENINLINE_MODEL` to it and skip this tokenizer download.

```sh
"$hf" download Qwen/Qwen2.5-Coder-7B tokenizer.json \
    --revision 0396a76181e127dfc13e5c5ec48a8cee09938b02 --local-dir "$work/tokenizer"
```

## 2. Rebuild offline

Verify the downloaded builder against the pinned manifest before running it. Review the [builder](https://huggingface.co/datasets/OpenInline/Markdown-Decisions/blob/294804040390f78853808f6e389fa7e356254cfe/rebuild.py) and [generator](https://huggingface.co/datasets/OpenInline/Markdown-Decisions/blob/294804040390f78853808f6e389fa7e356254cfe/generate.py) as you would any downloaded code.

```sh
(
    set -e
    cd "$md"
    printf '%s  SHA256SUMS\n' 2e49a4c9719dacde12ee5444d6bb46b799f93ec770d5f19ae761631e1d8601d5 |
        shasum -a 256 -c -
    shasum -a 256 -c SHA256SUMS
) && HF_HUB_OFFLINE=1 "$py" -B "$md/rebuild.py" --trainer . \
    --fim "$work/fim" --model "${OPENINLINE_MODEL:-$work/tokenizer}" \
    --output "$work/studies"
```

The builder refuses to overwrite an existing output. It checks the tokenizer, source hashes, rendered IDs, authored rows and [expected study and pair digests](https://huggingface.co/datasets/OpenInline/Markdown-Decisions/blob/294804040390f78853808f6e389fa7e356254cfe/recipes/expected.json). Each of `studies/paired` and `studies/ten` contains `train.jsonl`, `validation.jsonl`, `study.json` and `pairs.json`. Stop on any mismatch. Keep `development/` out of training.

## 3. Check both plans without training

Install the [training dependencies](../README.md#1-install-and-check-the-trainer) and run `make download-7b`. This downloads the full BF16 base or verifies an existing `OPENINLINE_MODEL`. The [R4 configuration](../../../configs/markdown-r4.toml) uses Apple MPS, rank 16, alpha 32 and seven projections across all 28 layers.

```sh
r4_study() {
    arm=$1
    shift
    pin=$("$py" -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]]["study"])' \
        "$md/recipes/expected.json" "$arm") || return 1
    "$py" scripts/research.py --config configs/markdown-r4.toml \
        --study "$work/studies/$arm" --study-sha256 "$pin" \
        --order "$md/recipes/order.json" 341d648710a55874331ca8ce9257da384b443792c83519b3b99fad731ffe8a1d \
        --stage-batches "$@"
}
r4_study paired --initialization-seed 702 --objective plain &&
r4_study ten --initialization-seed 702 --objective plain
```

Check `device_available` before fitting. Both plans must show 104 updates, 4,116 microbatches of two, 58,081 supervised tokens including EOS and 553–566 per update. The expected `groups_sha256` is `6cb838ee08b08e7ff14bea8029efe71aaee10cb6fca82a7995352f9af0de7d1c`. Replanning from the new prompt lengths would change the comparison.

## 4. Optional training

**Each command starts one fit.** Run them serially in the same shell after preflight. Start each arm from the same frozen base with a fresh output directory.

```sh
r4_study paired --initialization-seed 702 --objective plain \
    --output outputs/r4-public/paired-702 --execute
```

After Paired finishes successfully, start ten.

```sh
r4_study ten --initialization-seed 702 --objective plain \
    --output outputs/r4-public/ten-702 --execute
```

For the full [five-recipe study](../../research/markdown/r4/README.md#what-we-compared), also run `weight5`, `binary` and `rank` on **Paired**. Repeat all five with initialization seed 1702, leaving the order seed at 702. Give each objective and seed its own output directory. Only `binary` and `rank` take the 108 matched Paired links. Missing cases use sibling A and conflicts use B. See [objective definitions](../objectives.md#objective-options).

```sh
# Preflight an additional objective. Add --output and --execute only to fit.
r4_study paired --initialization-seed 702 --objective binary \
    --pairs "$work/studies/paired/pairs.json" \
    --pairs-sha256 eec1a6e559f32afe5b02af66c5883f8625b466e462f69e98849f1d2fa45af4bb
```

## 5. Compare on the public development panel

Follow [instrumented capture and replay](../../evaluation/instrumented-inference.md) with the pinned OpenInline 0.7.0 editor. Use serial greedy inference, a 24-token cap and the same unadapted [MLX affine Q8 conversion](../../evaluation/instrumented-inference.md#optional-mlx-8-bit-backend) throughout. Record CPU BF16 results separately. Set `editor` to the compiled editor directory and `q8` to the converted model directory. Set `py` to the Python executable in your MLX environment.

```sh
panel=$md/development/panel.json
panel_pin=5214375d88ec9f461d26908c88bcfa743c02b22859a6efd9d8b9c15a8b2299ca
requests=$md/development/requests.jsonl
"$py" scripts/inference.py capture --editor "$editor" --requests "$requests" \
    --panel-sha256 "$panel_pin" --run paired-702 --step 0 --size 7b \
    --config configs/markdown-r4.toml --mlx-base "$q8"
```

This prints a plan. Use the guide's [capture](../../evaluation/instrumented-inference.md#2-capture-and-replay) and replay steps to produce scorer JSON for the base and steps 26, 52, 78 and 104. For positive steps add the matching adapter, for example `--step 78 --adapter outputs/r4-public/paired-702/step-0078`. Use a distinct run label per arm and seed, constant across its five captures. Check the plan reports 1,080 requests with SHA-256 `124c46269864413b64a26b4b4e8e6d25a7d47540cfc7bd0a4da5892a2f2bc308`. Only the scorer reads the answers. With replay files saved under `outputs/r4-public/<run>/at<step>.json`, compare the fixed endpoint.

```sh
"$py" scripts/r4.py compare "$panel" --sha256 "$panel_pin" \
    --pair outputs/r4-public/paired-702/at104.json outputs/r4-public/ten-702/at104.json
```

Repeat at 78 and use the [selection rules](../objectives.md#choose-on-selection-only) to report checkpoint choices separately. Score visible exact answers and silence on 480 supported prompts, immediate EOS on 240 intact and 120 each missing and conflict prompts, and complete triples. The 120 simple controls are separate. The 1,080 prompts share 60 briefs. The comparison resamples whole briefs.

The 1,248 natural validation examples include 616 documentation gaps, 616 reports and only 16 notes. Compare losses within this edition. The historical secondary cutoff of 1.95 has no calibration on this split. The public panel has already informed checkpoint selection. It cannot establish independent performance. Confirmation, reserve and held-test data stay outside this workflow.

---

[Documentation](../../README.md) · [Training](../README.md) · [Command reference](../../reference/commands.md)
