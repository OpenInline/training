# Terms and experiment names

[Research index](../research/README.md) · [Metric definitions](../evaluation/metrics.md) · [Experiment registry](../research/experiments.md)

## Models and training

| Term | Meaning in this project |
|---|---|
| FIM | Fill in the middle. The model sees the prefix and suffix and generates the insertion. |
| Base | The original Qwen2.5-Coder checkpoint before adaptation. Use the Base edition for these recipes. |
| LoRA | Low-rank adaptation. Train small matrices while keeping the original weights frozen. |
| PEFT | The adapter library and format used by the training scripts. |
| Fused | The adapter update has already been merged into the model. |
| BF16 / FP32 | The floating-point formats used for frozen base weights and trainable factors, respectively. |
| EOS | End of sequence. Immediate EOS trains the model to emit no insertion. |
| CE | Cross-entropy, the token prediction loss. |
| Update | One optimizer step after accumulating microbatch gradients. |
| Presentation | One visit to a training example. Rehearsal can visit an example again. |
| [OQS](../evaluation/oqs.md) | OpenInline Quality Score. A weighted sum of success rates on a fixed suite, from 0 to 100. |
| [OQS-250](../evaluation/oqs.md#measure-time-and-silence) | The same score with credit only for correct editor decisions within 250 ms. |
| Panel | A set of requests scored together. Related requests may share a source or fictional brief. |

## Data and accounting

| Term | Meaning in this project |
|---|---|
| Observation | One source with its provenance. Identical content can have several observations. |
| Exercise | A permitted window within a source file. Approval for the window alone does not grant use of the whole file. |
| Draw | An ordered selection of examples for a recipe. See the [token pool walkthrough](../datasets/token-pool.md). |
| Target | A position that contributes to the loss after masking. An answer label is a target in the completion, including EOS. |
| Receipt | A record of inputs, settings and output digests used to verify a draw. |
| Exposure | A recorded use of an example by a worker. Count primary updates and repeated work during replay separately. |

## Reading identifiers

**G** denotes a Go study, **J** a Java study, **RS** a Rust study, **TS** a TypeScript study and **PY** a Python study. Early Markdown runs used several names including M06 and MD7. **R** identifies a later Markdown study. A letter after the study usually identifies a particular training variant.

- **G08 wide** trained both attention and feed-forward projections across all 28 blocks.
- **G09-C** is the ordinary Go practice arm. [Compare it with G08](../research/go/ordinary-practice.md#matched-results).
- **J5 wide** adapts attention and feed-forward projections in all 28 Java model blocks.
- **J4-B step 160** identifies the B variant of Java study 4 after 160 updates.
- **[RS2-B step 160](../models/rust/v0.1.0.md#why-step-160-at-7b)** counts 160 main updates after 40 warm-up updates in the 7B Rust run.
- **R8 T78** means 78 updates of the 1.5B second stage after the 192-update warm-up. **B104** uses all 104 second-stage updates at 7B.

Study IDs identify experiments. Version tags identify downloadable artifacts. The same version number can refer to different experiments across languages.

---

[Documentation](../README.md) · [Project home](../../README.md)
