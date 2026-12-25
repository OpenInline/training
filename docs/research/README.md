# Inline completion research

[Key findings](findings.md) · [What you can reproduce](../reference/reproducibility.md) · [Glossary](../reference/glossary.md)

The Go studies compare correctness and response time. The Java studies track where a completion ends and how it uses facts in the file. The Rust and Python studies test whether using a supplied fact also helps when information is missing. The TypeScript study checks transfer to JavaScript and JSX. The Markdown studies ask when to fill a gap, leave intact text alone or stop because a fact is missing.

| Question | Where to start |
|---|---|
| Can five adapters share one base without changing suggestions? | [Profile routing, memory and latency](runtime.md) |
| Did a larger Go model complete more sites? | [Matched Go50, Go100 and Go250 runs](go/scratch/README.md) |
| Why does a model fill an already complete call? | [Paired calls, formatting and stopping](go/scratch/calls.md) |
| Which change should we try first? | [Lessons from Go, Java and Markdown](lessons.md) |
| What have we trained and why? | [Experiment registry](experiments.md) |
| Did better Rust completions translate into more working functions? | [Rust qualification by size](../models/rust/v0.1.0.md#fresh-qualification) |
| Does a TypeScript adapter help JavaScript and JSX? | [Transfer by size](../models/typescript/v0.1.0.md#javascript-and-jsx) |
| What improved when we varied which facts were available? | [Python and Rust development studies](python-and-rust.md) |
| Does Java practice help when the answer comes after the cursor? | [J5 evidence practice](java/evidence-practice.md) |
| What did the Java adapters learn about stopping? | [Java completion studies](java/completion-boundaries.md) |
| Which cases did different teachers recover? | [Teacher-assisted selection](teacher-assisted-selection.md) |
| Did lookup practice improve Markdown completions? | [R6 through R8](markdown/practice-and-rehearsal.md) |
| Where should a Go adapter spend its parameters? | [G08 layer coverage and distillation](go/adapter-architecture.md) |
| How long did each type of fit take? | [Training hardware and memory](../getting-started/hardware.md) |
| Which Markdown model should I use for drafting? | [R8 model selection and downloads](../models/markdown/v0.2.0.md) |
| Which Go model should I use? | [Current releases by size](../models/go/README.md) · [Why G09-C shipped at 1.5B only](go/ordinary-practice.md) |
| Which G06 model fits a typing pause? | [Official oMLX benchmarks](go/deployment.md) |
| Which parts of the seven-language collection have been trained? | [Corpus v2 inventory and evidence](../datasets/corpus-v2.md) |
| Which comparisons changed our decisions? | [From MD9 to R3](markdown/completion-quality.md) |
| How do we tell a correct stop from a hidden suggestion? | [Abstention](markdown/abstention.md) |
| How do we vary the evidence while keeping the answer fixed? | [Dataset design](markdown/dataset-design.md) |
| How can I rebuild Paired and ten from public data? | [R4-public walkthrough](../training/recipes/markdown-r4.md) |
| Does extra stop supervision preserve correct answers? | [R4 results and CSVs](markdown/r4/README.md) |
| How do we choose checkpoints and compare models? | [Evaluation protocol](../evaluation/checkpoint-selection.md) |

**Scope.** The [early Markdown recipe](../../configs/markdown-10k.toml) and [earlier results](../archive/early-experiments.md#markdown) provide a runnable starting point. This notebook covers the seven-language data expansion, the R4 objective study, the R5 writing releases, both Java releases and later Go, Markdown, Rust, Python and TypeScript studies. It reports aggregate results. R4-public combines [OpenInline FIM](https://huggingface.co/datasets/OpenInline/OpenInline-FIM) and [Markdown Decisions](https://huggingface.co/datasets/OpenInline/Markdown-Decisions). R8 adds [Markdown Practice](../training/recipes/markdown-r8.md). Both R5 and R8 weights are available on Hugging Face. The revised R5 examples, training order and raw captures remain local. Markdown drafting remains optional. The held test remains sealed.

## Related work

- [Qwen2.5-Coder technical report, Figure 3](https://arxiv.org/pdf/2409.12186) describes the fill-in-the-middle format. Suffix evidence matters in an editor because the model sees both sides of the cursor.
- [LoRA](https://arxiv.org/abs/2106.09685) motivates learning low-rank updates on frozen weights. Our base stayed in BF16 during fitting. The separate 8-bit evaluation route differs from [QLoRA](https://arxiv.org/abs/2305.14314), which quantizes the frozen base during fitting.
- [LoRA Without Regret](https://thinkingmachines.ai/blog/lora/) motivates testing attention and feed-forward projections together. Our smaller arm changes depth and parameter count too. Its result cannot establish the independent contribution of feed-forward layers.
- [Gradient accumulation](https://huggingface.co/blog/gradient_accumulation) explains why a token-level objective needs the total supervised count across an update. The distinction matters when one batch has long insertions and another contains mostly stops.
- [When to Show a Suggestion?](https://arxiv.org/abs/2306.04930) studies when to offer code completions. Our replay measures visible suggestions and reference matches. Whether a writer wants the suggestion requires separate user evidence.

---

[Documentation](../README.md) · [Reproducibility](../reference/reproducibility.md)
