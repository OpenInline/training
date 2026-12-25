# Training time and memory

[Training instructions](../training/README.md) · [Experiment registry](../research/experiments.md) · [Go inference benchmarks](../research/go/deployment.md)

## Apple silicon measurements

For a 6,000-row Markdown experiment on our **Mac Studio M5 Ultra with 256 GB of unified memory**, the 7B attention-only fit took about 16 minutes. Full-depth attention and MLP fits took about 25 minutes. The 20,000-row Go 7B G06 fit took about 1 hour 48 minutes. Use these measurements to plan a first run. They are single-machine observations with different data and validation schedules.

In the [Go G08 study](../research/go/adapter-architecture.md), the 7B fit with attention and MLP adapters across 28 blocks took 2 hours 38 minutes to run 320 updates on the Studio. It used the same 20,000-example G07 schedule. That timing excludes the later serial checkpoint comparisons.

## Small Go decoders

The [Go250 comparison](../research/go/scratch/methods.md#data-engineering-and-recovery) reports matched active compute on Studio and the RTX 5090, including a slowdown after checkpoint restore. It separates update time from checkpointing and transfer.

## Later CUDA studies

The [Markdown practice studies](../research/markdown/practice-and-rehearsal.md) used a single RTX 5090 for training with frozen BF16 Base weights and FP32 factors. At 1.5B the regular R7 control took 11.1 minutes. Shuffled practice took 5.35 minutes and the regular stage with rehearsal took another 11.89 minutes. These timings include recorded validation, excluding preflight, transfers and evaluation. Sharing a completed warm-up makes a second comparison cheaper.

For 7B the later regular stage took 23.7 minutes after practice. Adding 16 rehearsal rows per update took about 92 seconds more. These measurements cover the second stage alone. The data, attention implementation and validation schedules differ from the Apple silicon experiments, so these runs do not measure relative hardware speed.

### Java J5 on one RTX 5090

Both runs behind [Java v0.2.0](../models/java/README.md) used 20,000 examples, 320 updates, BF16 base weights, FP32 adapters, scaled dot-product attention and activation checkpointing. The timers include training and validation through the indicated step. They exclude setup, transfers, editor comparisons and packaging. Step 240 was the released checkpoint in both completed fits.

| Base and seed | Through step 240 | Through step 320 | Peak allocated | Peak reserved | Minimum free | Allocation retries |
|---|---:|---:|---:|---:|---:|---:|
| 1.5B · 1702 | 36m 57s | 49m 12s | 5.3 GiB | 18.6 GiB | 11.8 GiB | 0 |
| 7B · 702 | 1h 12m 23s | 1h 36m 30s | 19.6 GiB | 27.9 GiB | 2.7 GiB | 4 |

**Allocated** counts memory occupied by tensors. **Reserved** includes allocations the PyTorch allocator keeps for reuse. **Free** is the device reading available at the time of a sample. The peaks and minimum can occur at different times. Do not add the columns or infer that the largest upcoming batch will fit.

A [CUDA allocator retry](https://github.com/pytorch/pytorch/blob/main/torch/cuda/memory.py) records a failed allocation followed by a cache flush and another attempt. It is distinct from an out-of-memory error. The 7B fit exceeded our zero-retry target. Two retries had occurred by the initial validation and two more coincided with new maximum batch widths at steps 34 and 234. We checked the update sequence, validation records and selected tensors before accepting the run. Neither run reported an out-of-memory error.

For a new schedule, preflight the longest sequences and the batches with the most supervised tokens. Preserve the live allocation counters and verify the optimizer history if a retry occurs. A short preflight alone cannot establish the full run's memory behavior.

## What runs at which precision?

The steps below describe the Apple silicon workflow.

1. **Fit.** Load the pinned, unquantized Qwen2.5-Coder Base in BF16. Freeze it and train FP32 LoRA factors with PyTorch MPS. The Go release runs and R3 used eager attention, Adam and two examples per microbatch. The optimizer sees only the trainable factors.
2. **Evaluate.** Use the separate, unadapted MLX 8-bit base with the adapter for serial quality comparisons. Record the exact base conversion and runtime. An adapter trained against BF16 can give different results on quantized weights.
3. **Deploy.** Keep the adapter separate or merge it into the base and convert the fused checkpoint to the desired precision. Applying the adapter again to a fused checkpoint would double the update.

The md-002 1.5B pilot provides a precision check. With the same step-48 adapter, 116 of 120 visible insertions were identical on BF16 and 8-bit bases. The usability review accepted 82 on BF16 and 80 on 8-bit. Keep a fixed inference precision within a comparison. Recheck precision when changing the base conversion, investigating a regression or validating a release.

## Apple silicon fit times

The timer below is the last validation entry in each fit log, rounded to the nearest second. It includes validation and excludes model setup and subsequent evaluation. Checkpoint writing can fall outside the final timer. These entries give a common reference for planning, with different workloads per row.

| Fit | Base | Rows | Supervised tokens | Updates | Trainable parameters | Fit timer |
|---|---|---:|---:|---:|---:|---:|
| [Go G09-C](../research/go/ordinary-practice.md) | 1.5B | 22,500 | 331,242 | 40 + 320 | 18,464,768 | 1h 41m 41s |
| [Go G09-C](../research/go/ordinary-practice.md) | 7B | 22,500 | 331,242 | 40 + 320 | 40,370,176 | 2h 49m 01s |
| [Go G08](../models/go/v0.3.0.md) | 1.5B | 20,000 | 305,884 | 320 | 18,464,768 | 1h 01m 30s |
| [Go G08](../models/go/v0.3.0.md) | 7B | 20,000 | 305,884 | 320 | 40,370,176 | 2h 38m 26s |
| [Go G07](../models/go/v0.2.0.md) | 1.5B | 20,000 | 305,884 | 320 | 1,867,776 | 32m 10s |
| [Go G07](../models/go/v0.2.0.md) | 7B | 20,000 | 305,884 | 320 | 4,325,376 | 1h 29m 09s |
| Go G06 | 1.5B | 20,000 | 305,884 | 320 | 1,867,776 | 37m 01s |
| Go G06 | 7B | 20,000 | 305,884 | 320 | 4,325,376 | 1h 47m 39s |
| [Markdown R5](../models/markdown/v0.1.0-rc1-1.5b.md) | 1.5B | 8,232 | 58,081 | 104 | 18,464,768 | 14m 00s |
| Markdown M06 | 1.5B | 10,200 | 73,487 | 120 | 1,867,776 | 4m 59s |
| Markdown MD7 | 7B | 10,200 | 73,487 | 120 | 4,325,376 | 8m 08s |
| Markdown MD9 | 7B | 14,548 | 97,225 | 156 | 4,325,376 | 15m 44s |
| Markdown R3 Mixed | 7B | 6,000 | 50,893 | 92 | 40,370,176 | 25m 04s |
| Markdown R3 A | 7B | 6,000 | 50,893 | 92 | 4,325,376 | 15m 24s |
| Markdown R3 B | 7B | 6,000 | 50,893 | 92 | 40,370,176 | 25m 06s |

G09-C sums the two stage timers and excludes pauses. The published 1.5B run shared the Studio with another fit. A serial run with a second initialization took 1h 06m 05s. The 7B transfer ran alone.

G08 and G07 validated every 80 updates. Both G07 timers cover all 320 updates, including the final 80 after the selected 7B checkpoint. We subtracted 3,173 seconds of deliberate suspension from the 7B timer. Including setup, the two training phases took 33m 04s at 1.5B and 1h 30m 14s at 7B, excluding suspensions and the midpoint evaluation.

Supervised tokens include EOS. Prompt tokens and padding still cost compute. Sequence length, layers receiving gradients, validation frequency and checkpoint I/O all influence elapsed time. G06 validated every 64 updates on 1.5B and every 160 on 7B. A comparison by row count alone would miss these differences.

## Memory and elapsed time for R3

| 7B fit | Projections and blocks | Including setup | Highest sampled Metal driver allocation |
|---|---|---:|---:|
| Mixed | Attention and MLP, all 28 | 25m 18s | 65.1 GiB |
| A | Attention, last 12 | 15m 37s | 32.8 GiB |
| B | Attention and MLP, all 28 | 25m 20s | 64.2 GiB |

Mixed and A used the same data, making them the clearest comparison of the two adapter designs. Depth, targeted projections and parameter count changed together. Mixed and B shared the architecture and supervision budget, with different stop contexts. These elapsed times include preflight, payload checks, staging, validation and saves. Budget serial evaluation separately.

The Mixed process footprint peaked at **73.49 GiB**. Process footprint and Metal allocation overlap. Adding them would double-count memory. Samples can miss transient peaks. These observations do not establish a minimum machine size. Allow capacity for the OS, other applications and longer inputs. The [deployment table](../research/go/deployment.md) measures server footprint in decimal GB under a different workload.

## Which optimizations were checked?

- **Stage inputs once.** R3 collated 3,000 training and 624 validation microbatches in advance. Each copy of those tensors occupied about 15.8 MiB before allocator overhead. The preflight compared all 10,872 CPU tensors. Staging costs scale with the padded input size.
- **Group loss reads.** The runner moved detached loss values to the host once per optimizer update and in validation blocks of up to 32 microbatches. Across the fit and five validation passes, scheduled loss reads fell from 6,120 to 192. Each microbatch still contributed gradients immediately, normalized by the total supervised tokens in its update. Host additions kept the same order.
- **Keep the numerical comparison explicit.** A discarded Go 7B trial changed attention to SDPA and increased the microbatch size together. Its starting validation loss was 0.57455 versus 0.47046 for the selected setup. The trial cannot identify which change mattered.

CPU checks verified the prepared inputs and scalar handling. We ran the optimized R3 studies on MPS without a matched unoptimized GPU control. The elapsed times above cannot establish a speedup from staging or grouped reads. Before comparing a new backend, check step-zero loss, masks, input order and the resulting editor behavior.

## Markdown R4 · 8,232 examples

The [ten completed fits](../research/markdown/r4/optimizer.csv) each had 58,081 supervised labels, 104 updates and 40,370,176 trainable parameters. Timers ranged from 28m 02s to 28m 33s. Peak driver allocation was 63.3–65.2 GiB. An uninterrupted fit including the serial benchmark took about 46–48 minutes end to end. Driver allocation differs from whole-machine memory use.

The [three paused ten interventions](../research/markdown/r4/screen.csv) each took roughly 15–16 minutes to fit to halfway and 1.2 minutes to screen. Completing and evaluating all three might have required about 90 additional minutes assuming comparable costs. This is an estimate. No final outcome was measured for those arms.

## Markdown R5 at two model sizes

The complete 1.5B run took **14m 07s** including setup and validation. The fit log recorded 14m 00s through the final validation. Both R5 sizes used identical examples, update groups and learning rates. Each fit used rank 16 across all 28 layers, including the feed-forward projections.

| Base | Trainable parameters | Updates clipped at norm 1.0 | Released step |
|---|---:|---:|---:|
| [1.5B](../models/markdown/v0.1.0-rc1-1.5b.md) | 18,464,768 | 104/104 | 52 |
| [7B](../models/markdown/v0.1.0-rc1-7b.md) | 40,370,176 | 53/104 | 78 |

All recorded gradient norms were finite. These runs cannot isolate the effect of clipping. On 1.5B, validation loss fell from 2.120 at step 52 to 2.092 at step 104 while [useful writing suggestions](../models/markdown/v0.1.0-rc1-1.5b.md#why-step-52) fell from 94 to 83 out of 120.

---

[Documentation](../README.md) · [Command reference](../reference/commands.md)
