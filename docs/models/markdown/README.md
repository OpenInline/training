# Markdown completion

[All models](../README.md) · [Download v0.2.0](v0.2.0.md#choose-a-build) · [Configure a writing model](https://docs.openinline.dev/configuration/#use-a-different-model-for-writing)

**Choose 7B B104** for English documentation, notes and reports. Use **1.5B T78** when memory is tight. Both models improved on short questions with nearby evidence. A missing fact can still elicit a confident guess.

For documents dominated by tables and lists, keep the earlier version available. The 7B adapter filled six of twelve table separators exactly, down from eleven. Leading spaces can also change between runtimes. See the [editor replay](../../research/markdown/practice-and-rehearsal.md#what-reached-the-editor).

| Release | Selected checkpoints | What changed |
|---|---|---|
| [v0.2.0](v0.2.0.md) | 1.5B T78 and 7B B104 | Lookup practice followed by regular training with rehearsal |
| [1.5B v0.1.0-rc1](v0.1.0-rc1-1.5b.md) · [7B v0.1.0-rc1](v0.1.0-rc1-7b.md) | R5 steps 52 and 78 | Selected for everyday drafting |

[Rebuild R8 inputs](v0.2.0.md#rebuild-the-training-inputs) · [Study stopping with R4-public](../../training/recipes/markdown-r4.md)

---

[Documentation](../../README.md) · [Models](../README.md)
