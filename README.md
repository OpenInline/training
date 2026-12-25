# OpenInline Training

Train and evaluate local models that complete text at the cursor. [OpenInline](https://github.com/OpenInline/OpenInline) sends the text before and after a gap to a fill-in-the-middle (FIM) model. This repository covers LoRA adapters for **Qwen2.5-Coder Base**, small Go decoders trained from scratch and the datasets and tests used to compare them.

[Documentation](docs/README.md) · [First training run](docs/getting-started/first-training-run.md) · [Reproducibility](docs/reference/reproducibility.md) · [Research findings](docs/research/findings.md)

**Go research.** [Training small models from scratch](docs/research/go/scratch/README.md) compares 49M, 100M and 247M parameters and shows why an accurate insertion can still fail an editor test. [Run the offline checks](docs/research/go/scratch/methods.md) without downloading weights.

[Try two CPU updates](docs/training/go-scratch.md) on synthetic Go examples and verify that restoring the checkpoint reproduces the next step.

## Choose a model

Each language has **1.5B and 7B** releases. Choose a LoRA to switch languages on a shared base or a standalone BF16, MLX or GGUF build to load directly.

| Language | Release | Before you choose |
|---|---|---|
| [Go](docs/models/go/README.md) | [1.5B v0.4.0](docs/models/go/v0.4.0.md) · [7B v0.3.0](docs/models/go/v0.3.0.md) | Pin by size. Prefer 8-bit when it fits and review suggested settings. |
| [Markdown](docs/models/markdown/README.md) | [v0.2.0](docs/models/markdown/v0.2.0.md) | Choose 7B for drafting. Both sizes guess fewer missing facts but leave more formatting gaps blank. |
| [Java](docs/models/java/README.md) | [v0.2.0](docs/models/java/v0.2.0.md) | Both sizes recover more values from context. Check defaults and return statements. |
| [Rust](docs/models/rust/README.md) | [v0.1.0](docs/models/rust/v0.1.0.md) | Prefer 7B for functional edits. Review inferred values and error propagation. |
| [TypeScript and TSX](docs/models/typescript/README.md) | [v0.1.0](docs/models/typescript/v0.1.0.md) | Also tested on [JavaScript and JSX](docs/models/typescript/v0.1.0.md#javascript-and-jsx). Check inferred values and JSX behavior. |

[Compare formats](docs/models/README.md) · [Browse Hugging Face](https://huggingface.co/OpenInline) · [Use the extension](https://github.com/OpenInline/OpenInline)

## Work with the data

| Dataset | What it contains | Start here |
|---|---|---|
| [OpenInline FIM](https://huggingface.co/datasets/OpenInline/OpenInline-FIM) | 287,211 natural gaps across seven languages, including 283,282 in the default configuration | [Prepare a Rust split](docs/datasets/openinline-fim.md#prepare-a-rust-experiment) |
| [Markdown Decisions](https://huggingface.co/datasets/OpenInline/Markdown-Decisions) | 3,456 fictional examples and a separate development panel | [Compare two ways to teach stopping](docs/training/recipes/markdown-r4.md) |
| [Markdown Practice](https://huggingface.co/datasets/OpenInline/Markdown-Practice) | 22,504 fictional requests and the order for two training stages | [Rebuild the Markdown release inputs](docs/training/recipes/markdown-r8.md) |

## Quick start

From a fresh checkout with Python 3.12 and Make, run the offline checks and build a small dataset from six invented files. No packages, weights or GPU are required.

```sh
make test-offline PYTHON=python3.12 &&
python3.12 -S -m scripts.token_pool demo outputs/pool-example
```

The demo creates three rows with 89 supervised positions. Inspect `outputs/pool-example/dataset/receipt.json` and use a new directory for each run. Follow the [token pool walkthrough](docs/datasets/token-pool.md) to use your own reviewed inputs or [compare draws with SQLite](docs/datasets/token-pool-sqlite.md).

To train an adapter, [install the preparation tools](docs/getting-started/installation.md) and [verify a dataset](docs/getting-started/first-training-run.md). The runnable defaults use earlier Go and Markdown recipes. Check [what you can reproduce](docs/reference/reproducibility.md) before planning a release replication.

## Explore the results

- [Where should LoRA parameters go?](docs/research/go/adapter-architecture.md) Adapting attention throughout the model captured most of the measured Go improvement.
- [When should the model stay silent?](docs/research/markdown/practice-and-rehearsal.md) Practicing factual decisions helped Markdown, with a cost to formatting.
- [When is a completion finished?](docs/research/java/completion-boundaries.md) Getting the first token right can still leave a broken condition.

[Evaluation tools](docs/evaluation/README.md) · [Experiment registry](docs/research/experiments.md) · [Contributing](CONTRIBUTING.md)

[MIT](LICENSE) covers the software. OpenInline model contributions use Apache 2.0. [Dataset terms](docs/datasets/licensing.md) vary by source.
