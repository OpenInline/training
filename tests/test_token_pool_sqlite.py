from contextlib import closing, redirect_stdout
from io import StringIO
from pathlib import Path
import sqlite3
import tempfile
import unittest

from scripts.token_pool.__main__ import main
from scripts.token_pool.benchmark import benchmark
from scripts.token_pool.catalog import BYTE, Tokenizer, digest, encode, read, records, index
from scripts.token_pool.database import build_sqlite, load_sqlite
from scripts.token_pool.dataset import build, verify, exposure
from scripts.token_pool.example import demo


class SQLiteDrawTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        d = self.path / "fixture"
        demo(d)
        self.root, self.pool = d / "files", d / "pool"
        self.decisions, self.recipe = d / "review/decisions.json", d / "review/recipe.json"
        self.inputs = self.root, self.pool, self.decisions
        self.args = (*self.inputs, self.recipe)
        self.cache = self.path / "cache ? #"
        self.db = self.cache / "pool.sqlite"
        self.out = self.path / "indexed"
        self.receipt = load_sqlite(*self.inputs, self.cache)

    def draw(self, **opts):
        return build_sqlite(*self.args, self.out, cache=self.cache, **opts)

    def change(self, path, **fields):
        path.write_bytes(encode(dict(read(path), **fields)))

    def test_metadata_schema_and_plans(self):
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchall(), [("ok",)])
            self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())
            self.assertEqual(db.execute("SELECT sum(observations), sum(source_tokens) FROM inventory").fetchone(),
                             (6, 178))
            self.assertEqual(db.execute("SELECT sum(requests),sum(targets),sum(answer_labels) FROM capacity")
                             .fetchone(), (3, 89, 7))
            self.assertEqual(db.execute("SELECT count(*) FROM candidates c JOIN sources s ON c.parent=s.id "
                                        "WHERE s.state IN ('held','candidate','protected')").fetchone(), (0,))
            plan = db.execute("EXPLAIN QUERY PLAN SELECT * FROM candidates ORDER BY priority,id").fetchall()
            self.assertIn("draw_order", str(plan))
            self.assertNotIn("TEMP B-TREE", str(plan))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE candidates SET z=NULL WHERE kind='edit'")
        with self.assertRaises(FileExistsError):
            load_sqlite(*self.inputs, self.cache)

    def test_fast_path_cli_and_independent_verification(self):
        out = StringIO()
        cache = self.path / "cli"
        with redirect_stdout(out):
            main(["load-sqlite", *map(str, self.inputs), str(cache), "--seed", "99"])
            main(["build", *map(str, self.args), str(self.out), "--sqlite", str(cache)])
            main(["verify", *map(str, self.args), str(self.out)])
        self.assertNotIn("inc.py", out.getvalue())
        for f in (self.root.parent / "dataset").iterdir():
            self.assertEqual((self.out / f.name).read_bytes(), f.read_bytes())

    def test_context_seed_and_budget_parity(self):
        cases = [dict(seed=-2), dict(max_targets=32), dict(max_owner_targets=30),
                 dict(context=32), dict(context=2**64, languages=["python"], kinds=["implementation"])]
        for n, delta in enumerate(cases):
            self.recipe.write_bytes(encode(dict(dict(seed=17, context=96, max_targets=128, max_owner_targets=64),
                                                **delta)))
            self.out = self.path / str(n)
            self.assertEqual(self.draw(), verify(*self.args, self.out)[0])

    def test_restricted_draw_tokenizes_only_selected_parent(self):
        self.change(self.recipe, max_targets=32)
        seen = []
        tok = Tokenizer(BYTE.identity, BYTE.vocab, lambda text: seen.append(text) or BYTE.tokenize(text))
        self.assertEqual(self.draw(tokenizer=tok)["rows"], 1)
        self.assertEqual(sum(text.startswith(("def ", "# outside")) and text.endswith("\n") for text in seen), 1)
        verify(*self.args, self.out)

    def test_rehash_even_an_unselected_source(self):
        self.change(self.recipe, max_targets=32)
        baseline = self.path / "baseline"
        build(*self.args, baseline)
        chosen = next(records(baseline / "credits.jsonl"))["path"]
        other = next(p for p in ("twice.py", "empty.py", "inc.py") if p != chosen)
        (self.root / other).write_text("drift")
        with self.assertRaisesRegex(ValueError, "source drift"):
            self.draw()
        self.assertFalse(self.out.exists())

    def test_withdrawal_and_new_cache(self):
        self.change(self.decisions, withdrawn_owners=["b"])
        with self.assertRaisesRegex(ValueError, "stale"):
            self.draw()
        self.cache = self.path / "new"
        load_sqlite(*self.inputs, self.cache)
        self.assertEqual(self.draw()["rows"], 2)
        verify(*self.args, self.out)

    def test_duplicate_grants_block_even_before_sampling(self):
        items = read(self.decisions)["exercises"]
        self.change(self.decisions, exercises=items + [dict(items[0], role="other")])
        for fn, args in ((load_sqlite, self.inputs), (build, self.args)):
            with self.assertRaisesRegex(ValueError, "repeated exercise"):
                fn(*args, self.out)

    def test_corruption_and_resealed_cost(self):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("UPDATE candidates SET answer_labels=5 WHERE kind='edit'")
        with self.assertRaisesRegex(ValueError, "changed SQLite"):
            self.draw()
        self.change(self.cache / "cache.json", database=digest(self.db.read_bytes()))
        with self.assertRaisesRegex(ValueError, "indexed row"):
            self.draw()
        self.assertFalse(self.out.exists())

    def test_subsets_and_parameter_binding(self):
        entries = list(records(self.root.parent / "sources.jsonl"))
        entries[0]["kind"] = "example"
        entries[0]["language"] = "other"
        source = self.path / "manifest"
        source.write_bytes(b"".join(map(encode, entries)))
        self.pool = self.path / "pool2"
        changed = index(self.root, source, self.pool)
        ordinary = next(x["id"] for x in records(self.pool / "catalog.jsonl") if x["kind"] == "example")
        self.change(self.decisions, catalog=changed["catalog"], whole=[ordinary])
        self.cache = self.path / "new"
        self.args = (self.root, self.pool, self.decisions, self.recipe)
        load_sqlite(*self.args[:3], self.cache)
        self.change(self.recipe, languages=["other", "one's language"], kinds=["example"])
        self.assertEqual(self.draw()["omitted"], {"subset": 2})
        verify(*self.args, self.out)
        self.change(self.recipe, kinds=[])
        with self.assertRaisesRegex(ValueError, "empty recipe"):
            self.draw()

    def test_exposure_rejects_incomplete_or_misordered_rows(self):
        self.draw()
        report, rows = verify(*self.args, self.out)
        for bad in (rows[:-1], rows[::-1]):
            with self.assertRaisesRegex(ValueError, "complete verified draw"):
                exposure(report, bad, self.root.parent / "example-events.jsonl")

    def test_synthetic_benchmark(self):
        self.assertTrue(benchmark(self.path, files=4, take=2, repeats=2)["identical"])

    def test_reject_malformed_catalog_even_with_updated_hashes(self):
        rows = list(records(self.pool / "catalog.jsonl"))
        row = rows[0]
        del row["id"]
        row["tokens"] = -1
        row["id"] = digest(encode(row))
        body = b"".join(map(encode, rows))
        (self.pool / "catalog.jsonl").write_bytes(body)
        self.change(self.pool / "inventory.json", catalog=digest(body))
        with self.assertRaisesRegex(ValueError, "catalog measurements"):
            self.draw()

    def test_same_parent_two_windows_and_ordinary(self):
        d = read(self.decisions)
        example = d["exercises"][0]
        alternate = dict(example, bounds=[23, 46, 46, 52], role="intact")
        self.change(self.decisions, whole=d["whole"] + [example["parent"]],
                    exercises=d["exercises"] + [alternate])
        self.change(self.recipe, max_targets=1000, max_owner_targets=1000)
        self.cache = self.path / "multiple"
        load_sqlite(*self.inputs, self.cache)
        data = self.draw()
        self.assertEqual((data["rows"], data["shared_parents"]), (5, 1))
        self.assertEqual(data, verify(*self.args, self.out)[0])

    def test_bad_byte_boundaries_leave_no_cache_receipt(self):
        entries = list(records(self.root.parent / "sources.jsonl"))
        (self.root / "twice.py").write_bytes("abcßde".encode())
        self.pool = self.path / "utf"
        inv = index(self.root, self.root.parent / "sources.jsonl", self.pool)
        key = next(x["id"] for x in records(self.pool / "catalog.jsonl") if x["path"] == entries[0]["path"])
        self.change(self.decisions, catalog=inv["catalog"], whole=[],
                    exercises=[dict(parent=key, bounds=[0, 4, 5, 7], role="test")])
        dest = self.path / "partial"
        with self.assertRaises(UnicodeError):
            load_sqlite(self.root, self.pool, self.decisions, dest)
        self.assertFalse((dest / "cache.json").exists())
