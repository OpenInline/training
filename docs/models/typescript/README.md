# TypeScript and TSX completion

[All models](../README.md) · [Download v0.1.0](v0.1.0.md#download-and-verify) · [JavaScript and JSX](v0.1.0.md#javascript-and-jsx)

**Choose 7B when memory permits.** On fresh TypeScript and TSX tasks the fused MLX 8-bit build recovered 189 of 512 natural insertions and passed 101 of 160 exercises. The smaller 1.5B build recovered 154 and passed 81. Both improved over their respective bases.

| Release | 1.5B | 7B |
|---|---|---|
| [v0.1.0](v0.1.0.md) | [TS2 step 80](https://huggingface.co/OpenInline/Qwen2.5-Coder-1.5B-TypeScript-FIM-LoRA/tree/v0.1.0) | [TS2 step 80](https://huggingface.co/OpenInline/Qwen2.5-Coder-7B-TypeScript-FIM-LoRA/tree/v0.1.0) |

Check values that depend on information outside the file. Both builds frequently guess. In TSX, both sizes can stay silent on answerable prompts. At 7B this was especially common when the deciding fact followed the cursor. For JavaScript, the same models improved ordinary edits. Treat JSX support as experimental.

[1.5B collection](https://huggingface.co/collections/OpenInline/openinline-typescript-fim-15b-6b26dacafaec90e5a1f42085) · [7B collection](https://huggingface.co/collections/OpenInline/openinline-typescript-fim-7b-6b26dacba20210a27c7a93d5) · [Reproducibility](../../reference/reproducibility.md)

---

[Documentation](../../README.md) · [Models](../README.md)
