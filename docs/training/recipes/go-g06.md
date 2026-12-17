# Go G06 · Prepare the 20,000-row baseline

[Installation](../../getting-started/installation.md) · [Source selection](../../datasets/provenance.md#historical-go-g06) · [G07 mixture](go-g07.md)

Use G06 for the default Go trainer or as the first input to G07 and G08. The builder replaces 100 gaps from the earlier G04 selection. Set `OPENINLINE_DATA` to a fresh directory first if you need to preserve a previous `go-20k/` build.

```sh
make download-data download-validation &&
make prepare-go &&
make verify-go
```

The first command downloads the pinned sources and tokenizer. The next two work offline. Expect 20,000 training rows, 453 loss-validation rows and separate development and regression panels of 257 and 582 gaps. The [expected train digest](../../../manifests/expected.json) is `c3a8115b50817aeeee8a3d0bf83001da65a52db10a6b7dc367fa7c0b77ddc9b6`.

## Choose the next step

- **Fit the default** with the [single-stage trainer](../README.md). The [1.5B release](../../models/go/v0.1.0-1.5b.md) used the default validation interval. The [historical 7B release](../../models/go/v0.1.0-rc1-7b.md) validated less frequently.
- **Rebuild a later release** by continuing with the [mixed study](go-g07.md#build-the-mixed-study). The G06 adapter is unnecessary. G07 and G08 start from the original BF16 base.

---

[Documentation](../../README.md) · [Training](../README.md) · [Command reference](../../reference/commands.md)
