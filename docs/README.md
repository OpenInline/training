# OpenInline Training documentation

[Project home](../README.md) · [Glossary](reference/glossary.md) · [Command reference](reference/commands.md)

## Start with your goal

| I want to… | First step | Then |
|---|---|---|
| Use a released model | [Choose a format](models/README.md) | [Go](models/go/README.md) · [Markdown](models/markdown/README.md) · [Java](models/java/README.md) · [Rust](models/rust/README.md) · [TypeScript](models/typescript/README.md) |
| Try the tools offline | [Build a synthetic token pool](datasets/token-pool.md) | [Compare SQLite draws](datasets/token-pool-sqlite.md) · [Train and replay a tiny CPU model](training/go-scratch.md) |
| Train my first adapter | [Installation](getting-started/installation.md) | [Verify inputs and run preflight](getting-started/first-training-run.md) |
| Reproduce a result | [Check public coverage](reference/reproducibility.md) | [Estimate time and memory](getting-started/hardware.md) |
| Build a dataset | [Choose sources](datasets/README.md) | [Provenance](datasets/provenance.md) · [Licensing](datasets/licensing.md) |
| Compare checkpoints | [Choose an evaluation workflow](evaluation/README.md) | [Metrics](evaluation/metrics.md) · [OQS](evaluation/oqs.md) · [Selection](evaluation/checkpoint-selection.md) |
| Explore Go models trained from scratch | [Go50 through Go250](research/go/scratch/README.md) | [Call behavior](research/go/scratch/calls.md) · [Offline checks](research/go/scratch/methods.md) |
| Understand a training decision | [Lessons across languages](research/lessons.md) · [Key findings](research/findings.md) | [Research by question](research/README.md) · [All studies](research/experiments.md) |

## Guides by task

**Training.** [Single-stage trainer](training/README.md) · [Configuration](training/configuration.md) · [Custom Markdown splits](training/custom-datasets.md) · [Objectives and resume](training/objectives.md)

**Data.** [Natural gaps](datasets/openinline-fim.md) · [Markdown Decisions](datasets/markdown-decisions.md) · [Markdown Practice](datasets/markdown-practice.md)

**Go.** [Historical G06](training/recipes/go-g06.md) · [G07 training](training/recipes/go-g07.md) · [G08 data and schedule](training/recipes/go-g08.md) · [G09-C warm-up](training/recipes/go-g09.md)

**Markdown.** [Early 10,200-row recipe](training/recipes/markdown-10k.md) · [R4-public training](training/recipes/markdown-r4.md) · [R8 input reconstruction](training/recipes/markdown-r8.md)

**Java.** [Release history and format comparisons](models/java/README.md) · [Why completion boundaries matter](research/java/completion-boundaries.md)

**Python.** [What improved with targeted 1.5B practice](research/python-and-rust.md#python) · Development results only

**Rust.** [Choose a size](models/rust/README.md) · [RS3 and RS4 development](research/python-and-rust.md#rust) · [How the selected checkpoints performed on new tasks](models/rust/v0.1.0.md#fresh-qualification)

**TypeScript and TSX.** [Choose a size](models/typescript/README.md) · [JavaScript and JSX transfer](models/typescript/v0.1.0.md#javascript-and-jsx)

**Validation.** [HTTP replay](evaluation/benchmarks.md) · [Instrumented inference](evaluation/instrumented-inference.md) · [Release checks](evaluation/release-validation.md)

**Study design.** [Matched Markdown examples](research/markdown/dataset-design.md) · [What counts as a stop?](research/markdown/abstention.md) · [Teacher selection](research/teacher-assisted-selection.md)

**History.** [Original pilot and early experiments](archive/README.md) · [Pilot sources](archive/pilot-provenance.md) · [Seven-language research collection](datasets/corpus-v2.md)

Commands assume the repository root unless a guide changes directories. Use a fresh output location for every fit and capture. Keep model weights, generated examples and individual requests outside commits.
