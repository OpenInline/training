# Rust completion

[All models](../README.md) · [Download v0.1.0](v0.1.0.md#download-and-verify) · [Checkpoint selection](v0.1.0.md#why-step-160-at-7b)

**Start with 7B if it fits.** On a fresh panel of 160 Rust exercises, the fused MLX 8-bit model passed 154, up from 143 with the same-size base. Choose **1.5B** for a smaller download. It recovered 176 of 512 natural insertions, up from 113, but its 20 functional gains came with 20 losses.

| Release | 1.5B | 7B |
|---|---|---|
| [v0.1.0](v0.1.0.md) | [RS2-B step 320](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Rust-FIM-LoRA/tree/v0.1.0) | [RS2-B step 160](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Rust-FIM-LoRA/tree/v0.1.0) |

On Apple silicon, prefer MLX 8-bit when memory allows. With llama.cpp, start with GGUF Q8_0. See the [format comparison](v0.1.0.md#format-comparison) for smaller options.

**Check what the file actually establishes.** Both models often complete an assertion even when the expected value is unknown. An expression that repeats the calculation under test can hide the very bug the assertion should catch. On 1.5B, also check bit rotations and error propagation.

[1.5B collection](https://huggingface.co/collections/OpenInline/openinline-rust-fim-15b-6b25f35f80608db6596c56a9) · [7B collection](https://huggingface.co/collections/OpenInline/openinline-rust-fim-7b-6b25f360ebf8f90a44a40815) · [What you can reproduce](../../reference/reproducibility.md) · [Public Rust source gaps](../../datasets/openinline-fim.md)

---

[Documentation](../../README.md) · [Models](../README.md)
