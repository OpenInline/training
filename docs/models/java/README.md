# Java completion

[All models](../README.md) · [Download v0.2.0](v0.2.0.md#download-and-verify) · [J5 research](../../research/java/evidence-practice.md)

Choose **7B** if memory permits, or **1.5B** for a smaller model. The largest gains came on questions with an answer in the file. On 864 such development prompts, the fused 8-bit MLX builds matched 273 references at 1.5B and 565 at 7B. For standalone use, start with MLX 8-bit on Apple silicon or GGUF Q8_0 with llama.cpp.

Check for missing returns, repeated arguments and invented settings. A condition can compile even when it compares a variable to itself. See the [format comparison](v0.2.0.md#format-comparison) for tradeoffs.

| Release | 1.5B | 7B |
|---|---|---|
| [v0.2.0](v0.2.0.md) | [J5 step 240](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Java-FIM-LoRA/tree/v0.2.0) | [J5 step 240](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Java-FIM-LoRA/tree/v0.2.0) |
| [v0.1.0](v0.1.0.md) | [J4-B step 160](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Java-FIM-LoRA/tree/v0.1.0) | [J4-B step 320](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Java-FIM-LoRA/tree/v0.1.0) |

[What you can reproduce](../../reference/reproducibility.md) · [Public Java source gaps](../../datasets/openinline-fim.md)

---

[Documentation](../../README.md) · [Models](../README.md)
