# Build repeated datasets with SQLite

[Token pool walkthrough](token-pool.md) · [Schema](../../scripts/token_pool/schema.sql) · [Loader and draw](../../scripts/token_pool/database.py) · [Tests](../../tests/test_token_pool_sqlite.py)

Use the plain JSONL builder for a small, one-time draw. Load a SQLite snapshot when you want to compare several contexts, owner budgets or language mixes over the same reviewed pool. Both paths write the same ordered rows, credits and receipt. The full verifier always reconstructs the draw from the original inputs.

The database holds metadata, byte coordinates and counts. Source bodies and token vectors stay outside it. Each snapshot represents one catalog, one set of decisions and one tokenizer. Keep it private. Even owner identifiers and file paths can disclose sensitive information.

## Try it with invented data

From the repository root, use Python 3.12 with its standard `sqlite3` module. Everything below works offline. The output directory must be new.

```sh
set -eu
umask 077
work=$(mktemp -d)
d="$work/fixture"
python3.12 -S -m scripts.token_pool demo "$d"
python3.12 -S -m scripts.token_pool load-sqlite "$d/files" "$d/pool" \
  "$d/review/decisions.json" "$work/cache" --seed 17
python3.12 -S -m scripts.token_pool build "$d/files" "$d/pool" \
  "$d/review/decisions.json" "$d/review/recipe.json" "$work/draw" --sqlite "$work/cache"
python3.12 -S -m scripts.token_pool verify "$d/files" "$d/pool" \
  "$d/review/decisions.json" "$d/review/recipe.json" "$work/draw"
for file in rows.jsonl credits.jsonl receipt.json; do
  cmp "$d/dataset/$file" "$work/draw/$file"
done
```

The fixture has six observations. Three eligible requests fit this recipe, giving **89 supervised positions** and **seven answer labels**. Each successful `cmp` is silent.

For real inputs, first [index a reviewed source manifest and supply current decisions](token-pool.md#using-your-own-reviewed-inputs). Pass the resulting catalog **directory** as the second argument of `load-sqlite`. Pass the **cache directory** to `--sqlite`. The individual database file is for read-only SQL inspection.

## Inspect the pool before choosing a budget

| Object | Grain | Why it matters |
|---|---|---|
| `snapshot` | One per database | Binds the catalog, decisions, edition, tokenizer and precomputed ordering seed |
| `sources` | One observation per provenance record | Stable record ID, content hash, credit, license, owner, language, source kind, split and current state |
| `candidates` | One permitted whole file or exercise | Parent record ID, role, row kind, optional byte bounds, framed length, costs and seeded priority |
| `inventory` | Language × source kind × state | Observation counts and full-file tokens, including aliases |
| `capacity` | Language × source kind × row kind | Available requests and target costs before recipe limits |

A source can have many windows and a whole-file request. Sum file tokens on the source side, counting identical hashes once for distinct content. Sum supervised targets on the candidate side. Joining first and summing file tokens would count the same file once per request. A file approved only for a window contributes zero whole-file capacity.

Inspect the synthetic snapshot in the same shell. The queries use the optional SQLite command-line client. Without it, run the same SQL through Python's `sqlite3.connect` using a read-only URI.

```sh
sqlite3 -readonly -header -column "$work/cache/pool.sqlite" <<'SQL'
SELECT * FROM inventory ORDER BY language, kind, state;
SELECT * FROM capacity ORDER BY language, source_kind, row_kind;
SELECT count(*) AS distinct_files, sum(tokens) AS distinct_tokens
FROM (SELECT sha256, max(tokens) AS tokens FROM sources GROUP BY sha256);
SELECT s.owner, count(*) AS requests, sum(c.targets) AS targets
FROM candidates c JOIN sources s ON s.id = c.parent
WHERE c.length <= 31
GROUP BY s.owner ORDER BY targets DESC, s.owner;
EXPLAIN QUERY PLAN
SELECT id, parent, targets FROM candidates ORDER BY priority, id;
SQL
```

Expect six distinct files and 178 distinct source tokens. The 31-position context admits only the stop with 28 targets. The edit and stop each need three more framed positions than their target counts. The ordering query can scan the `draw_order` index without a temporary sort. A scan of a small covering index can be efficient. Check the actual plan on your data.

## Make a second draw without rebuilding the index

```sh
cat > "$work/small.json" <<'JSON'
{"seed":17,"context":31,"max_targets":64,"max_owner_targets":32,"languages":["python"],"kinds":["implementation"]}
JSON
python3.12 -S -m scripts.token_pool build "$d/files" "$d/pool" \
  "$d/review/decisions.json" "$work/small.json" "$work/small" --sqlite "$work/cache"
python3.12 -S -m scripts.token_pool verify "$d/files" "$d/pool" \
  "$d/review/decisions.json" "$work/small.json" "$work/small"
```

The receipt should show one stop row, 28 targets and two context omissions. The optional lists select source metadata. They leave catalog membership and permissions unchanged. A different recipe seed also works. It computes a new deterministic order at query time, which may require sorting. Precompute the most common seed when loading.

1. **Load once.** The loader resolves decisions and blocked aliases, checks the authorized sources, encodes each permitted window and writes its ID and costs. It checks foreign keys and database integrity before writing `cache.json` last.
2. **Select on metadata.** Each draw reopens the original catalog and decisions, checks the cache receipt and database digest, then applies the recipe subset and framed context in SQL. The same greedy budget logic as the plain builder processes the ordered cursor. Rows must fit both remaining budgets.
3. **Reconstruct.** The builder still reads and hashes every eligible parent to catch changes, even to unselected files. It tokenizes only selected parents and their requested windows. It checks row identities, costs, duplicate prompts and credits before writing.
4. **Verify independently of SQLite.** Before using a chosen draw, run `verify` on trusted current inputs. It fully encodes the candidates, reconstructs selection without the database and compares every output byte. Selection receipts describe planned usage. [Worker events](token-pool.md#5-record-observed-use) record actual consumption.

## Measure the trade-off

```sh
python3.12 -S -m scripts.token_pool.benchmark --files 512 --take 32 --repeats 5
python3.12 -S -m scripts.token_pool.benchmark --files 512 --take 512 --repeats 5
```

The [benchmark](../../scripts/token_pool/benchmark.py) creates temporary 4 KiB synthetic files, alternates builder order, compares all three output files on every repetition and verifies the last indexed draw. Each file has a different owner. Timings separate initial catalog creation, SQLite load, median build and final verification. Compare the one-time load against the per-draw savings. When savings are positive, the cache pays off after roughly `load_seconds / (jsonl_seconds - sqlite_seconds)` draws. Include final verification in your total either way.

On one Apple Silicon workstation, selecting 32 of 512 files took about 0.23 s per plain draw and 0.05 s per indexed draw after a 0.24 s load. At that size, two draws covered the setup cost. Taking all 512 took about 0.29 s per draw either way. These are warm local examples with a byte tokenizer. Measure your own tokenizer, storage, selection ratio and memory usage.

## Operating boundaries

- Use a private, stable directory. The loader refuses existing outputs. A missing receipt means the cache is incomplete. Rebuild in a fresh directory after a withdrawal, new decision edition, changed source, schema or tokenizer. Re-index changed sources first.
- The reader opens a closed immutable database in read-only mode. Never use this mode on a changing production database. Keep the receipt with the snapshot and separately pin trusted inputs. Hashes alone cannot authenticate an untrusted database or discover an external withdrawal.
- The loader streams candidate tokenization into SQLite. The builders retain source metadata, permissions and selected rows in memory. Full verification buffers all candidates. For very large pools, budget for these costs and consider a separate disk-backed verifier.
- For a continuously updated inventory, test partial indexes for sparse exclusions and protected splits on a copy. Compare query plans, ordered identities, credit records and permission totals before and after. Include index maintenance in import benchmarks. Keep the existing review and withdrawal checks in the selection path.

## Scaling to a shared inventory

For an inventory with multiple producers, give one component ownership of writes. Keep a history of imports, source observations, withdrawals and reviewed decisions. Distinguish whole-file approval from permission for a specific window. Track consumption separately using the verified dataset digest and worker events. Keep source archives and large token arrays in private, content-addressed storage.

For each comparison, open a consistent read transaction and record the import head, review edition, tokenizer and withdrawal evidence. Resolve protected content and owner aliases once per snapshot. Reuse the validated metadata for budget previews. Check the inputs again before materializing any selected recipe. A changed registry or withdrawal list invalidates the preview.

Large catalogs often contain a small number of protected records. A partial index can cover that query without indexing all of the training data. Try the following on a disposable in-memory copy of the example. Never add indexes directly to a sealed snapshot because doing so changes its digest.

```sh
python3.12 -S - "$work/cache/pool.sqlite" <<'PY'
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

uri = Path(sys.argv[1]).resolve().as_uri() + "?mode=ro"
with closing(sqlite3.connect(uri, uri=True)) as source, closing(sqlite3.connect(":memory:")) as db:
    source.backup(db)
    query = "SELECT owner, sha256 FROM sources WHERE split IN ('validation','test')"
    before = sorted(db.execute(query))
    print(db.execute("EXPLAIN QUERY PLAN " + query).fetchall())
    db.execute("""CREATE INDEX review_lookup ON sources(owner, sha256)
                  WHERE split IN ('validation','test')""")
    print(db.execute("EXPLAIN QUERY PLAN " + query).fetchall())
    assert sorted(db.execute(query)) == before
PY
```

This lookup covers one part of a review. Preserve the full checks on holds, aliases, specific exercises and current withdrawals. For large databases, use a private disk copy and measure both individual queries and end-to-end selection. A faster lookup may make little difference when tokenization or writing dominates.
