# Java completion

[All models](../README.md) · [Download v0.1.0](v0.1.0.md#download-and-verify) · [J1–J4 research](../../research/java/completion-boundaries.md)

Choose **7B** if memory permits, or **1.5B** for a smaller model. Both improved reconstruction and reduced parse failures against the corresponding base on historical Java panels. For standalone use, start with MLX 8-bit on Apple silicon or GGUF Q8_0 with llama.cpp.

Watch for conditions that compare a variable to itself, unnecessary clauses following `null` and plausible values unsupported by the surrounding file. Parsing cannot catch all of these mistakes.

| Release | 1.5B | 7B |
|---|---|---|
| [v0.1.0](v0.1.0.md) | [J4-B step 160](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-Java-FIM-LoRA/tree/v0.1.0) | [J4-B step 320](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-Java-FIM-LoRA/tree/v0.1.0) |

[What you can reproduce](../../reference/reproducibility.md) · [Public Java source gaps](../../datasets/openinline-fim.md)

---

[Documentation](../../README.md) · [Models](../README.md)
