# OpenInline Training documentation

[Project home](../README.md) · [Glossary](reference/glossary.md) · [Command reference](reference/commands.md)

## Start with your goal

| I want to… | First step | Then |
|---|---|---|
| Use a released model | [Choose a format](models/README.md) | [Go](models/go/README.md) · [Markdown](models/markdown/README.md) · [Java](models/java/README.md) |
| Train my first adapter | [Installation](getting-started/installation.md) | [Verify inputs and run preflight](getting-started/first-training-run.md) |
| Reproduce a result | [Check public coverage](reference/reproducibility.md) | [Estimate time and memory](getting-started/hardware.md) |
| Build a dataset | [Choose sources](datasets/provenance.md) | [Licensing](datasets/provenance.md#distribution-review) |
| Compare checkpoints | [Choose an evaluation workflow](evaluation/benchmarks.md) | [Metrics](research/markdown/abstention.md) · [Selection](evaluation/checkpoint-selection.md) |
| Understand a training decision | [Research overview](research/README.md) | [All studies](research/experiments.md) |

## Guides by task

**Training.** [Single-stage trainer](training/README.md) · [Configuration](training/README.md#4-launch-explicitly) · [Custom Markdown splits](training/custom-datasets.md) · [Objectives and resume](training/objectives.md)

**Data.** [Natural gaps](datasets/openinline-fim.md) · [Markdown Decisions](datasets/provenance.md#markdown-decisions-and-r4-public) · [Markdown Practice](datasets/provenance.md#markdown-r8)

**Go.** [Historical G06](training/recipes/go-g06.md) · [G07 training](training/recipes/go-g07.md) · [G08 data and schedule](models/go/v0.3.0.md#training-data-and-settings)

**Markdown.** [Early 10,200-row recipe](training/recipes/markdown-10k.md) · [R4-public training](training/recipes/markdown-r4.md) · [R8 input reconstruction](models/markdown/v0.2.0.md#rebuild-the-training-inputs)

**Validation.** [HTTP replay](evaluation/benchmarks.md) · [Instrumented inference](evaluation/instrumented-inference.md)

**Study design.** [Matched Markdown examples](research/markdown/dataset-design.md) · [What counts as a stop?](research/markdown/abstention.md) · [Teacher selection](research/teacher-assisted-selection.md)

**History.** [Original pilot and early experiments](archive/README.md) · [Pilot sources](datasets/provenance.md#original-go-fim-pilot-001) · [Seven-language research collection](datasets/corpus-v2.md)

Commands assume the repository root unless a guide changes directories. Use a fresh output location for every fit and capture. Keep model weights, generated examples and individual requests outside commits.
