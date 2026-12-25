# Track a token pool and build an offline dataset

[Dataset guide](README.md) · [Provenance](provenance.md) · [Training example](../training/go-scratch.md) · [Source](../../scripts/token_pool/) · [Tests](../../tests/test_token_pool.py)

A source file can be inventoried, approved for a particular exercise, selected in a draw and never actually read by a trainer. Keep evidence for each step. This example separates those counts using immutable local snapshots. It works with UTF-8 text in any language.

| Question | Evidence | Unit |
|---|---|---|
| What do we have? | Source manifest → catalog and inventory | Observations, distinct content, bytes and source tokens |
| What can we use? | Separately supplied decisions for this catalog | Whole files and individual exercise windows |
| What did we select? | Recipe → ordered rows, credits and receipt | Supervised positions and answer labels |
| What did a worker consume? | Explicit events joined to a verified draw | Primary and replay positions, counted separately |

For repeated draws, [load the SQLite example](token-pool-sqlite.md) to inspect capacity, compare budgets and reconstruct only selected rows.

## Try the complete workflow

From the repository root, use Python 3.12. The CLI runs without third-party packages. It never downloads, collects, admits, trains or publishes anything. Use a fresh directory per run.

```sh
set -e
umask 077
work=$(mktemp -d)
d="$work/fixture"
python3.12 -S -m scripts.token_pool demo "$d"
python3.12 -S -m scripts.token_pool status "$d/pool" "$d/review/decisions.json"
python3.12 -S -m scripts.token_pool verify "$d/files" "$d/pool" \
  "$d/review/decisions.json" "$d/review/recipe.json" "$d/dataset"
python3.12 -S -m scripts.token_pool exposure "$d/files" "$d/pool" \
  "$d/review/decisions.json" "$d/review/recipe.json" "$d/dataset" "$d/example-events.jsonl"
```

The [fixture](../../scripts/token_pool/example.py) invents six short files totaling 178 byte tokens. One is held, one is protected and one is still a candidate. One whole file contributes 31 source tokens. The two exercise-only parents contain another 79 tokens, but the draw uses only their specified windows. The three rows contain **89 supervised positions** and **seven answer labels**. The example events simulate one row consumed twice, once during replay. The other two rows receive no exposure credit.

### Rebuild and compare snapshots

Continue in the same shell. The second catalog should be byte-identical. The CLI refuses to overwrite an existing directory.

```sh
python3.12 -S -m scripts.token_pool index "$d/files" "$d/sources.jsonl" "$work/pool2" --prior "$d/pool"
python3.12 -S -m scripts.token_pool diff "$d/pool" "$work/pool2"
python3.12 -S -m scripts.token_pool build "$d/files" "$work/pool2" \
  "$d/review/decisions.json" "$d/review/recipe.json" "$work/draw2"
cmp "$d/dataset/rows.jsonl" "$work/draw2/rows.jsonl"
cmp "$d/dataset/receipt.json" "$work/draw2/receipt.json"
```

Indexing always reads and hashes current bytes and metadata. With `--prior`, it reuses only a matching content digest's token count and token digest under the same tokenizer specification. A new revision or credit can change a record ID without changing the token pool. `diff` reports both observation turnover and net distinct tokens. A changed catalog needs a corresponding decision snapshot.

## Using your own reviewed inputs

Keep all inputs and outputs private. Token vectors can reconstruct text. Even hashes, file paths, counts and credit references can reveal sensitive information. Keep source, evaluation fixtures, credit records and generated data out of Git. Process only material you are permitted to inspect, on a trusted, stable local filesystem. Do not point the example at a production inventory.

### 1. Describe sources

Provide one JSON object per line. All fields below are required strings. Use a local path relative to the declared source root. Each file path occurs once. An observation identifies a particular provenance record, while the content hash identifies identical bytes across paths.

```json
{"owner":"a","origin":"fictional/a","revision":"v1","path":"twice.py","language":"python","kind":"implementation","license":"MIT","credit":"example-a","split":"train"}
```

Use stable owner keys, immutable revisions, an origin that resolves to the original file, and credit references that resolve to the required notices. Supply the split from an existing reviewed partition. The example accepts `train`, `validation` and `test`. Preserve separate kinds for implementations, tests and other material. The index records the metadata as supplied. It cannot determine license compatibility or authenticate a revision.

The [catalog](../../scripts/token_pool/catalog.py) adds SHA-256 of the bytes, byte length, tokenizer specification, token count, token digest and record ID. The ID hashes the complete enriched record before adding the ID field. Canonical JSON here uses sorted keys, UTF-8, compact separators and one trailing LF. The digest in `inventory.json` covers the ordered `catalog.jsonl`. Distinct token totals count identical source bytes once. Observation counts by kind, language and split retain all provenance records.

### 2. Supply current decisions

`status` reads the catalog and decisions without opening the underlying files. See the generated `review/decisions.json` for actual IDs. The following illustrates the schema with abbreviated placeholders.

```json
{
  "edition": "review-v1",
  "catalog": "<catalog digest>",
  "whole": ["<record ID>"],
  "exercises": [{"parent":"<another record ID>","bounds":[23,46,51,52],"role":"expression"}],
  "held": [],
  "withdrawn_owners": []
}
```

- Use the **record ID** for grants and holds. Never extend permission to another origin just because its bytes match. The example rejects ambiguous draws from multiple approved aliases.
- An exercise uses original zero-based, half-open byte offsets `[left, start, end, right]`. Prefix, answer and suffix are `[left,start)`, `[start,end)` and `[end,right)`. Boundaries must preserve UTF-8. Both sides must be present. Equal start and end explicitly teach an immediate stop. An exercise alone gives no whole-file permission.
- In this example, withdrawals, owners with evaluation material, and holds block selection in that order. Exact copies of blocked content are also blocked. Candidates stay recorded. A parent with both grants receives one credit record. Observation token counts in the status report describe full files, including exercise-only parents. Never add those to the selected training positions.
- Supply a trusted current decision export every time. Old files can be internally consistent after an external withdrawal. The CLI has no access to live registries, owner aliases, legal decisions, protected prompt banks or near-copy screens. Its checks supplement those upstream reviews.

### 3. Select and verify

The fixture uses this recipe. The example numbers are small so every selected row can be inspected.

```json
{"seed":17,"context":96,"max_targets":128,"max_owner_targets":64}
```

Optionally include nonempty lists of unique strings in `languages` and `kinds` to sample a subset of the source records. For example, `"kinds":["implementation"]` refers to the source kind, independent of the row types `ordinary`, `edit` and `stop`. Duplicate windows on a parent are rejected before sampling.

The [builder](../../scripts/token_pool/dataset.py) reopens authorized parents, checks source and token digests, and encodes each exercise segment separately. It ranks rows by SHA-256 of the canonical pair of seed and row ID. In that order it takes each row that fits the framed context, per-owner and total supervised-position budgets. Oversized rows are skipped whole. Skips appear in the receipt and never change the input inventory or permissions. This greedy selection can leave unused capacity. Repeated selected infill prompts fail the build for review.

The output directory contains three files.

| File | Use |
|---|---|
| `rows.jsonl` | Ordered ordinary content IDs or separate prefix, suffix and answer IDs, with row ID, parent ID, role, bounds, length, targets and answer-label counts |
| `credits.jsonl` | One source record per selected parent, including exercise-only parents |
| `receipt.json` | Current decision digest, edition, recipe, exclusions, selection counts, peak owner targets and file digests |

The receipt is written last. Keep incomplete outputs separate and use a fresh path for retries. `verify` regenerates the complete draw, including credits and receipt, and compares the bytes. Pin these inputs and the receipt independently before relying on them. A successful verification proves agreement with the supplied inputs. It does not approve a fit or a release.

### 4. Use the verified rows

The CLI uses byte IDs offset by five. This is a reversible example tokenizer, distinct from the Go research vocabulary. For a custom tokenizer, pass a [Tokenizer](../../scripts/token_pool/catalog.py) to the Python functions by keyword. Bind its identity to its implementation, model and settings. The callable receives a string and returns integer IDs from five up to the vocabulary size minus one. It must preserve emptiness. Leave framing to the trainer.

The optional bridge below uses the training environment with PyTorch installed. Pass the fixture directory as the first argument to a script containing this snippet. It checks packing without taking an optimizer step.

```python
from pathlib import Path
import sys
from scripts.token_pool.dataset import training_rows, verify
from scripts.go_scratch.demo import TINY
from scripts.go_scratch.training import Update, pack

d = Path(sys.argv[1])
report, rows = verify(d / "files", d / "pool", d / "review/decisions.json",
                      d / "review/recipe.json", d / "dataset")
update = Update(tuple(training_rows(rows)), learning_rate=0.0006, answer_weight=8)
batches, denominator = pack(update, TINY, microbatch=2)
assert denominator == report["targets"] + 7 * report["answer_labels"] == 138
```

Ordinary sequences predict each next token, including the final EOS. Infill keeps the context content, ignores two supplied marker targets and supervises the answer plus EOS. For larger draws, plan update boundaries separately, including padding, repeated rows and owner exposure. The reference implementation keeps the candidate rows in memory and expects small, pre-sized examples.

### 5. Record observed use

To measure consumption, record one JSON object per worker event. The fixture's `example-events.jsonl` contains two simulated events for the same row.

| Field | Value |
|---|---|
| `receipt_sha256` | Lowercase SHA-256 of the exact bytes of `receipt.json`, including its final line feed |
| `row` | Row ID from `rows.jsonl` |
| `run` | Stable identifier for this run |
| `step` | One-based update number |
| `slot` | Zero-based position within the update |
| `phase` | `primary` or `replay` |

The full receipt ties a log to the recipe and decision edition even when another draw contains identical rows. Keep the original log with its receipt. Never relabel an old event for a new edition.

The CLI verifies the draw, rejects unknown rows, mismatched receipts and duplicate run/step/slot/phase combinations, then counts events by phase. A replay must match its primary row if the log includes both. The report counts replays missing their primary separately. Compare the log with a separate completion record to detect missing events before claiming complete coverage.

For production-scale studies, the [Go methods](../research/go/scratch/methods.md) also describe the checks on actual editor rendering, matched controls, scheduling and evaluation. The generic demonstration omits the private source and function indexes, automated collection, language-specific parsing, duplicate-family analysis and deployment machinery.
