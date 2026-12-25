# Contributing to OpenInline Training

Start with the [documentation](docs/README.md) and the [experiment registry](docs/research/experiments.md). A small reproducible case with a fictional prompt is often the most useful starting point for a completion issue.

## Check a change

From the repository root, run the standard-library checks with Python 3.12.

```sh
make test-offline PYTHON=python3.12
```

This checks documentation, published tables, manifests, simulated downloads, decision scoring, Go outcome comparisons and both token pool builders. It disables site packages, so the optional PyTorch bridge skips even in a training environment. CI runs the documentation and decision checks before installing dependencies, then runs the full suite. Keep both the offline and full suites passing.

For trainer or evaluation changes, [install the training dependencies](docs/training/README.md#1-install-and-check-the-trainer) and run the full suite. Check the JavaScript bridges with Node.js 22.

```sh
make test &&
node --check benchmarks/replay.cjs &&
node --check benchmarks/instrument.cjs
```

Use synthetic fixtures. Keep weights, access tokens, generated answers, raw training examples and private evaluation data out of commits and issues.

## Report an experiment

- State the question, control, changed variable and any differences in compute or data order. Include the base revision, training seed, size, configuration and checkpoint rule.
- Name the runtime, quantization, editor revision, panel and denominator. Distinguish a reference match from a suggestion judged useful. Report lost answers and unwanted offers alongside gains.
- For new data, document the source revision, terms, attribution, transformations and separation checks. Preserve old manifests and use a new selection for changed rows.
- Add the result to the [research index](docs/research/README.md) or [registry](docs/research/experiments.md) as appropriate. Include inconclusive results when they change a decision.

## Update a release guide

Keep the current choice on the language landing page. Put tagged downloads, checksums, comparisons and warnings in the versioned release page. Update the [coverage table](docs/reference/reproducibility.md) when public inputs or tooling change. See [release validation](docs/evaluation/release-validation.md) for the checks behind a release.

Add one row per model size and tag to the [adapter checksum index](docs/models/adapters.csv). Take the digest of `adapter_model.safetensors` from a verified download and compare it with the tagged manifest. Use the same digest and tag in the guide. Keep download examples under `outputs/`.

Run `make test-docs PYTHON=python3.12` to check guide links, version pins, adapter hashes and selected comparison tables offline. These tests check repository consistency. Verify the live tags and downloads separately before publishing.
