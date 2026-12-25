# Go completion

[All models](../README.md) · [1.5B downloads](v0.4.0.md#download-and-verify) · [7B downloads](v0.3.0.md#download-and-verify)

Looking for the small Go models? The [Go50, Go100 and Go250 studies](../../research/go/scratch/README.md) report development experiments. Released adapters and their benchmarks are described here.

**Choose 1.5B v0.4.0** for a smaller download or **7B v0.3.0** for stronger natural completions. Pin the version for your size. A release number identifies a recipe generation, and a size can skip one. [Why 7B stayed on G08](../../research/go/ordinary-practice.md#matched-results)

Prefer MLX 8-bit or GGUF Q8_0 if memory permits. Check identifiers, numeric constants and authentication settings. Both sizes offered text on all 72 missing-information prompts in the format checks.

**Using 4-bit?** The [1.5B comparison](v0.4.0.md#format-comparison) found more exact matches but also more syntax errors in both 4-bit builds. For 7B, [compare with v0.2.0](v0.3.0.md#format-comparison). The 7B MLX 4-bit and GGUF Q4_K_M builds both lost exact matches on the mixed panel.

| Release | What changed | Reproduction |
|---|---|---|
| [1.5B v0.4.0](v0.4.0.md) | Added 2,500 ordinary gaps before the G08 schedule | [G09-C warm-up](../../training/recipes/go-g09.md) |
| [v0.3.0](v0.3.0.md) | Attention and MLP adapters in all 28 blocks | [G08 inputs and schedule](../../training/recipes/go-g08.md) |
| [v0.2.0](v0.2.0.md) | Combined public FIM gaps with short examples from G06 | [G07 fit](../../training/recipes/go-g07.md) |
| [1.5B v0.1.0](v0.1.0-1.5b.md) · [7B v0.1.0-rc1](v0.1.0-rc1-7b.md) | Revised source selection | [G06 defaults](../../training/recipes/go-g06.md) |

[Adapter architecture study](../../research/go/adapter-architecture.md) · [Historical G06 latency](../../research/go/deployment.md)

---

[Documentation](../../README.md) · [Models](../README.md)
