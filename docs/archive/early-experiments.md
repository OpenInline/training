# Go and Markdown FIM experiments

For current results and downloads see [Go FIM v0.3.0](../models/go/v0.3.0.md), [Java FIM v0.1.0](../research/java/completion-boundaries.md) and [Markdown FIM v0.2.0](../models/markdown/v0.2.0.md). For G06 results and downloads see [Go FIM 1.5B v0.1.0](../models/go/v0.1.0-1.5b.md) and [Go FIM 7B v0.1.0-rc1](../models/go/v0.1.0-rc1-7b.md). For subsequent Markdown studies see [MD9 through R3](../research/markdown/completion-quality.md), the [R4 comparisons](../research/markdown/r4/README.md) and the R5 writing releases for [1.5B](../models/markdown/v0.1.0-rc1-1.5b.md) and [7B](../models/markdown/v0.1.0-rc1-7b.md).

The [experiment registry](../research/experiments.md) lists all completed fits. See [Go deployment](../research/go/deployment.md) for the separate official oMLX measurements.

## Historical setup

This page preserves the original comparisons. The Go experiments below predate the 100 replacements. To reproduce their original 20,000-example selection, use [the G04 snapshot](https://github.com/OpenInline/training/tree/3669bb2fb2bde3f649c61d3a9c322238a3e95353).

These are experimental results from one Mac Studio with 256 GB of unified memory. Compare routes on the same server and hardware. Real-world acceptance rates, other hardware, concurrent routing and prompt caching remain open questions.

We trained FP32 LoRA factors on frozen BF16 Qwen2.5-Coder Base weights. The evaluation used separate Q8 bases with unmerged adapters on a local development build of oMLX supporting per-request LoRA selection. Requests were serial, temperature zero, caching disabled. We used [OpenInline at 806af52](https://github.com/OpenInline/OpenInline/tree/806af5213821e10961d5159f54972cfdbfa97b2f), responsive context and no cross-file snippets. Within each fit, the lowest validation loss won, including the initial base. The [Go](../../configs/go-20k.toml) and [Markdown](../../configs/markdown-10k.toml) optimizer configurations apply to both sizes. Earlier variants below are historical comparisons.

## Go

We reserved the final 582 gaps from 184 repositories before comparing candidates. Each route received identical prompts. Equality after formatting uses gofmt on the completed source file. Parseable files can still fail to compile or behave incorrectly.

| Route | Exact /582 | Equal after gofmt | Parseable | Median / p95 |
|---|---:|---:|---:|---:|
| 1.5B base | 221 | 230 | 496 | 157 / 467 ms |
| Earlier 1.5B pilot A | 248 | 259 | 507 | 83 / 247 ms |
| **1.5B G04** | **276** | **289** | **547** | 85 / 195 ms |
| 7B base | 303 | 316 | 534 | 310 / 1,031 ms |
| **7B Go** | **339** | **351** | **566** | 250 / 488 ms |

G04 improved exact matches over A by 4.81 percentage points. The 7B adapter improved over its base by 6.19 points. Approximate 95% intervals were +2.39 to +7.42 and +3.61 to +8.81 points respectively, resampling whole projects in 10,000 paired bootstrap draws. These intervals describe variation across projects in this split. They do not capture training-seed variation or possible exposure during base pretraining.

### Editor behavior and latency

The following existing benchmarks informed exploration. All 107 behavioral cases produced stable text across three passes on each route. The timely column counts confirmed successes with median request latency at or below 250 ms. The last latency column covers all 512 editor cases. HumanEval-X uses the 146 eligible Go cases out of 164.

| Route | Exact /512 | Confirmed /107 | Timely /107 | HumanEval-X /146 | Editor median / p95 |
|---|---:|---:|---:|---:|---:|
| 1.5B base | 232 | 48 | 45 | 129 | 158 / 463 ms |
| Pilot A | 256 | 53 | 53 | 131 | 82 / 189 ms |
| G04 | 272 | 54 | 54 | 128 | 84 / 182 ms |
| 7B base | 270 | 61 | 10 | 138 | 311 / 1,062 ms |
| 7B Go | 313 | 68 | 30 | 139 | 253 / 459 ms |

Confirmed passes are lower bounds. In table order, the editor grader left 1, 0, 1, 2 and 1 cases unresolved. Each 1.5B route had one unresolved HumanEval-X case. Unresolved cases remain in the denominators. The functional grader reused existing verdicts for identical task, insertion and error records. See the [evaluation guide](../evaluation/benchmarks.md) for the underlying tests.

G04 gained only one confirmed behavioral case over A and lost three HumanEval-X passes. Failures included returning nil slices instead of empty slices. 7B Go had more confirmed successes overall, but fewer arrived within 250 ms. At 400 ms, 60 arrived in time. An exploratory replay with 1,024 prefix and 512 suffix characters gave 64 successes with 50 within 250 ms on 7B. G04 fell to 49 successes at that setting. Those context variants were tested on the same cases.

### Go training decisions

| 1.5B run | Rows | Rank / layers | Selected / planned updates | Validation loss | Development exact /257 |
|---|---:|---:|---:|---:|---:|
| Pilot A | 6,000 | 8 / 8 | 48 / 48 | 0.4602 | 119 |
| G01 | 6,000 | 8 / 8 | 96 / 96 | 0.4399 | 124 |
| G02 | 12,000 | 8 / 8 | 192 / 192 | 0.4280 | 126 |
| G03 | 20,000 | 8 / 8 | 320 / 320 | 0.4201 | 127 |
| G04 | 20,000 | 16 / 12 | 320 / 320 | 0.3986 | 131 |
| G05 | 24,000 | 16 / 12 | 320 / 384 | 0.3992 | 128 |

G03 and G04 shared the same ordered data. G04 increased both rank and depth. G05 changed several factors together, including sampling more blocks, shortening context on some examples and lowering peak learning rate. It did not improve the behavioral block count. Scaling G04 to 75% strength and blending it equally with A each produced 53 confirmed behavioral passes. We transferred G04 to 7B, reaching 0.3120 validation loss at update 320.

## Markdown

Each quality run used 120 editor cases and an additional 42 stopping probes. There were three timed passes and one full-stream sweep. The first timed insertion determined the grade. Usable includes exact and contextually appropriate alternate answers. An AI assistant reviewed alternatives in context and reused reviews only for the same case and text hash. Review was unblinded and subjective. All 120 quality insertions were stable for each route.

| Route | Exact /120 | Usable /120 | Useful earlier matches | Wrong earlier matches | Stopping /42 | Median / p95 |
|---|---:|---:|---:|---:|---:|---:|
| 1.5B base | 53 | 80 | 22 | 4 | 23 | 86 / 89 ms |
| Earlier md-003 | 59 | 81 | 24 | 8 | 23 | 26 / 89 ms |
| **1.5B M06** | 66 | 88 | 27 | 5 | 28 | 26 / 44 ms |
| 7B base | 61 | 91 | 25 | 1 | 25 | 143 / 207 ms |
| **7B Markdown** | 72 | 97 | 30 | 2 | 26 | 56 / 108 ms |

M06 reduced harmful copying compared with md-003. Both selected adapters made more wrong earlier matches than their respective base. The 7B adapter repeated the old meeting preparation interval and substituted the control group size for the treatment group size. Both selected adapters recommended overwriting an archive in a warning intended to prevent data loss. Review suggestions before accepting them.

### Markdown training decisions and paired checks

| Route | Training rows | Validation loss | Usable /120 | Wrong copies | Earlier challenge /144 |
|---|---:|---:|---:|---:|---:|
| M04 | 8,400 | 2.3155 | 88 | 8 | 114 |
| M05 | 8,400 | 2.3140 | 88 | 8 | 117 |
| M06 | 10,200 | 2.1036 | 88 | 5 | 129 |
| M07 | 10,200 | 2.1061 | 88 | 5 | 127 |
| 7B Markdown | 10,200 | 1.8065 | 97 | 2 | 140 |

M04 and M05 differed at 109 positions that replaced targeted retrieval with transformation tasks. Removing these examples did little for copying. M06 added 900 pairs to M04, increased rank from 8 to 16 and depth from 8 to 12, and used 120 updates instead of 96. M07 added a margin loss at the first differing token of paired completions. It did not improve editor usability or copying. M06 and its 7B transfer both selected update 120.

We fixed the selected recipe before evaluating a second diagnostic. Each of 72 pairs requires different answers. Templates repeat, so these are stress tests. An exact answer can be stricter than a useful insertion.

| Route | New exact /144 | Both correct /72 | Exact with unrelated prefix /144 |
|---|---:|---:|---:|
| 1.5B base | 44 | 13 | 39 |
| md-003 | 44 | 13 | — |
| M06 | 52 | 12 | 50 |
| 7B base | 35 | 12 | 62 |
| 7B Markdown | 79 | 25 | 60 |

One exploratory replay prepended the same 2,037-character unrelated document containing competing facts. The 7B advantage disappeared. Length, style and distractions changed together. The 7B adapter also got only four of 24 quantity-versus-percentage cases right on the shorter panel. More varied reports and longer, multi-section notes deserve priority in a follow-up.

## Scope

The same-size Go and Markdown adapters could be registered together in the development server. All 96 serial switching checks matched independent captures after editor processing. This does not test concurrent requests. We also verified that standard PEFT on CPU could load the four selected adapters and recover the saved factors byte for byte. The repository contains no weights. The [data review](../datasets/provenance.md) documents remaining distribution questions.
