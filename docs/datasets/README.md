# Choose training data

[Source selection](provenance.md) · [Licenses and credits](licensing.md) · [Research collection](corpus-v2.md)

[Build an offline token pool](token-pool.md) with synthetic files, independent permissions and an ordered dataset. Compare source counts with selected labels and recorded use. [Load a SQLite snapshot](token-pool-sqlite.md) to inspect capacity and compare recipes.

## Published datasets

| Dataset | Best for | What to download |
|---|---|---|
| [OpenInline FIM](openinline-fim.md) | Inserting text removed from real files | One language, the default collection, or additional sources with separate terms |
| [Markdown Decisions](markdown-decisions.md) | Comparing answerable, intact, missing and conflicting cases | Fictional scenarios, study manifests and a development panel |
| [Markdown Practice](markdown-practice.md) | Rebuilding the two stages of Markdown v0.2.0 | Practice requests and schedule manifests, plus the pinned inputs from both datasets above |

OpenInline FIM has 283,282 rows in its default configuration and 287,211 across all configurations combined after accounting for overlap. Its seven languages are Go, Java, JavaScript including JSX, Markdown, Python, Rust and TypeScript including TSX. A language shard already belongs to the default collection.

## Which data did the model see?

- **Go 1.5B v0.4.0** adds [2,500 public training gaps](provenance.md#go-g09) before the same main stage as v0.3.0.
- **Go v0.2.0 and v0.3.0** share the [same mixture](provenance.md#go-g07). The direct Go shard alone omits the shortest targets. G08 needs no supplemental dataset.
- **Java v0.2.0** used 13,425 source-derived edits and 1,575 [original exercises](../research/java/evidence-practice.md#what-did-the-practice-add) through step 240. The public dataset excludes these exercises.
- **Java v0.1.0** used [custom edits](../research/java/completion-boundaries.md#how-the-training-set-changed) from Java source gaps. The public import cannot reconstruct the selected spans.
- **Rust v0.1.0** combined public Rust gaps with [original exercises](../models/rust/v0.1.0.md#training-and-source-recall). These account for 3,100 of 22,500 examples through the 1.5B checkpoint and 2,050 of 12,514 at 7B. The exercises and order remain private.
- **TypeScript v0.1.0** uses 7,000 public gaps and 480 [original exercises](provenance.md#typescript-ts2) through step 80 at both sizes.
- **Markdown v0.2.0** uses all three public packages. [Rebuild the ordered inputs](../training/recipes/markdown-r8.md) to preserve revisits and update boundaries.

The [local research collection](corpus-v2.md) contains 321,112 natural training gaps plus 31,948 optional tasks. The published FIM edition is a filtered selection. The local held tests and optional task sets are excluded. The earlier [Go G06](../training/recipes/go-g06.md) and [10,200-row Markdown](../training/recipes/markdown-10k.md) recipes use separate sources.

---

[Documentation](../README.md)
