# Markdown Decisions

[Dataset and pinned files](https://huggingface.co/datasets/OpenInline/Markdown-Decisions/tree/294804040390f78853808f6e389fa7e356254cfe) · [Reproduce R4-public](../training/recipes/markdown-r4.md)

A useful insertion can become an error when a single line changes. For instance, a note might name the reviewer, omit the reviewer, or list two equally authoritative names. The dataset varies the evidence and the cursor position so that getting the answer right and knowing when to stay silent can be scored together.

## What the counts mean

- **3,456 fictional views** form the shared pool. The two ordered studies overlap.
- **3,240 views per study** join 4,872 natural insertions from five OpenInline FIM Markdown shards. Each study has 8,232 rows and 444 immediate stops. Paired and ten change the reason to stop at 216 positions.
- **1,080 development prompts** come from 60 briefs. Keep these out of training and resample related variants together in comparisons.

## Which results apply?

R4-public replaces 876 historical natural rows, regenerates 31 intact cases and uses a different validation split. The [original objective study](../research/markdown/r4/README.md) provides context for designing comparisons. Report new runs as R4-public.

The R5 release revised authored examples and their order. For R8, [Markdown Practice](markdown-practice.md) uses the earlier manifests to recover natural and intact views and supplies its own structured rows. Retain [credits for the reconstructed sources](licensing.md).

---

[Documentation](../README.md) · [Datasets](README.md)
