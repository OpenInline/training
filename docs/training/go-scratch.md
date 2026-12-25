# Train and replay a tiny Go infill example on CPU

[Training guides](README.md) · [Scratch results](../research/go/scratch/README.md) · [Training code](../../scripts/go_scratch/training.py) · [Demo](../../scripts/go_scratch/demo.py)

Run two optimizer updates, restore the first checkpoint and repeat the second update. The example uses a two-layer model and a fictional Go function. It needs no GPU, network connection, model download or dataset once PyTorch is installed.

## Run the example

From the repository root in a Python 3.12 environment with the [training dependencies](README.md#1-install-and-check-the-trainer), run these commands. If you already have PyTorch, the demo uses only that and the standard library.

```sh
python -m scripts.go_scratch.demo
python -m unittest discover -s tests -p 'test_go_scratch_training.py'
```

The CLI runs on one CPU thread. It prints JSON and keeps the checkpoint in memory. A successful run has `replay_exact` set to true and the following accounting.

| Update | Target positions | Weight on answer labels | Sum of weights |
|---|---:|---:|---:|
| First | 155 | 1 | 155 |
| Second | 155 | 8 | 211 |

The [demo](../../scripts/go_scratch/demo.py) encodes each UTF-8 byte as its value plus five. It creates four rows from `func twice(n int) int { return n + n }`. One row predicts ordinary text, one fills the gap containing `n + n`, and two require silence immediately before and after the restored answer. The five answer bytes and three infill end tokens give eight answer labels. The second denominator is 155 + 7 × 8 = 211. The ordinary row’s end token keeps weight one.

The grader compares the model before and after training on a separate expression. It counts a joint success only when the generated answer is exact and both intact requests correctly terminate without text. A reserved output ID, invalid UTF-8, a token cap or a response over 250 ms cannot earn a success. This checks the path from model output to a recorded decision. A random model after two updates can fail every request. Never compare these fixture scores with [development benchmarks](../research/go/scratch/methods.md).

The [offline token pool](../datasets/token-pool.md) can turn local files and approved windows into verified rows for this trainer.

## Supply your own token IDs

Pass immutable tuples of integer content IDs from five up to the vocabulary size minus one. For an ordinary row, supply a complete sequence without its end token. For infill, tokenize the left side, right side and answer separately. An empty answer deliberately trains a stop. The packer rejects empty sides, embedded markers and oversized rows. The context limit includes all framing and the final end token.

```python
from scripts.go_scratch.model import Shape
from scripts.go_scratch.training import Infill, Ordinary, Trainer, Update, pack

shape = Shape(layers=1, width=16, heads=2, ff=24, vocab=32, context=16)
rows = (
    Ordinary((5, 6)),
    Infill(prefix=(7, 8), suffix=(9,), answer=(10, 11)),
    Infill(prefix=(12,), suffix=(13, 14), answer=()),
)
unit = Update(rows, learning_rate=0.0006)
weighted = Update(rows, learning_rate=0.0003, answer_weight=8)
batches, denominator = pack(weighted, shape, microbatch=2)
assert len(batches) == 2 and denominator == 40

trainer = Trainer(shape, (unit, weighted), microbatch=2)
first = trainer.step()
checkpoint, digest = trainer.checkpoint()
second = trainer.step()

resumed = Trainer(shape, (unit, weighted), microbatch=2)
resumed.restore(checkpoint, digest)
assert resumed.step() == second
```

### Which predictions count?

The second row serializes to `2 9 1 7 8 3 10 11 0`. The input and target are shifted by one. IDs 1 and 3 remain visible as inputs. Their targets use the ignored padding ID 4. Position zero in the target still teaches the suffix token 9.

| Position | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Input | 2 | 9 | 1 | 7 | 8 | 3 | 10 | 11 |
| Target | 9 | 4 | 7 | 8 | 4 | 10 | 11 | 0 |
| Weight | 1 | 0 | 1 | 1 | 0 | 8 | 8 | 8 |

The stop row puts EOS (0) directly after the middle marker (3). The three rows contribute 2, 27 and 11 to the denominator. Each microbatch backpropagates its weighted loss sum divided by **40**. Averaging separate microbatch means would overemphasize the shorter batch. Gradients are clipped once, immediately before AdamW.

### Checkpoint boundaries

The trainer consumes the supplied updates once, in order. A checkpoint binds the model shape, seed, PyTorch version, microbatch size, ordered framed IDs, rates and weights. Restore verifies the byte digest and schedule identity and loads the cursor, model and optimizer together. The demo checks all parameters and optimizer slots after replay. Only load trusted local checkpoint bytes. Keep digests separately and keep checkpoints private.

## Scope

This implementation targets small deterministic FP32 CPU checks. It materializes the schedule in memory and uses no randomness after initialization. A shuffled loader, dropout or distributed worker would require more saved state. Exact replay here is a same-environment check. The example does not include the research tokenizer, production packing rules, accelerator kernels, evaluation prompts or model weights.
