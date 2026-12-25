"""No model weights, network, accelerator or developer checkout required."""

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from benchmark import copies, inputs, read_record, score
from check_adapter import check_config
from common import MANIFESTS, ROOT, model_dir, model_spec, sha, table, verify_manifests
from corpus import check_go_gap, check_splits, go_exclusions
from download import download_model, fetch_public
from md import dataset
from md.policy import measures
from pilot import read_config


class ManifestTests(unittest.TestCase):
    def test_frozen_indices(self):
        verify_manifests()
        functions = set()
        for split, n in [("train", 20000), ("dev", 257), ("final", 582)]:
            rows = table(MANIFESTS / f"go-{split}.tsv")
            self.assertEqual(len(rows), n)
            names = {x["function_hash"] for x in rows}
            self.assertEqual(len(names), n)
            self.assertFalse(functions & names)
            functions.update(names)
            for r in rows:
                self.assertGreater(int(r["length"]), 0)
                self.assertGreaterEqual(int(r["offset"]), 0)
                self.assertEqual(len(r["pair_id"]), 64)

    def test_go_selection_excludes_retired_gaps(self):
        excluded = go_exclusions()
        self.assertEqual(len(table(MANIFESTS / "go-exclusions.tsv")), 100)
        self.assertEqual(
            {field: len(values) for field, values in excluded.items()},
            {
                "pair_id": 73,
                "file_hash": 73,
                "cluster_hash": 73,
                "function_hash": 100,
                "prompt_hash": 100,
            },
        )
        rows = table(MANIFESTS / "go-train.tsv")
        for field in ("pair_id", "function_hash"):
            self.assertTrue(excluded[field].isdisjoint(r[field] for r in rows))

    def test_go_gap_rejects_each_excluded_fingerprint(self):
        gap = {"pair_id": "pair", "function_hash": "function"}
        source = {"fixed_content_sha256": "file", "near_cluster_id": 42}
        fingerprints = {
            "pair_id": "pair",
            "file_hash": "file",
            "cluster_hash": sha(b"42"),
            "function_hash": "function",
            "prompt_hash": "prompt",
        }
        allowed = {field: set() for field in fingerprints}
        check_go_gap(allowed, gap, source, "prompt")
        for field, value in fingerprints.items():
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                check_go_gap(allowed | {field: {value}}, gap, source, "prompt")

    def test_markdown_recipes(self):
        for s, n in [("train", 10200), ("validation", 450)]:
            rows = table(MANIFESTS / f"markdown-{s}.tsv")
            self.assertEqual(len(rows), n)
            self.assertEqual(
                Counter(r["domain"] for r in rows),
                {x: n // 3 for x in ("docs", "notes", "reports")},
            )
            self.assertEqual(sum(r["position"] == "fim" for r in rows), 7 * n // 10)
            # Exercise one real deterministic generator of each type, without external material.
            for source in (
                ("write", "replace", "pair", "extend") if s == "train" else ["write"]
            ):
                i, r = next(
                    (i, r) for i, r in enumerate(rows, 1) if r["source"] == source
                )
                x = dataset.reconstruct(r, i, s, {}, {})
                self.assertEqual(x, dataset.reconstruct(r, i, s, {}, {}))
                self.assertTrue(x["answer"].strip())
                self.assertEqual(bool(x["right"]), r["position"] == "fim")

    def test_overlap(self):
        for splits in (
            {"train": [("a", "1"), ("a", "2")]},
            {"train": [("a", "1")], "final": [("a", "2")]},
        ):
            with self.assertRaisesRegex(ValueError, "overlapping"):
                check_splits(splits)

    def test_model_pins(self):
        large = model_spec("7b")
        self.assertEqual(
            large["files"]["tokenizer.json"],
            model_spec("1.5b")["files"]["tokenizer.json"],
        )
        self.assertEqual(
            len([x for x in large["files"] if x.endswith(".safetensors")]), 4
        )
        self.assertNotEqual(large["revision"], model_spec("1.5b")["revision"])
        with patch.dict(os.environ, {}, clear=True):
            self.assertNotEqual(model_dir("7b"), model_dir("1.5b"))

    def test_source_corruption_and_cache(self):
        with tempfile.TemporaryDirectory() as work:
            file = Path(work) / "doc"
            file.write_bytes(b"old")
            with (
                patch("download.urlopen", return_value=io.BytesIO(b"wrong")),
                self.assertRaisesRegex(ValueError, "SHA-256"),
            ):
                fetch_public("unused", file, sha(b"new"))
            self.assertEqual(file.read_bytes(), b"old")
            with patch("download.urlopen") as network:
                fetch_public("unused", file, sha(b"old"))
                network.assert_not_called()

    def test_large_model_override_is_read_only(self):
        with (
            tempfile.TemporaryDirectory() as work,
            patch.dict(os.environ, OPENINLINE_MODEL=work),
            patch("download.fetch") as fetch,
        ):
            with self.assertRaisesRegex(ValueError, "Missing"):
                download_model("7b")
            fetch.assert_not_called()
            self.assertEqual(list(Path(work).iterdir()), [])

    def test_wrong_adapter(self):
        spec = model_spec("7b")
        recipe = read_config(ROOT / "configs/go-20k.toml")["adapter"]
        cfg = {
            "r": 16,
            "lora_alpha": 32,
            "layers_to_transform": list(range(16, 28)),
            "target_modules": recipe["projections"],
            "base_model_name_or_path": spec["repo_id"],
            "revision": spec["revision"],
            "peft_type": "LORA",
            "task_type": "CAUSAL_LM",
            "bias": "none",
        }
        check_config(cfg, spec, recipe)
        for change in (
            {"revision": "wrong"},
            {"use_rslora": True},
            {"r": 8},
            {"target_modules": ["q_proj"]},
        ):
            with self.assertRaises(ValueError):
                check_config(cfg | change, spec, recipe)


class ReplayTests(unittest.TestCase):
    def test_pairs(self):
        for suite in ["paired", "challenge"]:
            items = inputs(suite, None)
            data = [
                dict(
                    id=x["id"],
                    ph=x["prompt_hash"],
                    text=x["answer"],
                    ms=20,
                    **{"pass": 1},
                )
                for x in items
            ]
            result, _ = score(suite, items, data, {})
            self.assertEqual(result["both_correct"], 72)
            data[0]["text"] = ""
            self.assertEqual(score(suite, items, data, {})[0]["both_correct"], 71)
            with self.assertRaises(ValueError):
                score(suite, items, data[:-1], {})
            data[0]["ph"] = "wrong"
            with self.assertRaises(ValueError):
                score(suite, items, data, {})

    def test_capture_types_and_empty_votes(self):
        item = dict(id=1, source="Ready <gap>", left="Ready ", answer="now", prompt_hash="p")
        rows = [{"id": 1, "pass": n, "ms": 12.5, "ph": "p", "text": "now"} for n in (1, 2, 3, 0)]
        for change in ({"id": True}, {"pass": True}, {"pass": 1.0}, {"ms": False},
                       {"ms": None}, {"ms": float("nan")}, {"ms": float("inf")}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Bad capture"):
                score("markdown", [item], [rows[0] | change, *rows[1:]], {})
        for vote in (None, {}, False, {"grade": "alternate"}):
            with self.subTest(vote=vote), self.assertRaisesRegex(ValueError, "Stale"):
                score("markdown", [item], rows, {1: vote})

    def test_duplicate_json_fields(self):
        for raw in ('{"pass":1,"pass":2}', '{"c":{"grade":"alternate","grade":"reject"}}'):
            with self.assertRaisesRegex(ValueError, "Duplicate JSON keys"):
                read_record(raw)

    def test_review_binding(self):
        item = {
            "id": "c",
            "source": "Old value 20. <gap>",
            "left": "Old value 20. ",
            "answer": "40",
            "prompt_hash": "p",
        }
        data = [
            {"pass": p, "id": "c", "text": "20", "ms": 30, "ph": "p"}
            for p in [1, 2, 3, 0]
        ]
        summary, pending = score("markdown", [item], data, {})
        self.assertEqual(summary["quality"]["pending"], 1)
        vote = {"c": {"sha256": pending[0]["sha256"], "grade": "reject"}}
        summary, _ = score("markdown", [item], data, vote)
        self.assertEqual(summary["quality"]["wrong_earlier"], 1)
        data[0]["text"] = "21"
        with self.assertRaisesRegex(ValueError, "Stale"):
            score("markdown", [item], data, vote)

    def test_copies(self):
        self.assertFalse(copies("12", "312"))
        self.assertTrue(copies("`file.md`.", "see file.md now"))
        self.assertTrue(
            measures("Ready to open the saved file", "", "open the saved file now")[
                "copy"
            ]
        )
        self.assertTrue(measures("Run `build`", "", "build")["last_code"])


@unittest.skipUnless(
    all(importlib.util.find_spec(p) for p in ("torch", "peft", "transformers")),
    "Training dependencies required",
)
class LaunchTests(unittest.TestCase):
    def test_launch_boundaries(self):
        import experiment

        args = ["markdown", "--size", "7b"]
        report = {"device_available": False}
        with (
            patch.object(experiment, "fit") as fit,
            patch.object(
                experiment, "prepare", return_value=({}, [], [], [], report)
            ) as prep,
            contextlib.redirect_stdout(io.StringIO()),
            tempfile.TemporaryDirectory() as work,
        ):
            experiment.main(args)
            self.assertEqual(prep.call_args.args[2], ROOT / "configs/markdown-10k.toml")
            with self.assertRaisesRegex(ValueError, "new --output"):
                experiment.main(args + ["--execute", "--output", work])
            run = args + ["--execute", "--output", work + "/trial"]
            with self.assertRaisesRegex(ValueError, "unavailable"):
                experiment.main(run)
            fit.assert_not_called()
            report["device_available"] = True
            experiment.main(run)
            fit.assert_called_once()
