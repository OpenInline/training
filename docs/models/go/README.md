# Go completion

[All models](../README.md) · [Download v0.3.0](v0.3.0.md#download-and-verify) · [Compare formats](v0.3.0.md#format-comparison)

**Start with 7B 8-bit** for natural Go edits if it fits. The 1.5B model is a smaller option for frequent inline suggestions. Check identifiers and conditions carefully. Every tested v0.3.0 build offered text on all 72 missing-evidence requests.

**Already using 7B 4-bit?** Compare both versions on your own code. On the mixed panel, MLX 4-bit fell from 280 to 276 exact matches out of 507 and GGUF Q4_K_M fell from 288 to 280. Both 1.5B 4-bit builds improved on this measure.

| Release | What changed | Reproduction |
|---|---|---|
| [v0.3.0](v0.3.0.md) | Attention and MLP adapters in all 28 blocks | [G08 inputs and schedule](v0.3.0.md#training-data-and-settings) |
| [v0.2.0](v0.2.0.md) | Combined public FIM gaps with short examples from G06 | [G07 fit](../../training/recipes/go-g07.md) |
| [1.5B v0.1.0](v0.1.0-1.5b.md) · [7B v0.1.0-rc1](v0.1.0-rc1-7b.md) | Revised source selection | [G06 defaults](../../training/recipes/go-g06.md) |

[Adapter architecture study](../../research/go/adapter-architecture.md) · [Historical G06 latency](../../research/go/deployment.md)

---

[Documentation](../../README.md) · [Models](../README.md)
