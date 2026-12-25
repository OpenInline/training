# Experiment registry

[Research findings](findings.md) · [Later schedules](#later-studies) · [Training hardware](../getting-started/hardware.md) · [Dataset inventory](../datasets/corpus-v2.md) · [Deployment benchmarks](go/deployment.md)

| Language | Current release | Selected checkpoint |
|---|---|---|
| Go | [1.5B v0.4.0](../models/go/v0.4.0.md) · [7B v0.3.0](../models/go/v0.3.0.md) | G09-C main step 320 at 1.5B, G08 wide step 320 at 7B |
| Java | [v0.2.0](../models/java/v0.2.0.md) | [J5 wide with practice](java/evidence-practice.md#why-step-240), step 240 at both sizes |
| Markdown | [v0.2.0](../models/markdown/v0.2.0.md) | R8 T78 at 1.5B, B104 at 7B |
| Rust | [v0.1.0](../models/rust/v0.1.0.md) | RS2-B main step 320 at 1.5B, [step 160 at 7B](../models/rust/v0.1.0.md#why-step-160-at-7b) |
| TypeScript | [v0.1.0](../models/typescript/v0.1.0.md) | TS2 main step 80 at both sizes, with [separate JavaScript transfer results](../models/typescript/v0.1.0.md#javascript-and-jsx) |

The [Go](../models/go/README.md), [Java](../models/java/README.md) and [Markdown](../models/markdown/README.md) histories retain the earlier versions. The [later schedules](#later-studies) include J5 and the other studies behind the current releases.

## Go models trained from scratch

These December 19–25, 2026 studies use a separate tokenizer, architecture and editor protocol. They sit outside the adapter counts below. The [checkpoint ledger](go/scratch/checkpoints.csv) distinguishes intermediate saves and weight averages from additional fits.

| Study | Question | Findings |
|---|---|---|
| Go50 P0–P13 | How do token order, cursor placement and intact examples affect learning? | [Pilots and transfer](go/scratch/go50.md) |
| Go50 R1–R5 | Can the model use visible declarations and stop correctly? | [Rebuild and continuation tests](go/scratch/go50.md) · [R4 comparisons](go/scratch/finishes.csv) |
| Go50 R6, Go100 R1, Go250 R1 | What changes with capacity at fixed exposure? | [Rate screens and full trajectories](go/scratch/README.md) |
| Go100 R2-A/B/C and R3 | Does changing call practice, order or local evidence help? | [Interventions and cooldown](go/scratch/calls.md) |
| Go250 follow-ups | Do paired examples transfer to natural calls on two training systems? | [Studio continuations, CUDA retry and weight averages](go/scratch/calls.md) |

## Reading the tables

The first ledger covers 50 completed fits through G07, J4 and R5. [Later schedules](#later-studies) include shared warm-ups and continuations. Counting them as independent fits would overstate the evidence.

These 50 fits started from Qwen2.5-Coder Base. Rows count training examples, including explicit stops where present. Rank / layers gives the LoRA rank and number of final decoder blocks. Alpha was twice the rank. All fits targeted attention Q/K/V/O. In these first 50 fits, the 28-layer runs also targeted MLP gate, up and down projections. These fits used microbatches of two. Through R3 all used seed 702. R4 varied initialization while fixing the update order.

Steps are completed optimizer updates. The outcome names the panel or denominator because the studies used different tasks and checkpoint rules. Compare models within a panel. An exact match, a reviewed usable answer and a confirmed behavioral pass measure different things. Checkpoint sweeps, discarded trials, adapter blends, conversions and replays do not add fits.

## Go · 14 fits

The [pilot](../archive/go-pilot.md) compared A–D after fusion and 8-bit conversion. Later [development comparisons](../archive/early-experiments.md#go-training-decisions) used separate adapters. Through G06, 257 development gaps guided selection and 582 regression gaps tracked changes. G07 used separate validation panels.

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
| G06 | 1.5B | Replaced 100 gaps after source review | 20,000 | 16 / 12 | 320 | 280/582 exact. Released as [v0.1.0](../models/go/v0.1.0-1.5b.md). |
| G06 | 7B | Same revised selection | 20,000 | 16 / 12 | 320 | 345/582 exact. Released as [v0.1.0-rc1](../models/go/v0.1.0-rc1-7b.md). |
| G07 | 1.5B | Match G06 target lengths with 18,063 public FIM gaps and 1,937 retained rows | 20,000 | 16 / 12 | 320 | 574/1,536 exact vs 538 for G06. Released step 320. |
| G07 | 7B | Same mixture and update groups | 20,000 | 16 / 12 | 320 | 710/1,536 exact vs 665 for G06. Released step 240. |

[Go FIM v0.2.0](../models/go/v0.2.0.md) reports the matched G06 comparisons on the newer validation panel. The earlier 582-gap results use a different denominator.

## Java · 7 completed fits

The [J1–J4 studies](java/completion-boundaries.md) used public Java training excerpts with source-backed edits. The [later schedules](#later-studies) include J5. All figures below refer to editor-visible matches unless marked raw. J1 and J2 have separate confirmation panels. The J3 and J4 results below are development comparisons. The J1 repair continued from an adapter. J3-B and J4-A paused at 160. None of those three adds a completed fit from Base.

| Fit | Base | Data or intervention | Rows | Rank / layers | Steps | Outcome and decision |
|---|---|---|---:|---:|---:|---|
| J1 | 1.5B | Natural gaps and 1,500 short identifiers | 20,000 | 16 / 12 | 320 | Step 160 scored 546/1,482 natural matches on confirmation, up from 474 for base. |
| J1 | 7B | Same selection at larger size | 20,000 | 16 / 12 | 320 | Step 240 scored 648/1,482 on confirmation, up from 577. Incorrect self-comparisons blocked promotion. |
| J2-A | 1.5B | Added Boolean literals, nulls and constants | 20,000 | 16 / 12 | 320 | Step 160 matched 191/488 natural edits. B320 advanced to confirmation. |
| J2-B | 1.5B | Also target 336 comparison operands | 20,000 | 16 / 12 | 320 | On confirmation, step 320 matched 240/288 comparisons but missed the terminal null threshold. |
| J3-A | 1.5B | Select 2,880 replacements using teacher and student behavior | 20,000 | 16 / 12 | 320 | Step 320 matched 44/50 supplemental terminal nulls but produced six incorrect self-comparisons on the primary panel. |
| J4-B | 1.5B | Retain 960 null cases and add 600 boundary examples | 20,000 | 16 / 12 | 320 | Step 160 stopped correctly on 80/80 terminal nulls. Released step 160 in v0.1.0. Both later checkpoints repeated two long sequences. |
| J4-B | 7B | Repeat the same 20,000 rows and update order at 7B | 20,000 | 16 / 12 | 320 | Step 320 matched 238/488 natural and 189/216 operand edits. Released step 320 in v0.1.0 with a remaining repetition issue. See the [checkpoint comparison](java/completion-boundaries.md). |

## Markdown · 9 earlier fits

The original editor panel has 120 cases. Usability includes manually reviewed alternatives. The earlier-copy count covers incorrect matches to text above the cursor. See [early results and limitations](../archive/early-experiments.md#markdown).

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

The table uses fixed endpoints to compare interventions. The R2 behavioral selector chose step 23 for each arm. R3 selection required at least 123 visible offers on 144 supported prompts. See [checkpoint rules](../evaluation/checkpoint-selection.md) and [paired results](markdown/completion-quality.md).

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

[Results and aggregate evidence](markdown/r4/README.md) · [Inventory](../datasets/corpus-v2.md#which-selections-have-been-trained)

All five rows represent two completed fits each, initialized at 702 and 1702. All used 7B, 8,232 examples, rank 16 across 28 layers and 104 updates. The original 702 Paired and ten fits preceded eight new fits. The three paused ten objective variants are excluded from the total.

| Fit | Supported exact /480 at 104 | Triples /240 | Secondary choice |
|---|---:|---:|---|
| Paired | 318 / 321 | 4 / 6 | 104 / 104 |
| ten | 302 / 301 | 16 / 16 | Neither |
| Paired Weight5 | 281 / 288 | 15 / 17 | Neither |
| Paired Binary | 288 / 291 | 15 / 18 | Neither |
| Paired Rank | 280 / 294 | 13 / 19 | Neither |

## Markdown · 2 R5 fits

R5 used the [R4-public Paired](../training/recipes/markdown-r4.md) mixture with revised factual prompts and a different order for selected stops. Both sizes used seed 702, with one fit per size. For 7B the factual selector chose step 104 (335/480 supported answers exact). We chose step 78 from the same fit for the [writing release](../models/markdown/v0.1.0-rc1-7b.md#why-step-78).

| Fit | Base | Data or intervention | Rows | Rank / layers | Steps | Outcome and decision |
|---|---|---|---:|---:|---:|---|
| R5 | 1.5B | Matched source and subject changes, seed 702 | 8,232 | 16 / 28 | 104 | [Step 52](../models/markdown/v0.1.0-rc1-1.5b.md#why-step-52) gave 94 useful suggestions on 120 writing prompts but guessed on 72/72 unresolved field prompts. |
| R5 | 7B | Matched source and subject changes, seed 702 | 8,232 | 16 / 28 | 104 | Step 78 gave 100 useful suggestions on 120 writing prompts but guessed on 68/72 unresolved field prompts. |

## Later studies

A stage can start from an earlier adapter and feed several experiments. This ledger records completed schedules separately so that a shared warm-up never counts as several new fits from Base. Counts exclude validation and refer to presentations per stage. The [R6–R8 comparison](markdown/practice-and-rehearsal.md) and [G08 comparison](go/adapter-architecture.md) report outcomes on reused development data.

| Study | Size | Completed schedules | Presentations per schedule | Updates per schedule |
|---|---|---|---:|---:|
| R6 | 1.5B | A source-only, B teacher-selected | 8,232 | 104 |
| R7 regular | 1.5B | A and L control, B more stops, C and D auxiliary losses | 8,232 | 104 |
| R7 practice | 1.5B | P ordered, J and N shuffled | 18,432 | 192 |
| R7 after practice | 1.5B | E after P, F after J, M after N | 8,232 | 104 |
| R7 with rehearsal | 1.5B | G and H after J, R after N | 9,896 | 104 |
| R7 practice | 7B | W shuffled | 18,432 | 192 |
| R7 regular | 7B | Y from Base, X after W | 8,232 | 104 |
| R7 with rehearsal | 7B | Z after W | 9,896 | 104 |
| R8 full rehearsal | 1.5B and 7B | T after J and A after W respectively | 9,896 | 104 |
| R8 half rehearsal | 7B | B after W | 9,064 | 104 |
| G08 | 1.5B | Control, depth and wide at two initializations, double rank and two distillation runs at one | 20,000 | 320 |
| G08 | 7B | Wide, initialization 702 | 20,000 | 320 |
| [J5 architecture](java/evidence-practice.md#what-changed) | 1.5B | Control, depth and wide at initialization 702 | 20,000 | 320 |
| J5 practice comparison | 1.5B | Practice at 702, original wide and practice at 1702. Reused the 702 wide control above. | 20,000 | 320 |
| J5 practice | 7B | Wide with practice at initialization 702 | 20,000 | 320 |
| G09 first stage | 1.5B | Ordinary at two initializations, specialist parent shared by A, B and D | 2,500 | 40 |
| G09 main | 1.5B | C at two initializations, A at one | 20,000 | 320 |
| G09 midpoint | 1.5B | B and D stopped after half the schedule | 10,030 | 160 |
| G09-C first stage | 7B | Ordinary, initialization 702 | 2,500 | 40 |
| G09-C main | 7B | Full continuation, kept G08 for release | 20,000 | 320 |
| RS2-B warm-up | 1.5B and 7B | Shared parent per size, including 1,000 original exercises | 2,500 | 40 |
| RS2-B main | 1.5B and 7B | Full schedule at each size, including 2,100 original exercises | 20,000 | 320 |
| TS2 warm-up | 1.5B and 7B | Shared with TS1 at 1.5B, fresh warm-up at 7B | 2,500 | 40 |
| TS2 main | 1.5B and 7B | Through the second save, including 960 original exercises | 9,984 | 160 |

The [Rust release](../models/rust/v0.1.0.md) used the full main stage at 1.5B. At 7B the selected step 160 used 10,014 main examples, including 1,050 original exercises. The table counts the complete schedules behind these releases.

[TypeScript v0.1.0](../models/typescript/v0.1.0.md#why-step-80) uses the earlier save at both sizes. Through step 80 each main stage used 4,980 rows including 480 exercises. The separate [JavaScript and JSX comparison](../models/typescript/v0.1.0.md#javascript-and-jsx) reused these weights.

### Python and Rust development follow-ups

| Study | Size | Main updates | Decision |
|---|---|---:|---|
| [PY1 and PY2](python-and-rust.md#python) | 1.5B | 160 | Targeted practice improved factual answers, but both seeds lost intact stops. |
| [PY3](python-and-rust.md#python) | 1.5B | 160 | Keep B as the development reference. C reduced one error count without improving the score. |
| [RS3](python-and-rust.md#rust) | 1.5B | 160 | Use B as a control for supported facts. C and D gave up too many offers. |
| [RS4](python-and-rust.md#rust) | 1.5B | 160 | E lost explicit overrides in both seeds. F improved missing stops at a cost to coverage. |

### Related comparisons

[Shared adapter serving](runtime.md) compares static, shared and fused deployments and separates first visible text from decode speed. These measurements added no fits.

[Extra Go practice](go/ordinary-practice.md) compares ordinary and specialist examples, the two 1.5B initializations and the 7B transfer.

In R7, L, N, M and R repeated A, J, F and G respectively at initialization 1702. R8 used the 702 parents. The T78 checkpoint was selected from a completed 104-update second stage. For G08 the first control is a reproduction of G07. The second seed changed initialization and kept the training order fixed.

---

[Documentation](../README.md) · [Research](README.md) · [Reproducibility](../reference/reproducibility.md)
