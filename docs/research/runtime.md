# Serving several adapters on one Mac

[Research](README.md) · [Model formats](../models/README.md) · [Go deployment](go/deployment.md)

On December 21, 2026, [OpenInline 0.13.0](https://github.com/OpenInline/OpenInline/releases/tag/v0.13.0) switched between five language adapters and an unadapted Qwen2.5-Coder Base on [oMLX 0.8.8](https://github.com/jundot/omlx/releases/tag/v0.8.8). **All 900 warm profile decisions matched the static equivalents**, including empty responses. Loading the base once substantially reduced the memory needed to keep all six routes available.

## Shared profiles, static adapters and fused models

We tested the signed macOS application with MLX 0.32.5 on an M5 Ultra Mac Studio with 256 GB of memory. Go, Java, Markdown, Rust and TypeScript used the [released versions for each size](experiments.md). Profiles shared one base. Static serving loaded six copies of the same base, five with an adapter each. Fused serving loaded five standalone fine-tunes plus the unadapted base.

| Base | Peak GiB, shared / static | Warm p95 ms, shared / static | Shared exact / 225 | Fused p95 ms | Fused exact / 225 |
|---|---:|---:|---:|---:|---:|
| 1.5B Q4 | 1.71 / 6.56 | 70.5 / 74.2 | 126 | 48.8 | 134 |
| 1.5B Q8 | 2.43 / 10.83 | 78.7 / 77.7 | 134 | 63.9 | 135 |
| 7B Q4 | 5.21 / 26.01 | 117.6 / 118.9 | 150 | 98.5 | 149 |
| 7B Q8 | 8.75 / 47.24 | 180.0 / 180.3 | 147 | 149.0 | 148 |

Each of the 12 configurations used a fresh process. After one initial request per route, we ran the same 225 fixtures in order, one at a time, with prompt caching and burst decoding off. We sampled the server process’s physical footprint every 50 ms including load. Times include extension filtering and silence, excluding editor rendering. The run order was fixed and the file cache could stay warm.

Fused models responded faster here, but **50 of 900 decisions differed** from shared serving. The fused packages and adapters on quantized bases are different artifacts. This test cannot attribute a changed answer to quantization alone. Only 12 fixtures were Go and 72 were Markdown. Exact matches count literal references, with empty offers in the denominator. Use the language-specific panels for quality decisions.

A separate routing test with local Q8 conversions matched all 144 serial and 24 concurrent controls per size. After six disconnects per size, the next route still matched. Cache checks showed no reuse across different routes and 1,024 reused tokens on same-route revisits. One artificial cross-language prompt also varied in static-only repeats. Exact agreement on the 225 fixtures does not imply universal determinism.

## First visible text and decode speed

We also measured unrelated text-generation models on this Studio. These are runtime observations on short prompts, outside the inline quality panels. In particular, **a higher token rate can accompany a later first visible character**.

| oMLX 0.8.8 configuration | Input tokens | First token ms | First visible ms | Decode tokens/s | Response seconds |
|---|---:|---:|---:|---:|---:|
| [NemoChonk Nano](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/734979ee6f2e51b194a223139ce58b00f7a6dde2), Lightning MTP off | 512 | 225 | 248 | 43.5 | 3.14 |
| Nano, Lightning MTP on | 512 | 160 | 291 | 47.2 | 2.92 |
| [Glimmer 1.5 BF16](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/tree/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa), BF16 DFlash-2 draft | 509 | 314 | 673 | 30.1 | 4.53 |
| Glimmer BF16, 4-bit draft | 509 | 314 | 655 | 31.1 | 4.40 |
| [Glimmer oQ4e](https://huggingface.co/mlx-community/Muse-Glimmer-1.5-30B-oQ4e/tree/a1db109ecb5c61a0d95db69aa093311d5c7a0165), INT8 activation prefill and 4-bit draft | 509 | 252 | 368 | 107.1 | 1.44 |

The server results are warm medians with a 128-token output budget. Visible text means the first non-whitespace content delivered to the client, excluding reasoning. Nano’s first generated token arrived 65 ms earlier with multi-token prediction, but visible text arrived 43 ms later.

Separate direct MLX tests near 512 tokens measured 157.0 tokens/s for [Cascade-3 oQ8e](https://huggingface.co/dsif2012/Nemotron-Labs-Cascade-3-30B-A3B-oQ8e/tree/e148438c3c8a06a097f0b47c526e6051ab8a8e44) and 75.7 for Nano with MTP off on a [development runtime](https://github.com/ml-explore/mlx-lm/pull/2203). Direct Glimmer BF16 rose from 9.7 to 31.3 tokens/s with the [BF16 assistant](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/tree/f8417c127ef82fd30337acd210ea2a89c9f9f65c). Prompt formats, runtimes and timing boundaries differ across the direct and server experiments. Compare settings within a test.
