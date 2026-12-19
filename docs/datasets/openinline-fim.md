# Train from OpenInline FIM

[Dataset card](https://huggingface.co/datasets/OpenInline/OpenInline-FIM) · [Source terms](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/blob/86f00b1089089f98441ad9105dd3a1475f1926dc/LICENSE.md) · [Training setup](../training/README.md)

The [pinned snapshot](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/tree/86f00b1089089f98441ad9105dd3a1475f1926dc) supplies **natural insertions only**. It contains no evaluation splits, immediate stops or authored factual decisions. [Go FIM v0.3.0](../models/go/v0.3.0.md) and [v0.2.0](../models/go/v0.2.0.md) use the same [mixture](provenance.md#go-g08) of this Go shard and G06. [Go 1.5B v0.4.0](provenance.md#go-g09) also uses 2,500 additional gaps from the same public import. A direct Go import alone produces a different training set.

For Markdown FIM v0.2.0, [rebuild the R8 inputs](../training/recipes/markdown-r8.md) with both Markdown Decisions and Markdown Practice. For the earlier experiments with explicit stops, follow the [R4-public guide](../training/recipes/markdown-r4.md). It adds Markdown Decisions to the five natural Markdown shards and supplies a shared validation split. The earlier v0.1.0-rc1 [1.5B](../models/markdown/v0.1.0-rc1-1.5b.md#training-and-reproducibility) and [7B](../models/markdown/v0.1.0-rc1-7b.md#training-and-reproducibility) Markdown releases used these natural sources in a later R5 mixture.

## Download and reconstruct the published training rows

Follow the [installation guide](../getting-started/installation.md). Choose one configuration. The first command invokes the Hugging Face CLI for missing or damaged files. The others run offline.

```sh
make download-fim FIM_CONFIG=rust &&
make prepare-fim FIM_CONFIG=rust &&
make verify-fim FIM_CONFIG=rust
```

| Configuration | Examples | Contents |
|---|---:|---|
| default | 283,282 | Direct GitHub, PyPI and crate sources |
| go, rust, python | 59,271 / 47,857 / 36,741 | Individual direct subsets |
| java, javascript, typescript, markdown | 45,028 / 25,827 / 53,107 / 15,451 | Individual direct subsets including JSX and TSX where relevant |
| abstracts, government, proposals, stack-v3 | 3,034 / 743 / 26 / 126 | Optional components with their own terms |
| all | 287,211 | Default and the four optional components |

Do not concatenate overlapping configurations. Omitting `FIM_CONFIG` selects `default`. The download includes the checksums, documentation and both shared attribution indexes. Review the [notices](https://huggingface.co/datasets/OpenInline/OpenInline-FIM/blob/86f00b1089089f98441ad9105dd3a1475f1926dc/NOTICE.md) before reuse. The software license does not cover third-party content. For removals and corrections see [the dataset contact](https://huggingface.co/datasets/OpenInline/OpenInline-FIM#corrections-concerns-and-removal-requests). Check for withdrawals before using an older pin.

Under `OPENINLINE_DATA` (default `data/`), the immutable input cache is `fim-hub/<revision>/`. Results go to `fim/<config>/`. For an existing checkout pass `--source PATH` to `scripts/fim.py prepare` and `verify`. Use a fresh `--output PATH` for a new build. The importer checks the release manifest, selected files and each example ID after restoring Qwen whitespace, indentation and suffix handling. It rejects duplicate prompts. Only prompt and completion enter `train.jsonl`. Keep `provenance.jsonl`, `import.json` and source credits alongside the derived data. Split row numbers start at one.

## Prepare a Rust experiment

After downloading Rust, create a separate development import. This step deterministically assigns about 10% of GitHub owners to validation by hashing their lowercased names. A package follows its upstream owner. The public train split remains unchanged. The development split is for local experiments only. It cannot establish independence from forks, prior model exposure or public benchmarks.

```sh
study="${OPENINLINE_DATA:-data}/fim/rust-dev" &&
pin=$(.venv/bin/python scripts/fim.py prepare --config rust --development) &&
.venv/bin/python scripts/fim.py verify --config rust --development &&
printf '%s\n' "$pin"
```

Save the printed SHA-256 of `import.json` outside the import folder. Install the [trainer and 7B base](../training/README.md#1-install-and-check-the-trainer), then run a preflight. This example borrows a working optimizer and adapter configuration as a starting point. Review the update size, token budget and device before any fit.

```sh
.venv/bin/python scripts/experiment.py rust --size 7b \
    --fim "$study" --study-sha256 "$pin" \
    --config configs/go-20k.toml
```

Training requires explicit `--execute` and a new `--output` directory. Only single direct language configurations support `--development`. They add the `answer` label expected by the study reader. The trainer checks split digests, prompt disjointness, token budgets and the base. Re-run verification from the pinned files before a fit. The historical Markdown `--study` path uses a different pin and supports authored stops. This standalone import uses a different split from [Rust v0.1.0](../models/rust/v0.1.0.md#training-and-source-recall). That release also used original exercises and a private order. Go and Java results likewise use custom selections.

---

[Documentation](../README.md) · [Datasets](README.md)
