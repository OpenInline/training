# Command reference

[Installation](../getting-started/installation.md) · [Configuration](../training/configuration.md) · [Public coverage](reproducibility.md)

Run from the repository root. The Makefile uses `.venv/bin/python` unless you override `PYTHON`. The token pool examples run offline. Check the training guide before running any optimizer example.

| Task | Command |
|---|---|
| All standard-library checks | `make test-offline PYTHON=python3.12` |
| Offline docs check | `make test-docs PYTHON=python3.12` |
| Offline decision checks | `make test-decisions PYTHON=python3.12` |
| Tests with installed dependencies | `make test` |
| Fetch or verify the 1.5B base | `make download-model` or `make verify-model` |
| Fetch or verify the 7B base | `make download-7b` or `make verify-7b` |
| [Exercise the CPU scratch trainer](../training/go-scratch.md) | `.venv/bin/python -m scripts.go_scratch.demo` |
| [Benchmark indexed dataset creation](../datasets/token-pool-sqlite.md) | `python3.12 -S -m scripts.token_pool.benchmark` |
| [Build and check a synthetic token pool](../datasets/token-pool.md) | `python3.12 -S -m scripts.token_pool demo outputs/pool-example` |
| Prepare Go G06 | `make download-data download-validation` then `make prepare-go verify-go` |
| Prepare early Markdown | `make download-markdown` then `make prepare-markdown verify-markdown` |
| Import one public language | `make download-fim prepare-fim verify-fim FIM_CONFIG=rust` |
| Verify the [G09-C warm-up](../training/recipes/go-g09.md) after preparing G07 | `.venv/bin/python scripts/g09.py` |
| Check the default Go plan | `.venv/bin/python scripts/experiment.py go --size 1.5b` |
| Check the default Markdown plan | `.venv/bin/python scripts/experiment.py markdown --size 7b` |

Run multi-target preparation commands serially. Use a fresh FIM output for a new import. To create a validation split, follow the [development import example](../datasets/openinline-fim.md#prepare-a-rust-experiment).

## Commands with similar names

- `make prepare`, `make verify` and `make preflight` refer to the [6,000-example pilot](../archive/go-pilot.md). `make pilot` downloads, prepares and verifies its data.
- `scripts/experiment.py go` selects G06 by default. [G07](../training/recipes/go-g07.md) requires its mixed data and `--g07`. This route cannot train G08 or G09-C.
- `scripts/experiment.py markdown` selects the 10,200-row recipe. [R4-public](../training/recipes/markdown-r4.md) uses `scripts/research.py` and a separate order. [R8](../training/recipes/markdown-r8.md) supplies arrays for two stages.
- `OPENINLINE_MODEL` selects an existing BF16 base. With it set, the model download targets verify that directory. Unset it to return to managed downloads.
- `--execute` enables a fit in the training scripts or a capture in the instrumented inference tool. The [HTTP benchmark](../evaluation/benchmarks.md#capture-and-score) instead sends requests with its `capture` subcommand.

---

[Documentation](../README.md) · [Project home](../../README.md)
