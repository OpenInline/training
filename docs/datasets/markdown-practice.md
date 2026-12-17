# Markdown Practice

[Dataset and pinned files](https://huggingface.co/datasets/OpenInline/Markdown-Practice/tree/849b9c6a11ad66fa0118664ff63d9aac7551fe97) · [Rebuild R8](../training/recipes/markdown-r8.md) · [Compare rehearsal schedules](../research/markdown/practice-and-rehearsal.md)

The first stage practices looking up facts, resolving corrections and withholding unsupported answers. The second stage returns to regular Markdown and interleaves some of that practice. The order matters because the model sees some examples more than once.

| First appearance | Unique fictional requests | Immediate stops |
|---|---:|---:|
| Practice | 18,432 | 5,120 |
| Regular structured examples | 3,240 | 540 |
| New rehearsal examples | 832 | 208 |
| **Total** | **22,504** | **5,868** |

## From requests to training batches

The regular stage adds 4,872 natural gaps and 120 intact views to the structured examples. It uses [OpenInline FIM](openinline-fim.md) and [Markdown Decisions](markdown-decisions.md). The full rehearsal schedule includes 1,664 positions, half of them revisits. Concatenating the unique rows would omit those revisits and change the experiment.

| Array | Meaning |
|---|---|
| `J` | 192 practice updates. The 7B run called this stage W. |
| `A` | 104 regular updates with 16 rehearsal rows each. The 1.5B release uses the first 78 updates. |
| `B` | 104 regular updates with eight rehearsal rows each. The 7B release uses all 104. |
| `V` | 1,248 natural validation requests. Exclude from optimizer updates. |

Use the [pinned reconstruction instructions](https://huggingface.co/datasets/OpenInline/Markdown-Practice/blob/849b9c6a11ad66fa0118664ff63d9aac7551fe97/REPRODUCE.md). Keep the checksums and source notices with derived data. The package includes no teacher completions or evaluation answers as training labels.

---

[Documentation](../README.md) · [Datasets](README.md)
