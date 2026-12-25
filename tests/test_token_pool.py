"""The offline pool fixtures use invented input files and no inventory services."""
from contextlib import redirect_stdout
from dataclasses import replace
import importlib.util
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from scripts.token_pool.__main__ import main
from scripts.token_pool.catalog import BYTE, Tokenizer, changes, encode, index, read, records
from scripts.token_pool.dataset import build, exposure, status, training_rows, verify
from scripts.token_pool.example import demo


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "fixture"
        self.summary = demo(self.path)
        self.root = self.path / "files"
        self.sources = self.path / "sources.jsonl"
        self.pool = self.path / "pool"
        self.decisions = self.path / "review/decisions.json"
        self.recipe = self.path / "review/recipe.json"
        self.out = self.path / "dataset"
        self.args = (self.root, self.pool, self.decisions, self.recipe)
        self.ids = {r["path"]: r["id"] for r in records(self.pool / "catalog.jsonl")}

    def change(self, path, **fields):
        path.write_bytes(encode(dict(read(path), **fields)))

    def test_census_separate_from_draw(self):
        inv = self.summary["inventory"]
        self.assertEqual((inv["observations"], inv["distinct_tokens"]), (6, 178))
        result, rows = verify(*self.args, self.out)
        self.assertEqual(result["permissions"]["observations"],
                         dict(whole=1, held=1, exercise_only=2, protected=1, candidate=1))
        self.assertEqual((result["whole_source_tokens"], result["targets"], result["answer_labels"]),
                         (31, 89, 7))
        self.assertEqual(result["by_kind"], dict(edit=1, stop=1, ordinary=1))
        self.assertEqual(result["permissions"]["blocked_requests"], 1)
        self.assertEqual(result["exercise_only_parents"], 2)
        credits = list(records(self.out / "credits.jsonl"))
        self.assertEqual({c["id"] for c in credits}, {r["parent"] for r in rows})
        self.assertTrue(all(c["credit"] and c["license"] and c["revision"] for c in credits))
        self.assertEqual(next(r["answer"] for r in rows if r["kind"] == "stop"), ())
        edit = next(r for r in rows if r["kind"] == "edit")
        self.assertNotIn("tokens", edit)
        self.assertEqual(edit["answer"], BYTE.ids(b"x + 1"))
        self.assertEqual(edit["prefix"], BYTE.ids(b"def inc(x):\n    return "))

    def test_stable_ids_and_order_and_no_overwrite(self):
        original = self.sources.read_bytes().splitlines(keepends=True)
        self.sources.write_bytes(b"".join(reversed(original)))
        new = self.path / "new"
        self.assertEqual(index(self.root, self.sources, new), self.summary["inventory"])
        d = read(self.decisions)
        self.change(self.decisions, exercises=d["exercises"][::-1], whole=d["whole"][::-1])
        result = build(*self.args, self.path / "draw2")
        self.assertEqual(result["files"], self.summary["draw"]["files"])
        with self.assertRaises(FileExistsError):
            build(*self.args, self.out)

    def test_metadata_revision_and_exact_alias(self):
        obs = list(records(self.sources))
        (self.root / "alias.py").write_bytes((self.root / "twice.py").read_bytes())
        obs.append(dict(obs[0], path="alias.py", owner="other"))
        obs[1]["revision"] = "v2"
        self.sources.write_bytes(b"".join(map(encode, obs)))
        pool2 = self.path / "pool2"
        new = index(self.root, self.sources, pool2)
        diff = changes(self.pool, pool2)
        self.assertEqual((new["observations"], new["distinct_files"]), (7, 6))
        self.assertEqual((diff["observations_added"], diff["observations_removed"], diff["net_tokens"]),
                         (2, 1, 0))
        with self.assertRaisesRegex(ValueError, "stale"):
            status(pool2, self.decisions)
        self.change(self.decisions, catalog=new["catalog"])
        with self.assertRaisesRegex(ValueError, "parent"):
            status(pool2, self.decisions)
        self.change(self.decisions, exercises=[], withdrawn_owners=["other"])
        self.assertEqual(status(pool2, self.decisions)["eligible_requests"], 0)
        alias = next(r["id"] for r in records(pool2 / "catalog.jsonl") if r["path"] == "alias.py")
        self.change(self.decisions, withdrawn_owners=[], whole=[alias, self.ids["twice.py"]])
        with self.assertRaisesRegex(ValueError, "aliases"):
            status(pool2, self.decisions)

    def test_incremental_equivalence_and_tokenizer_isolation(self):
        calls = []

        def observe(text):
            calls.append(text)
            return BYTE.tokenize(text)

        changed = "def revised(): pass"
        (self.root / "unused.py").write_text(changed)
        warm, cold = self.path / "warm", self.path / "cold"
        warm_report = index(self.root, self.sources, warm, tokenizer=replace(BYTE, tokenize=observe),
                            prior=self.pool)
        self.assertEqual(calls, [changed])
        self.assertEqual(warm_report, index(self.root, self.sources, cold))
        self.assertEqual((cold / "catalog.jsonl").read_bytes(), (warm / "catalog.jsonl").read_bytes())
        self.assertEqual(changes(self.pool, warm)["net_tokens"], len(changed) - 23)
        with self.assertRaisesRegex(ValueError, "tokenizer"):
            index(self.root, self.sources, self.path / "mixed", tokenizer=replace(BYTE, identity="other"),
                  prior=self.pool)

    def test_standalone_custom_tokenizer(self):
        # A demonstrator that uses one ID per Unicode codepoint, including non-ASCII input.
        codec = Tokenizer("codepoints-v1", 0x110005, lambda s: [ord(c) + 5 for c in s])
        body = "x = 'π'\n"
        (self.root / "inc.py").write_text(body)
        pool = self.path / "unicode"
        inv = index(self.root, self.sources, pool, tokenizer=codec)
        entry = next(r for r in records(pool / "catalog.jsonl") if r["path"] == "inc.py")
        self.assertEqual((entry["bytes"], entry["tokens"]), (9, 8))
        exercise = dict(parent=entry["id"], bounds=[0, 5, 7, 9], role="letter")
        self.change(self.decisions, catalog=inv["catalog"], whole=[], held=[], exercises=[exercise])
        out = self.path / "letter"
        args = self.root, pool, self.decisions, self.recipe, out
        build(*args, tokenizer=codec)
        report, rows = verify(*args, tokenizer=codec)
        self.assertEqual(report["whole_source_tokens"], 0)
        self.assertEqual(rows[0]["answer"], (ord("π") + 5,))
        exercise["bounds"][2] = 6
        self.change(self.decisions, exercises=[exercise])
        with self.assertRaises(UnicodeDecodeError):
            verify(*args, tokenizer=codec)

    def test_changing_current_permissions_invalidates_old_output(self):
        self.change(self.decisions, withdrawn_owners=["b"])
        with self.assertRaisesRegex(ValueError, "differs"):
            verify(*self.args, self.out)
        out = self.path / "draw2"
        result = build(*self.args, out)
        self.assertEqual(result["rows"], 2)
        self.assertNotIn(self.ids["inc.py"], {r["parent"] for r in records(out / "rows.jsonl")})

    def test_validation_owner_and_duplicate_content_cannot_enter_training(self):
        obs = list(records(self.sources))
        obs[-1]["owner"] = "a"
        (self.root / "control.py").write_bytes((self.root / "inc.py").read_bytes())
        self.sources.write_bytes(b"".join(map(encode, obs)))
        pool = self.path / "changed"
        snapshot = index(self.root, self.sources, pool)
        self.change(self.decisions, catalog=snapshot["catalog"])
        self.assertEqual(status(pool, self.decisions)["eligible_requests"], 1)
        self.assertEqual(build(self.root, pool, self.decisions, self.recipe, self.path / "safe")["by_kind"],
                         {"stop": 1})

    def test_physical_limits_do_not_change_permissions(self):
        permissions = status(self.pool, self.decisions)
        for i, (field, expected) in enumerate([("max_targets", "total_budget"),
                                               ("max_owner_targets", "owner_budget"),
                                               ("context", "context")]):
            recipe = self.path / f"recipe{i}"
            recipe.write_bytes(encode(dict(read(self.recipe), **{field: 31 if field == "context" else 30})))
            out = self.path / f"trial{i}"
            result = build(self.root, self.pool, self.decisions, recipe, out)
            self.assertGreater(result["omitted"][expected], 0)
            self.assertEqual(result["permissions"], permissions)
        self.assertEqual(status(self.pool, self.decisions), permissions)

    def test_dual_permissions_do_not_double_count_parent(self):
        self.change(self.decisions, whole=[self.ids["inc.py"]])
        self.change(self.recipe, max_owner_targets=128)
        result = build(*self.args, self.path / "mixed")
        self.assertEqual((result["distinct_parents"], result["shared_parents"], result["rows"]), (2, 1, 3))
        self.assertEqual(result["whole_source_tokens"], 52)

    def test_reject_bounds_and_prompt_conflicts(self):
        exercise = read(self.decisions)["exercises"][0]
        for coords in [[0, 0, 1, 10], [0, 5, 2, 12], [0, 1, 2, 999], [False, 1, 3, 5]]:
            self.change(self.decisions, exercises=[dict(exercise, bounds=coords)])
            with self.assertRaisesRegex(ValueError, "bounds|offsets"):
                status(self.pool, self.decisions)
        self.change(self.decisions, exercises=[exercise, dict(exercise, role="other")])
        with self.assertRaisesRegex(ValueError, "repeated"):
            build(*self.args, self.path / "conflict")

    def test_utf8_and_path_boundaries(self):
        with self.assertRaises(UnicodeDecodeError):
            BYTE.ids("π".encode()[:1])
        original = next(records(self.sources))
        (self.root / "outside").symlink_to(self.sources)
        for path in ("../sources.jsonl", "outside", str(self.sources.resolve())):
            self.sources.write_bytes(encode(dict(original, path=path)))
            with self.assertRaisesRegex(ValueError, "root|relative"):
                index(self.root, self.sources, self.path / "bad")

    def test_source_and_tokenizer_drift(self):
        with self.assertRaisesRegex(ValueError, "tokenizer"):
            verify(*self.args, self.out, tokenizer=replace(BYTE, identity="other"))
        with self.assertRaisesRegex(ValueError, "tokens"):
            verify(*self.args, self.out, tokenizer=replace(BYTE, tokenize=lambda s: (42,) * len(s)))
        with self.assertRaisesRegex(ValueError, "framing"):
            Tokenizer("invalid", 8, lambda s: [3]).ids(b"abc")
        (self.root / "twice.py").write_text("changed")
        with self.assertRaisesRegex(ValueError, "drift"):
            verify(*self.args, self.out)

    def test_receipt_and_file_tampering(self):
        for path in [self.out / n for n in ("receipt.json", "rows.jsonl", "credits.jsonl")] + [
            self.pool / "catalog.jsonl", self.pool / "inventory.json"
        ]:
            before = path.read_bytes()
            if path.name == "inventory.json":
                self.change(path, distinct_tokens=1)
            else:
                path.write_bytes(before + b" ")
            with self.assertRaises(ValueError):
                verify(*self.args, self.out)
            path.write_bytes(before)

    def test_count_only_reported_exposure(self):
        report, rows = verify(*self.args, self.out)
        events = self.path / "example-events.jsonl"
        result = exposure(report, rows, events)
        self.assertEqual(result["distinct_rows"], 1)
        self.assertEqual(result["primary"], result["replay"])
        self.assertEqual(result["primary"]["targets"], rows[0]["targets"])
        one = next(records(events))
        for event in (one, dict(one, receipt_sha256="wrong"), dict(one, row="wrong"), dict(one, step=0)):
            events.write_bytes(encode(one) + encode(event))
            with self.assertRaises(ValueError):
                exposure(report, rows, events)
        events.write_bytes(b"")
        self.assertEqual(exposure(report, rows, events)["primary"]["events"], 0)

    def test_exposure_is_bound_to_decisions_even_when_rows_match(self):
        self.change(self.decisions, edition="fixture-v2")
        new = self.path / "new-edition"
        build(*self.args, new)
        report, rows = verify(*self.args, new)
        self.assertEqual(report["files"], self.summary["draw"]["files"])
        self.assertNotEqual(report["permissions"], self.summary["draw"]["permissions"])
        with self.assertRaisesRegex(ValueError, "invalid exposure event"):
            exposure(report, rows, self.path / "example-events.jsonl")

    def test_replay_linkage_is_order_independent(self):
        report, rows = verify(*self.args, self.out)
        path = self.path / "example-events.jsonl"
        primary, replay = records(path)
        path.write_bytes(encode(replay))
        self.assertEqual(exposure(report, rows, path)["replays_without_primary"], 1)
        path.write_bytes(encode(replay) + encode(primary))
        self.assertEqual(exposure(report, rows, path)["replays_without_primary"], 0)
        path.write_bytes(encode(dict(replay, row=rows[1]["id"])) + encode(primary))
        with self.assertRaisesRegex(ValueError, "replay changed"):
            exposure(report, rows, path)

    def test_cli_reports_no_source_fields(self):
        out = StringIO()
        with redirect_stdout(out):
            main(["verify", *map(str, self.args), str(self.out)])
        self.assertEqual(json.loads(out.getvalue()), self.summary["draw"])
        self.assertNotIn("inc.py", out.getvalue())
        self.assertNotIn("fictional/", out.getvalue())

    @unittest.skipUnless(importlib.util.find_spec("torch"), "optional PyTorch bridge")
    def test_trainer_target_parity(self):
        from scripts.go_scratch.demo import TINY
        from scripts.go_scratch.training import Update, pack
        result, rows = verify(*self.args, self.out)
        update = Update(tuple(training_rows(rows)), 0.0006, 8)
        batches, total = pack(update, TINY, 2)
        self.assertEqual(sum(int(y.ne(4).sum()) for x, y, w in batches), result["targets"])
        self.assertEqual(total, result["targets"] + 7 * result["answer_labels"])
