# Early Markdown · Prepare 10,200 examples

[Installation](../../getting-started/installation.md) · [Source breakdown](../../datasets/provenance.md#markdown-10200-examples) · [Early results](../../archive/early-experiments.md#markdown)

This is the default single-stage writing recipe. It balances documentation, notes and reports. Most examples are authored. The historical M06 and MD7 studies used this selection at 1.5B and 7B respectively.

```sh
make download-markdown
make prepare-markdown
make verify-markdown
```

The download uses the Hugging Face CLI for the tokenizer and fetches checksum-pinned sources from the Go module proxy and GitHub. Preparation and verification work offline. Each domain has 3,400 training examples and 150 validation examples. Keep the notices under `markdown-10k/` with the generated data.

[Continue to single-stage training](../README.md). To teach immediate stops, use [R4-public](markdown-r4.md) or [prepare a custom study](../custom-datasets.md). To reconstruct Markdown v0.2.0, use [R8](../../models/markdown/v0.2.0.md#rebuild-the-training-inputs).

---

[Documentation](../../README.md) · [Training](../README.md) · [Command reference](../../reference/commands.md)
