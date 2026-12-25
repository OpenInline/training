# Evaluate a completion

[Metrics](metrics.md) · [Checkpoint selection](checkpoint-selection.md) · [Release validation](release-validation.md)

For an inline editor the key question is what actually reaches the cursor. Keep the generated tokens, server output and visible insertion distinct. An empty suggestion alone cannot tell you why the editor stayed silent.

For a matched gap and two intact cursor positions, see [the offline Go comparison tools](../research/go/scratch/methods.md#compare-two-local-captures). They also show how to count correct insertions lost to silence.

## Choose a workflow

| Question | Use | Requirements |
|---|---|---|
| How do I interpret a published weighted score? | [OQS and the 250 ms deadline](oqs.md) | Matched suite and deployment conditions. Aggregate example included. |
| What does a running server insert? | [HTTP benchmarks](benchmarks.md) | Local streaming server, pinned OpenInline 0.6.0 build, Node.js 22 and Go for Go checks |
| Did the model itself stop? | [Instrumented inference](instrumented-inference.md) | Local BF16 base on CPU or explicit MLX 8-bit route, pinned OpenInline 0.7.0 build |
| How do two Markdown objectives compare? | [R4-public development panel](../training/recipes/markdown-r4.md#5-compare-on-the-public-development-panel) | Verified study, labeled panel and matching captures |
| How do I score my own related prompts? | [Decision scoring](../training/custom-datasets.md#score-editor-decisions) | Frozen answer key and original token evidence |

Keep the [two benchmark bridges](../../benchmarks/README.md) in their original directories. Start with the [12 fictional requests](instrumented-inference.md#try-a-fictional-panel) for a small end-to-end check. Generating the panel and checking prompts requires the compiled editor. Running the model is a separate step.

## Make comparisons interpretable

1. Define the expected insertion, stop rule, eligible steps and primary metric before replay. Keep related variants together.
2. Match the unadapted base to the candidate’s size, runtime and precision. Use identical prompts, decoding limits and editor processing. Compare separate adapters and fused builds independently.
3. Run serially and preserve prompt digests, decoder chunks and visible text where available. Record missing observations as unknown.
4. Show changes in both directions. Report new mistakes as well as recovered answers and include the denominator for each task.

## Historical boundaries

The public HTTP and instrumented tools intentionally pin different editor builds. [Java v0.1.0](../models/java/v0.1.0.md) and [Markdown v0.2.0](../models/markdown/v0.2.0.md) comparisons used OpenInline 0.10.1. [Java v0.2.0](../models/java/v0.2.0.md#format-comparison) replayed both versions through 0.11.0. [Go G08](../models/go/v0.3.0.md#format-comparison) and [G09-C](../models/go/v0.4.0.md#format-comparison) also checked captures through 0.11.0. [Rust v0.1.0](../models/rust/v0.1.0.md#development-scores) and [TypeScript v0.1.0](../models/typescript/v0.1.0.md#development-scores) used 0.11.0 for development scoring. Replaying a different editor version can change visible whitespace and suppression. Check [public coverage](../reference/reproducibility.md) before attempting a replication.

---

[Documentation](../README.md) · [Glossary](../reference/glossary.md)
