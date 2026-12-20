# Choose a model

[Go](go/README.md) · [Markdown](markdown/README.md) · [Java](java/README.md) · [Rust](rust/README.md) · [TypeScript and TSX](typescript/README.md) · [Reproducing a release](../reference/reproducibility.md)

Start with the language and your runtime. **1.5B** uses less memory. **7B** generally recovered more source text in our code comparisons. Local latency depends on the device, context length and serving software. Check the language guide for exceptions before choosing a quantization.

## One adapter or one standalone model?

| Use case | Download | How to load |
|---|---|---|
| Switch languages on a shared base | PEFT LoRA | Use the matching unmodified Qwen2.5-Coder Base and a compatible adapter loader. |
| Use Transformers or make another conversion | Fused BF16 | Load the complete model directly. |
| Run on Apple silicon | MLX 8-bit or 4-bit | Start with 8-bit if memory permits. |
| Run with llama.cpp | GGUF Q8_0 or Q4_K_M | Select one weight file. Q4_K_M is smaller. |

A standalone build already contains the learned update. Applying the LoRA again changes the result. A separate LoRA on an 8-bit base can produce different suggestions from an 8-bit model made by fusing first.

## Make a completion

The release pages link to model cards with runtime-specific examples. Use the raw Qwen FIM format. For example, if the cursor is just after the plus sign, the semicolon belongs to the suffix.

```text
<|fim_prefix|>return a +<|fim_suffix|>;<|fim_middle|>
```

An insertion of one space followed by `b` would produce `return a + b;`. Preserve leading whitespace, decode the new tokens together and allow an immediate end token. A chat template changes the prompt. Start with greedy decoding and a short limit.

## Verify a download

Pin the version shown on the language page and use a new directory. The release examples use the Hugging Face CLI and `shasum`. For a complete repository download, run the checksum command from inside the downloaded directory. On Linux, `sha256sum -c SHA256SUMS` is an alternative. A partial GGUF download can only be checked against the entries you fetched.

The [adapter checksum index](adapters.csv) lists the SHA-256 of each released `adapter_model.safetensors` by language, size and tag. Use the repository manifest for other files.

[How we evaluate builds](../evaluation/release-validation.md) · [Licensing and credits](../datasets/licensing.md)

---

[Documentation](../README.md)
