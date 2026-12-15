# Experiment registry

**15 December 2026 · 43 completed OpenInline LoRA fits** · [Training hardware](../hardware.md) · [Dataset inventory](corpus-v2.md) · [Deployment benchmarks](../go-deployment.md)

The current [Go releases](../go-v0.2.0.md) use G07 at 1.5B step 320 and 7B step 240. For Markdown, use R5 [1.5B step 52](../markdown-1.5b.md) or [7B step 78](../markdown-7b.md) for optional drafting. Keep R4 Paired 78 as the reference for supported facts, MD9 for literal reuse and R3 Mixed for studying excessive silence. None reliably distinguishes missing facts from answerable ones.

## Reading the tables

Each row represents one completed fit from Qwen2.5-Coder Base. Rows count training examples, including explicit stops where present. Rank / layers gives the LoRA rank and number of final decoder blocks. Alpha was twice the rank. All fits targeted attention Q/K/V/O. The 28-layer runs also targeted MLP gate, up and down projections. All used microbatches of two. Through R3 all used seed 702. R4 varied initialization while fixing the update order.

Steps are completed optimizer updates. The outcome names the panel or denominator because the studies used different tasks and checkpoint rules. Compare models within a panel. An exact match, a reviewed usable answer and a confirmed behavioral pass measure different things. Checkpoint sweeps, discarded trials, adapter blends, conversions and replays do not add fits.

## Go · 14 fits

The [pilot](../pilot.md) compared A–D after fusion and 8-bit conversion. Later [development comparisons](../results.md#go-training-decisions) used separate adapters. Through G06, 257 development gaps guided selection and 582 regression gaps tracked changes. G07 used separate validation panels.

| Fit | Base | Data or intervention | Rows | Rank / layers | Steps | Outcome and decision |
|---|---|---|---:|---:|---:|---|
| A | 1.5B | Go pilot | 6,000 | 8 / 8 | 48 | 54/107 correct by 250 ms. Kept the smallest adapter for routing tests. |
| B | 1.5B | Same pilot, higher rank | 6,000 | 16 / 8 | 48 | 53/107 by 250 ms. No gain over A. |
| C | 1.5B | Same pilot, higher rank | 6,000 | 32 / 8 | 48 | 53/107 by 250 ms. No gain over A. |
| D | 1.5B | Same pilot, deeper adapter | 6,000 | 16 / 12 | 48 | 52/107 by 250 ms. Retained A. |
| G01 | 1.5B | Pilot with twice the updates | 6,000 | 8 / 8 | 96 | 124/257 exact. More exact answers than A, fewer behavioral passes. |
| G02 | 1.5B | Expanded source gaps | 12,000 | 8 / 8 | 192 | 126/257 exact. Continued scaling the data. |
| G03 | 1.5B | Original 20k selection | 20,000 | 8 / 8 | 320 | 127/257 exact. Held data fixed for G04. |
| G04 | 1.5B | G03 data, higher rank and depth | 20,000 | 16 / 12 | 320 | 131/257 development and 276/582 regression exact. Transferred the recipe to 7B. |
| G05 | 1.5B | More blocks, shorter contexts, lower learning rate | 24,000 | 16 / 12 | 384 | Step 320 scored 128/257 exact. Block passes stayed at 10/32. Retained G04. |
| G04 | 7B | Original 20k selection | 20,000 | 16 / 12 | 320 | 339/582 exact. Historical 7B reference. |
| G06 | 1.5B | Replaced 100 gaps after source review | 20,000 | 16 / 12 | 320 | 280/582 exact. Released as [v0.1.0](../go-1.5b.md). |
| G06 | 7B | Same revised selection | 20,000 | 16 / 12 | 320 | 345/582 exact. Released as [v0.1.0-rc1](../go-7b.md). |
| G07 | 1.5B | Match G06 target lengths with 18,063 public FIM gaps and 1,937 retained rows | 20,000 | 16 / 12 | 320 | 574/1,536 exact vs 538 for G06. Released step 320. |
| G07 | 7B | Same mixture and update groups | 20,000 | 16 / 12 | 320 | 710/1,536 exact vs 665 for G06. Released step 240. |

[Go FIM v0.2.0](../go-v0.2.0.md) reports the matched G06 comparisons on the newer validation panel. The earlier 582-gap results use a different denominator.

## Markdown · 9 earlier fits

The original editor panel has 120 cases. Usability includes manually reviewed alternatives. The earlier-copy count covers incorrect matches to text above the cursor. See [early results and limitations](../results.md#markdown).

| Fit | Base | Data or intervention | Rows | Rank / layers | Steps | Outcome and decision |
|---|---|---|---:|---:|---:|---|
| md-002 | 1.5B | Original Markdown pilot | 6,000 | 8 / 8 | 48 | 80/120 usable, tied with base. Wrong earlier matches rose from four to eight. Kept for routing checks. |
| md-003 | 1.5B | Replaced 690 direct retrieval examples | 6,000 | 8 / 8 | 48 | 81/120 usable. The same eight wrong earlier matches remained. |
| M04 | 1.5B | Expanded paired examples | 8,400 | 8 / 8 | 96 | 88/120 usable, eight wrong earlier matches. Established a comparison for M05. |
| M05 | 1.5B | Replaced 109 retrieval examples | 8,400 | 8 / 8 | 96 | 88/120 usable, eight wrong earlier matches. No improvement on copying. |
| M06 | 1.5B | M04 plus 900 pairs, greater rank and depth | 10,200 | 16 / 12 | 120 | 88/120 usable, five wrong earlier matches. Selected for transfer to 7B. |
| M07 | 1.5B | M06 with a margin loss | 10,200 | 16 / 12 | 120 | 88/120 usable, five wrong earlier matches. Retained the simpler M06 objective. |
| MD7 | 7B | M06 recipe on the larger base | 10,200 | 16 / 12 | 120 | 97/120 usable. Its advantage disappeared on a long-context diagnostic. |
| MD8 | 7B | More long contexts and prose | 12,600 | 16 / 12 | 144 | 98/120 usable. Improved exact answers on a separate long panel from 23 to 52 of 120. Still guessed missing facts. |
| MD9 | 7B | More natural writing and 720 explicit stops | 14,548 | 16 / 12 | 156 | 101/120 usable. Kept as a reuse reference. Only 21/120 supported and unsupported pairs both succeeded. |

**M07 and MD7 are different fits.** MD7 used M06’s ordinary token loss. MD9’s original paired check used an empty server stream as a proxy for stopping. Later studies captured the first token directly.

## Markdown · 8 Corpus v2 and follow-up fits

The table uses fixed endpoints to compare interventions. The R2 behavioral selector chose step 23 for each arm. R3 selection required at least 123 visible offers on 144 supported prompts. See [checkpoint rules](evaluation.md) and [paired results](markdown.md).

| Fit | Base | Data or intervention | Rows | Rank / layers | Steps | Endpoint outcome and decision |
|---|---|---|---:|---:|---:|---|
| R1 | 7B | `decisions-6k` | 6,000 | 16 / 12 | 92 | 78/880 regular exact. Investigated short answers after MD9 scored 101. |
| R2 Long | 7B | `matched-long` | 6,000 | 16 / 12 | 92 | 61/180 short exact. Control for target length. |
| R2 Short | 7B | `matched-short`, 240 targets changed | 6,000 | 16 / 12 | 92 | 65/180 short exact. Both arms scored 19/72 on two-token answers. |
| R2 Compose | 7B | Components of an identifier supplied | 6,000 | 16 / 12 | 92 | 65/120 complete reuse pairs. Kept as a comparator. |
| R2 Retrieve | 7B | Complete identifier supplied in 216 changed prompts | 6,000 | 16 / 12 | 92 | 65/120 complete reuse pairs. No gain over Compose. |
| R3 Mixed | 7B | Mixed stop contexts, full depth | 6,000 | 16 / 28 | 92 | 39/144 supported exact, 70 false silences. Retrospective coverage rule chose base. |
| R3 A | 7B | Mixed data, attention only | 6,000 | 16 / 12 | 92 | 22/144 supported exact, 58 false silences. Coverage rule chose base. |
| R3 B | 7B | Intact partners replaced 216 unresolved prompts | 6,000 | 16 / 28 | 92 | 62/144 supported exact, 17 false silences. Selected step 92, but it guessed on 127/144 unresolved prompts. |

## Markdown · 10 R4 fits

[Results and aggregate evidence](r4/README.md) · [Inventory](corpus-v2.md#which-selections-have-been-trained)

All five rows represent two completed fits each, initialized at 702 and 1702. All used 7B, 8,232 examples, rank 16 across 28 layers and 104 updates. The original 702 Paired and ten fits preceded eight new fits. The three paused ten objective variants are excluded from the total.

| Fit | Supported exact /480 at 104 | Triples /240 | Secondary choice |
|---|---:|---:|---|
| Paired | 318 / 321 | 4 / 6 | 104 / 104 |
| ten | 302 / 301 | 16 / 16 | Neither |
| Paired Weight5 | 281 / 288 | 15 / 17 | Neither |
| Paired Binary | 288 / 291 | 15 / 18 | Neither |
| Paired Rank | 280 / 294 | 13 / 19 | Neither |

## Markdown · 2 R5 fits

R5 used the [R4-public Paired](../r4-public.md) mixture with revised factual prompts and a different order for selected stops. Both sizes used seed 702, with one fit per size. For 7B the factual selector chose step 104 (335/480 supported answers exact). We chose step 78 from the same fit for the [writing release](../markdown-7b.md#why-step-78).

| Fit | Base | Data or intervention | Rows | Rank / layers | Steps | Outcome and decision |
|---|---|---|---:|---:|---:|---|
| R5 | 1.5B | Matched source and subject changes, seed 702 | 8,232 | 16 / 28 | 104 | [Step 52](../markdown-1.5b.md#why-step-52) gave 94 useful suggestions on 120 writing prompts but guessed on 72/72 unresolved field prompts. |
| R5 | 7B | Matched source and subject changes, seed 702 | 8,232 | 16 / 28 | 104 | Step 78 gave 100 useful suggestions on 120 writing prompts but guessed on 68/72 unresolved field prompts. |
