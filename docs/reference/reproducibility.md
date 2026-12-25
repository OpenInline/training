# What can I reproduce?

[Training](../training/README.md) · [Published datasets](../datasets/README.md) · [Evaluation](../evaluation/README.md)

A reader may be able to recover the exact input order without being able to repeat the fit or score it on the original requests. This table separates those steps. A runnable recipe can still produce different weights across devices and library versions.

| Study | Inputs you can recover | Fit with this repository | Public evaluation |
|---|---|---|---|
| [Offline token pool](../datasets/token-pool.md) | Synthetic files, explicit decisions and byte-identical [SQLite and JSONL draws](../datasets/token-pool-sqlite.md) | Optional scratch trainer packing example | Inventory, selection and simulated usage checks |
| [Go50, Go100 and Go250](../research/go/scratch/README.md) | Aggregate schedules and counts. Original tokenizer, draw and prompts remain private. | [Synthetic CPU trainer and replay](../training/go-scratch.md). Full research runs and weights remain private. | Paired outcome tools, synthetic tests and aggregate score tables |
| [Go G06](../training/recipes/go-g06.md) | Ordered 20,000 rows and validation | Yes. Historical 7B validation cadence differs. | Older HTTP panels. Additional release probes are separate. |
| [Go G07](../training/recipes/go-g07.md) | Mixed rows, validation and optimizer groups | Yes, including midpoint resume | Loss validation and scoring helpers. Editor panels remain private. |
| [Go G08](../training/recipes/go-g08.md) | Same inputs and groups as G07 | Settings documented. Separate full-depth driver. | Reused editor panels remain private. |
| [Go G09-C](../training/recipes/go-g09.md) | Verify the added 2,500 gaps in order and the unchanged main schedule | Two-stage settings documented. No G09-C execution driver. | Development and release panels remain private. |
| [Early Markdown](../training/recipes/markdown-10k.md) | 10,200 rows and validation | Yes, single stage | Public HTTP, challenge and paired suites. Review alternatives separately. |
| [Markdown R4-public](../training/recipes/markdown-r4.md) | Both revised studies and shared order | Yes, Paired and ten | 1,080 development prompts. Original R4 data and scores differ. |
| [Markdown R5](../models/markdown/v0.1.0-rc1-7b.md#training-and-reproducibility) | Natural inputs. Revised prompts and order remain private. | No exact recipe | Some writing prompts are public. Original review and diagnostics are separate. |
| [Markdown R8](../training/recipes/markdown-r8.md) | Both stages, validation and update boundaries | Separate two-stage trainer | Aggregate results. Release panels remain private. |
| [Java J5](../models/java/v0.2.0.md) | Public source gaps. Selected edits, original exercises and order remain private. | [Design and settings](../research/java/evidence-practice.md), no exact recipe | Aggregate comparisons and per-format results. |
| [Java J4-B](../models/java/v0.1.0.md) | Source gaps. Selected edits and order remain private. | No exact recipe | Aggregate comparisons. Original panels remain private. |
| [Rust RS2-B](../models/rust/v0.1.0.md) | Public source gaps. Original exercises and order remain private. | [Stage sizes and selected steps](../research/experiments.md#later-studies), no exact recipe | Aggregate development, qualification and format comparisons. |
| [TypeScript TS2](../models/typescript/v0.1.0.md) | Public gaps, private exercises and ordering | No exact fit. See [counts and credits](../datasets/provenance.md#typescript-ts2). | [Development and fresh comparisons](../models/typescript/v0.1.0.md#development-scores) |

The [Python and Rust follow-ups](../research/python-and-rust.md) report aggregate development results. Their targeted exercises and evaluation cases remain private. The [JavaScript and JSX transfer study](../models/typescript/v0.1.0.md#javascript-and-jsx) used the TypeScript weights without another fit.

## What to record

Save the base revision, data and configuration digests, device, initialization and order seeds, selected step, adapter hash, runtime, decoding limits and editor revision. For public reconstructions compare the expected digests **before** training. For a released model, verify the tagged download directly.

Use development panels for iteration. Once a panel has informed a decision, describe subsequent comparisons on it as development results. Keep held tests separate from training, selection and debugging.

---

[Documentation](../README.md) · [Project home](../../README.md)
