# Go G06 latency on oMLX

**G06 measurements.** For the current models, see [G08 downloads and validation](../../models/go/v0.3.0.md). The timings below apply to the earlier weights.

[1.5B release](../../models/go/v0.1.0-1.5b.md) · [7B release candidate](../../models/go/v0.1.0-rc1-7b.md) · [OpenInline performance guide](https://github.com/OpenInline/OpenInline/blob/369110779fcbbcb8932c63db6171bcec050e54e6/docs/performance/go-fim.md)

**For short typing pauses, start with 1.5B 8-bit.** It returned 54 correct suggestions within 250 ms, compared with 42 for 7B 4-bit. At 300 ms the order reversed. The 7B 4-bit model reached 57 and the 1.5B model stayed at 54. If overall correctness matters more than the wait, 7B 8-bit reached 69 confirmed passes.

These are measurements of the G06 releases on one Mac Studio M5 Ultra with 256 GB of unified memory, [official oMLX 0.8.5](https://github.com/jundot/omlx/releases/tag/v0.8.5), MLX 0.32.5 and OpenInline 0.6.0. The two model sizes ran separately on the same machine. See the [training hardware guide](../../getting-started/hardware.md) for the cost of fitting an adapter.

## Fused checkpoints

![Correct Go suggestions out of 107 by deadline. The 1.5B model leads at 250 ms, 7B 4-bit leads at 300 and 400 ms, and 7B 8-bit leads at 500 ms.](go-deadlines.svg)

| Download | By 250 ms | By 300 ms | By 400 ms | By 500 ms | Correct /107 | Median / p95 ms | Peak GB |
|---|---:|---:|---:|---:|---:|---:|---:|
| [1.5B 8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Go-FIM-MLX-8bit/tree/7480f87bfdafef8799137befb98abbb787ed620b) | 54 | 54 | 54 | 54 | 54 | 82.9 / 180.2 | 3.32 |
| [7B 4-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-MLX-4bit/tree/20d4ff09e917319be32f09e177cb417a821572de) | 42 | 57 | 65 | 65 | 65 | 214.8 / 352.6 | 5.97 |
| [7B 8-bit](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-MLX-8bit/tree/3dce2e6564466f87eb2d06588a37f94108763d3d) | 34 | 41 | 60 | 68 | 69 | 247.5 / 445.2 | 9.67 |
| [7B BF16](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Go-FIM-BF16/tree/b833a0029ef39c2678dd65352931f6ea0adbfd01) | 7 | 18 | 32 | 41 | 68 | 376.5 / 851.3 | 17.02 |

A fused checkpoint already includes the Go adaptation. Load it on its own. BF16 offers a higher-precision parent for conversions. In this comparison it used the most memory and delivered fewer correct suggestions by each deadline. Four BF16 requests exceeded the three-second timeout across the broader evaluation. Retries did not change the reported scores.

## Keeping the adapter separate

If you already serve a Base checkpoint, load the matching [1.5B](../../models/go/v0.1.0-1.5b.md) or [7B](../../models/go/v0.1.0-rc1-7b.md) adapter. Each size requires its own base. Each engine here loaded one static adapter. This comparison covers neither concurrent clients nor per-request adapter switching.

| Base and precision | Correct /107 | By 250 ms | Median / p95 ms | Peak GB |
|---|---:|---:|---:|---:|
| 1.5B reference 8-bit | 48 | 45 | 158.8 / 467.8 | 3.32 |
| 1.5B reference 8-bit + LoRA | 53 | 53 | 85.2 / 185.6 | 3.31 |
| 7B community 4-bit | 56 | 15 | 271.2 / 743.6 | 5.97 |
| 7B community 4-bit + LoRA | 64 | 40 | 218.1 / 362.6 | 5.99 |
| 7B reference 8-bit | 61 | 10 | 306.2 / 1038.1 | 9.67 |
| 7B reference 8-bit + LoRA | 69 | 34 | 249.6 / 451.6 | 9.69 |

We converted the reference bases to MLX affine 8-bit in groups of 64. The [community 4-bit checkpoint](https://huggingface.co/mlx-community/Qwen2.5-Coder-7B-4bit/tree/cab20e400ce53ba487d9403ad7fddc3db793277b) came from a separate conversion. Compare each adapter with its own base.

**Why did suggestions arrive sooner?** The 1.5B reference model returned 89 characters on average, falling to 46 with the adapter. Median time to first text barely moved (52.5 to 52.1 ms). On a separate fixed-length check, 32 tokens took 111.3 ms for the base and 116.6 ms with LoRA. Earlier stopping and shorter replies help explain the lower editor latency.

## How to read the measurements

- **Correct by deadline** counts stable insertions on 107 Go gaps using the median of three attempts per gap. A reference match, equivalent Go tokens or a passing behavioral check can qualify. Unresolved cases remain in the denominator. Small differences deserve caution.
- **Latency** covers all 512 repository gaps, including empty results, from streaming request to completion cleanup. It excludes loading, context preparation, language-server work, typing debounce and UI rendering. We used one warm engine, serial loopback requests, responsive context, greedy decoding, a 128-token cap and no prefix caching.
- **Peak memory** is the server process’s physical footprint sampled about every 100 ms during the 512-gap pass, in decimal GB. Allow headroom for the editor, OS, longer prompts and other workloads.
- **Scope** is a replay of familiar cases. Model-card results used a development build and some timing protocols differed. Keep the two series separate. Developer acceptance needs its own evaluation.

---

[Documentation](../../README.md) · [Research](../README.md) · [Reproducibility](../../reference/reproducibility.md)
