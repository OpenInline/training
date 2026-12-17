# Markdown R8 · Rebuild the two-stage inputs

[Markdown v0.2.0](../../models/markdown/v0.2.0.md) · [Practice and rehearsal](../../research/markdown/practice-and-rehearsal.md) · [Dataset guide](../../datasets/markdown-practice.md)

Rebuild the full arrays and identify the portion consumed by each selected checkpoint without fitting a model. The public package verifies input order, labels and learning rates. The two-stage optimizer and private evaluation requests are outside this recipe.

## Download and verify

[Markdown Practice](https://huggingface.co/datasets/OpenInline/Markdown-Practice/tree/849b9c6a11ad66fa0118664ff63d9aac7551fe97) contains 22,504 unique fictional training requests and the R8 order manifests. Start in a new working directory with Python 3.12 and `hf` available. No GPU or model weights are needed to rebuild the inputs.

```sh
hf download OpenInline/Markdown-Practice --repo-type dataset \
  --revision 849b9c6a11ad66fa0118664ff63d9aac7551fe97 \
  --local-dir ./practice &&
cd practice &&
shasum -a 256 -c SHA256SUMS
```

From that directory follow the [pinned reconstruction guide](https://huggingface.co/datasets/OpenInline/Markdown-Practice/blob/849b9c6a11ad66fa0118664ff63d9aac7551fe97/REPRODUCE.md) to install the requirements and download the five Markdown shards from OpenInline FIM, two Markdown Decisions manifests and the shared tokenizer. The rebuild verifies the inputs and outputs against [recorded hashes](https://huggingface.co/datasets/OpenInline/Markdown-Practice/blob/849b9c6a11ad66fa0118664ff63d9aac7551fe97/recipes/identity.json). Use the ordered arrays rather than concatenating the unique requests.

## Read the schedules

| Release | Warm-up | Second stage | Presentations | Supervised tokens |
|---|---|---|---:|---:|
| 1.5B T78 | All 192 updates of J | First 78 updates of A | 25,854 | 92,000 |
| 7B B104 | All 192 updates of J | All 104 updates of B | 27,496 | 105,886 |

Both models started independently at their own size. The 7B warm-up was called W during training. The input order is J for both sizes. Carry the adapter factors forward and reset Adam between stages. A includes 16 rehearsal examples per regular update and B includes eight. The validation array V contains 1,248 examples and never enters an optimizer update.

A clean download of all three datasets and the tokenizer reproduced the eight output files byte for byte against the original inputs. This rebuild covers the data and schedule. The repository's earlier [R4-public training commands](markdown-r4.md) do not implement the R8 two-stage fit. The [methods and limitations](../../research/markdown/practice-and-rehearsal.md) describe the training setup and checkpoint choices.

---

[Documentation](../../README.md) · [Training](../README.md) · [Command reference](../../reference/commands.md)
