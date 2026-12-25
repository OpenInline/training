# Go scratch methods and offline checks

[Results](README.md) · [Early experiments](go50.md) · [Calls](calls.md) · [Reproducibility](../../../reference/reproducibility.md)

## What can I run?

The [decoder](../../../../scripts/go_scratch/model.py) and [dimensions](../../../../scripts/go_scratch/shapes.py) describe the models used in these studies. The code ties the output projection to the token embedding. Each layer uses full multi-head causal attention, rotary positions, pre-normalization and a gated feed-forward block. There are no projection biases. The context limit is 2,048 tokens. All attention heads are 64 features wide.

| Shape | Layers | Width | Heads | Feed-forward width | Parameters |
|---|---:|---:|---:|---:|---:|
| P0 A | 24 | 384 | 6 | 1,024 | 48,777,600 |
| Go50 (P0 B) | 12 | 512 | 8 | 1,536 | 49,295,872 |
| Go100 | 16 | 640 | 10 | 2,048 | 99,635,840 |
| Go250 | 16 | 1,024 | 16 | 3,328 | 247,497,728 |

From the repository root, use Python 3.12 with the [training dependencies](../../../training/README.md#1-install-and-check-the-trainer) installed. The tests check full dimensions without allocating full weights. They run tiny synthetic CPU updates and replay checks. No dataset or pretrained weights are required.

```sh
python -m scripts.go_scratch.shapes
python -m unittest discover -s tests -p 'test_go_*.py'
```

To see the loss masks, train two updates and restore a checkpoint, follow the [synthetic CPU walkthrough](../../../training/go-scratch.md).

### Compare two local captures

The [outcome checker](../../../../scripts/go_scratch/outcome_checks.py) takes two JSONL files in its documented capture format. It uses the Python standard library. For a natural site supply one gap and two intact requests. Record the pre-discard response, elapsed time and explicit termination and validity flags. Match the full request lists to a frozen schedule first. A request missing from both files is invisible to a paired comparison.

```sh
python3.12 -m scripts.go_scratch.outcome_checks --help
python3.12 -m scripts.go_scratch.outcome_checks reference.jsonl candidate.jsonl
```

The checker reports changes in prepared prompts, contradictions and paired outcomes. A timed-out blank reply cannot earn a correct stop. Keep panel and role labels public-safe because they appear in the output. See the [synthetic fixtures](../../../../tests/test_go_outcome_checks.py).

If you already have boolean grades, use [compare_outcomes](../../../../scripts/go_scratch/action_outcomes.py). For example, here a model leaves both restored positions alone by also missing the real gap.

```python
from scripts.go_scratch.action_outcomes import compare_outcomes

old = dict(site=1, owner=1, role="name", offered=True, exact=True,
           before_stop=False, after_stop=True)
new = dict(old, offered=False, exact=False, before_stop=True)
result = compare_outcomes([old], [new])["overall"]
assert result["exact_to_silence_with_stop_gain"] == 1
assert result["joint"]["delta"] == 0
```

Use your own permitted inputs. The aggregate tables cannot reconstruct training examples, tokenizer merges, private prompts, optimizer states or weights. Neither helper reproduces the original live editor, training worker or qualification flow.

## Training and data

The common fresh schedule drew 350,545,568 source tokens from 282,500 implementation files spanning 14,839 owners. The distinct 16,384-entry byte-pair vocabulary was trained on Go. We combined ordinary next-token prediction with infilling. In the latter we tokenized suffix, prefix and answer separately in that order, with framing tokens and a final end token. An intact example ends immediately. Matching the editor included checking restored indentation, the suffix newline and what survived context cropping.

**The unit of training is a supervised position.** The schedule consumed 679,852,637 ordinary and 423,185,656 infill positions, totaling 1,103,038,293. The infill count includes supervised context. It greatly exceeds the 9,181,749 answer-content labels excluding termination. These counts measure exposure and cannot be added to the distinct source count.

The matched full runs used seed 1702, AdamW (β₁ 0.9, β₂ 0.95, ε 10⁻⁸), weight decay 0.1 on non-embedding matrices and gradient norm clipping at 1. The peak rate followed 49 warm-up updates, stayed flat through 32,768 and decayed by cosine to 10% over 1,024 updates. Targets had unit weight through 27,808. After that answer labels including the end token received weight eight. Each update used the sum of label weights as denominator. The former pilot schedule and later alternative weighting tests differ.

For Go250 we split large ordinary microbatches after masking, with a maximum of 10,320 padded positions per slice. The same labels contributed to the same update with the same denominator. Grouping changes floating-point reductions. We checked schedule and tensor accounting separately from numerical recovery on a given device.

### Source and evaluation separation

We tracked candidate intake, authorization for a whole file, permission for a specific exercise, selection and actual use separately. Checks included origin and license records, withdrawals, owner separation, source and prompt duplication, near matches and concentration review. Examples accepted for a particular cursor did not make the surrounding file available for general training. Authored variants remained linked for analysis. The original repositories retain their own license and attribution terms.

For the 1,536-site comparison we used the responsive OpenInline v0.13.0 window, greedy FP32 MLX replay on Mac Studio, a maximum of 128 generated tokens and 250 ms per request. Warm-up and repeated requests checked replay stability. We kept invalid and late responses in the denominators. No model saw scores from independent qualification. The 800-site external development panel retained a separate 767-site analysis after 33 near matches were flagged.

The main size comparison required at least 31 more complete sites, positive lower bounds on main and external changes, and gains across the specified component panels. Action-specific checks included 133/512 immediate empty-call stops, 68/80 argument starts, 50/80 exact arguments, 27/30 intact byte dimensions, 14/24 missing byte digits, 34/128 digit endings and 50/64 trailing stops. We resampled paired owners or linked families 10,000 times with seed 702. Short calibration screens had separate criteria. Distinct metrics and multiple comparisons preclude a single global significance claim.

### Data engineering and recovery

The private incremental builder reduced an R4 build through final checks from 58m48s to 26m33s with an empty cache, 10m57s on an exact repeat and 22m08s after changing the match. These were individual measurements. Reusing metadata still required rechecking permissions, packed rows, masks and protected examples. Later inventory review admitted 16,887 more whole files (17,484,615 tokens) and 39,713 exercises separately. These additions did not change the frozen size comparison.

Two early CUDA Calls attempts stopped before returning a scored checkpoint. The first exposed a replay flag error. The second tripped a hardware guard. After a driver update, staged load tests reached the 83 °C limit twice before a change in observed fan behavior. A subsequent 450-second full-load test peaked at 78.75 °C. These observations do not isolate the original fault.

An earlier 256-update Go50 engineering test compared two objectives. Including saves, the tuned Studio BF16 implementation with staged inputs reached 81,413 and 81,110 supervised positions/s. The RTX 5090 reached 106,013 and 104,298. The initial aligned Studio path reached 44,564 and 45,023. Kernel, staging and framework changes contributed to the speedup. These short trials do not predict the relative speed for Go250. The Go100 extensions from step 2,304 took about 3h31m each on CUDA. The corresponding Go250 R1 extension took 5h30m.

The successful retry restored the original parent, matched the first 64 updates against R1, repeated 32 weighted updates exactly and verified a reload at 30,720. It completed in 75m33s including saves and replay, with a peak of 71.87 °C and no allocation retries. End-to-end time was 79m09s. On the same final 3,072 updates active compute took 1,791 seconds for CUDA R1, 2,425 for CUDA Calls and 3,901 for Studio Calls. CUDA Calls slowed after the reload despite stable clocks and no thermal flags. The cause remains unresolved.

## Aggregate data guide

| File | How to read it |
|---|---|
| [Pilot](pilot.csv) | Selected early endpoints, cumulative targets, 255 ordinary prompts and 256 switched pairs. |
| [Finishes](finishes.csv) | R4 and FT2. Wins and losses always use FT2 even when the immediate training control differs. |
| [Calibration](calibration.csv) | 904 sites, 1,808 intact requests, token loss in nats. Within each rate the later point includes cooldown. |
| [Checkpoints](checkpoints.csv) | Rate suffixes 060, 075 and 080 denote 0.00060, 0.00075 and 0.00080. Main combines 512 natural and 1,024 guard sites. The 624 long tasks are statements and expressions. The transfer panel has 512 sites. External and clean external have 800 and 767. BPB means bits per byte. |
| [Contrasts](contrasts.csv) | Each endpoint has 128 natural pairs. The four formatting actions are base, wide, comment and parameter controls. Declaration groups split into 192 direct and 192 method groups. The receiver and digit panels have 96 and 160 groups. |
| [Robustness](robustness.csv) | Go250 only. Two additional spacing controls bring the total to six. The last column requires both natural-pair success and all six controls on the same example. |

In the tables Go100 A, B and C are R2 continuations. Studio Drift is a fixed mean of R1 and the Studio control. Studio HalfCalls averages R1 with Studio Calls. Neither average took additional optimizer steps.
