# Java completion studies

**The difficult decision is often where to stop.** Consider two illustrative insertions after `if (node == `. One condition needs only `null` before the existing closing parenthesis. Another needs `null || node.isEmpty()`. Always stopping after `null` fixes the first case at the cost of the second. Scoring the first token alone would miss the distinction.

**Java FIM v0.1.0** uses J4-B. The [1.5B collection](https://huggingface.co/collections/OpenInline/openinline-java-fim-15b-6b22089f54f0c61b2a9d6ec0) uses step 160 and the [7B collection](https://huggingface.co/collections/OpenInline/openinline-java-fim-7b-6b2208a058650957d6c0ee15) uses step 320. Both include a LoRA, fused BF16, MLX 8-bit and 4-bit, and GGUF Q8_0 and Q4_K_M. The training selections and raw captures remain private.

The [public FIM dataset](../../datasets/openinline-fim.md) supplies the source gaps. We built a separate 20,000-row mixture for each data recipe. The original Java 20k subset remains untested.

## How the training set changed

Each full fit started from Qwen2.5-Coder Base in BF16. We trained rank-16 adapters with alpha 32 on the query, key, value and output projections of the final 12 layers. Each plan used 20,000 examples, microbatches of two, seed 702, 320 updates and loss validation on 512 examples every 80 updates. The development screens used serial greedy MLX 8-bit inference. Replaying the same generated chunks through the editor separates model behavior from display rules.

| Study | What changed | What we learned |
|---|---|---|
| J1 | Narrow 1,500 source gaps to identifiers of one to three tokens. | Exact natural insertions improved on confirmation from 474 to 546 of 1,482 at 1.5B and from 577 to 648 at 7B. The 7B model also produced incorrect self-comparisons on 19 of 27 synthetic Boolean prompts with later evidence. |
| J2 | A adds Booleans, nulls and named constants to short identifiers. B also targets 336 comparison operands. | On 999 separately reserved cases, B320 raised comparison matches from 220 to 240 of 288 against J1. It scored 87/96 on terminal nulls against a minimum of 89. All nine misses appended another condition. |
| J3 | Use teacher and student outputs to select 2,880 replacements in J2-B. Compare ordinary token loss with an extra stop objective at the midpoint. | The plain objective reached 44/50 terminal checks on the supplemental panel at step 320, up from 38 for J2-B. It also produced more incorrect self-comparisons on the primary panel. |
| J4 | Keep the 960 J3 terminal and continuing null examples. Arm B also adds 600 short identifier, method chain and string expression examples. | At 1.5B, step 160 stopped correctly on all 80 terminal nulls. Later checkpoints lost three and produced two severe loops. |

A short continuation of J1 1.5B gained seven Boolean matches on the 128-case development panel. Three flagged self-comparisons persisted. Lowering the strength of the 7B adapter removed some faulty suggestions without turning them into correct answers. Neither intervention replaced the original reference.

## How teachers informed J3

We used Qwen2.5-Coder-32B Base as a fill-in-the-middle teacher on 1,000 initial and 10,000 additional training-source gaps. On the additional 10,000, the teacher matched 7,059 visible insertions, J2-B matched 5,867 and the unadapted 1.5B base matched 5,729. The teacher solved 1,109 cases missed by both smaller models. It also stopped immediately after `null` on 289 of 1,088 compound conditions, compared with 243 for J2-B.

The 2,880 replacements came from both rounds. Each selection used the original source span. The teacher's output was evidence for choosing a row. We kept cases the student already handled, including some where the teacher failed.

| Source match after editor replay | Selected rows |
|---|---:|
| Teacher only, both smaller models missed | 1,130 |
| Teacher and 1.5B base, J2-B missed | 388 |
| J2-B matched and teacher missed | 333 |
| J2-B and teacher both matched | 1,029 |

The [Markdown mining study](../teacher-assisted-selection.md) asks a related question with chat teachers, explicit evidence checks and intact-text partners. The Java teacher saw raw code gaps. The two accuracy measures have different meanings.

## J4-B at 1.5B

| Development measure | J2-B 320 | J4-B 160 | J4-B 240 | J4-B 320 |
|---|---:|---:|---:|---:|
| Validation loss | — | 0.41314 | 0.40958 | 0.40930 |
| Natural exact /488 | 191 | 193 | 192 | 190 |
| Short identifier exact /90 | 76 | 78 | 78 | 77 |
| Boolean exact /128 | 106 | 107 | 107 | 108 |
| Operand exact /216 | 191 | 197 | 192 | 193 |
| Raw stop after the required null /80 | 74 | 80 | 77 | 77 |
| Full-file parse errors /893 | 7 | 10 | 8 | 7 |
| Severe visible repetition flags | 1 | 0 | 2 | 2 |
| Additional boundary probes exact /208 | 135 | 141 | 140 | 139 |
| Premature stops in compound checks /50 | 7 | 9 | 8 | 8 |

The 1,222 primary prompts include overlapping slices. The 208 additional probes share source owners with the primary set. Do not add these denominators. The original pinned editor and OpenInline 0.10.1 agreed on the displayed outputs for these four checkpoints.

**Step 160 was the preferred development candidate.** The final checkpoint repaired three parse errors relative to 160. It also produced two long repeated strings that the editor displayed. On missing-information checks, none of the four checkpoints stopped immediately on any of the 72 prompts. Better stopping after a particular Java literal did not generalize to detecting absent evidence.

## J4-B at 7B

We repeated the 20,000-example B recipe and update order at 7B, with 277,254 supervised positions including end tokens. The fit took 71 minutes and 22 seconds including setup and validation. The current editor replay changed one unadapted base response relative to the pinned replay, with no change in exactness or visibility. All figures below use OpenInline 0.10.1.

| Development measure | 7B base | J1 step 240 | J4-B 80 | J4-B 160 | J4-B 240 | J4-B 320 |
|---|---:|---:|---:|---:|---:|---:|
| Natural visible exact /488 | 213 | 235 | 231 | 233 | 233 | 238 |
| Natural raw exact /488 | 39 | 155 | 156 | 158 | 158 | 160 |
| Short identifiers /90 | 80 | 84 | 82 | 84 | 84 | 84 |
| Boolean /128 | 110 | 102 | 112 | 112 | 114 | 114 |
| Operand /216 | 176 | 171 | 188 | 190 | 188 | 189 |
| Full-file syntax errors /893 | 36 | 12 | 10 | 11 | 9 | 9 |
| Incorrect self-comparisons in prompt windows /1,222 | 1 | 13 | 6 | 0 | 3 | 2 |
| Severe visible repetitions /1,222 | 3 | 1 | 1 | 2 | 1 | 1 |
| Additional boundary probes exact /208 | 149 | 129 | 155 | 155 | 151 | 154 |
| Premature bare null /50 compound probes | 5 | 2 | 3 | 3 | 4 | 2 |

We chose **7B step 320** for regression review. Relative to 240 it gained five natural matches and lost none, matched the lowest syntax error count and stopped too early on two fewer compound conditions. It still suggested repeated null arguments in one case. We found two incorrect self-comparisons in the prompt windows and none in the clean full-file check. Wrong Boolean literals rose from four on J1 to six, outside the earlier J2 tolerance. The answer depended on a later fact on 72 controlled prompts. The final adapter matched 18, down from 27 for base. Both offered text on all 72 missing-information prompts.

The same recipe led to different checkpoint choices at the two model sizes. Lower validation loss alone would have selected the last checkpoint at both sizes. In both comparisons, preserving the editor's raw and displayed answers helped reveal how much of the score came from stopping rules.

## How do the selected checkpoints compare with base?

After choosing each checkpoint, we reused two previously scored panels to check for regressions. The first contains 2,127 requests from the J1 study. The second contains 999 supported insertions from the J2 study. These are historical checks. The earlier use of both panels means this comparison cannot establish independent generalization.

| Panel and measure | 1.5B base | J4-B 1.5B step 160 | 7B base | J4-B 7B step 320 |
|---|---:|---:|---:|---:|
| J1 natural /1,482 | 474 | 546 | 577 | 646 |
| J1 short identifiers /225 | 172 | 195 | 196 | 208 |
| J1 evidence-supported /144 | 39 | 23 | 84 | 76 |
| J1 unwanted intact offers /68 | 18 | 7 | 10 | 4 |
| J1 full-file parse errors /1,911 | 187 | 35 | 102 | 21 |
| J1 severe visible repetitions /2,127 | 22 | 2 | 9 | 2 |
| J2 natural /391 | 139 | 155 | 182 | 191 |
| J2 short identifiers /96 | 82 | 87 | 90 | 92 |
| J2 Boolean /224 | 177 | 173 | 187 | 186 |
| J2 comparisons /288 | 232 | 243 | 251 | 254 |
| J2 terminal null /96 | 90 | 90 | 89 | 93 |
| J2 full-file parse errors /999 | 41 | 7 | 26 | 4 |
| J2 severe visible repetitions /999 | 1 | 2 | 0 | 0 |

For 1.5B the first natural panel had 96 gains and 24 losses against base. The paired improvement was 4.86 percentage points with a 95% owner-bootstrap interval of 3.47 to 6.35. The second had 18 gains and two losses. Both natural estimates favored the adapter. On the second panel it also created two long visible loops and removed a different base loop. The net rate alone misses that trade-off.

The larger candidate avoided both loops on the second panel, though it still repeated null arguments on the first. On the 72 missing-evidence prompts in the first panel, every tested route offered text. Better syntax, shorter completions and fewer insertions at intact cursors provide limited information about whether a model can infer what the document actually supports.

## Choosing a format

Start with the LoRA on an unmodified base if you switch languages. For a standalone model, prefer MLX 8-bit or GGUF Q8_0 when memory allows. Check the individual cards before choosing a smaller build. Both MLX 4-bit models have weaknesses around terminal nulls.

On 959 supported requests, [7B GGUF Q4_K_M](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Java-FIM-GGUF/tree/v0.1.0) matched 634 references versus 621 for the same-size Q4 base. Within that total, exact answers on the 144 constructed evidence questions fell from 84 to 68. Across the full 1,099 requests we also saw 18 additional self-comparison flags, all on constructed prompts. For code that depends on distinguishing two operands or locating a later fact, compare with base. A syntactically valid suggestion can still be wrong.

## Limits

J3 and J4 changed which source locations the model saw and how they were scheduled. The J4 midpoint compares the two arms under a shared schedule. Earlier studies used different schedules. We cannot attribute every difference to teacher selection. Development results guide checkpoint choice. They do not substitute for independent evaluation or establish that a checkpoint is ready for distribution.

[Experiment registry](../experiments.md) · [Evaluation protocol](../../evaluation/checkpoint-selection.md) · [Corpus inventory](../../datasets/corpus-v2.md)
