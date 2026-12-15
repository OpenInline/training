"""Synthetic G07 tests. No downloads, evaluation panels or model weights."""

from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import checked, file_hash, sha
import g07
from g07_scores import EOS, grade, paired_natural
from pilot import Example, read_config
from prepare import as_json


def pair(prompt, text, owner, split="train"):
    row = dict(prompt=prompt, completion=text, kind="answer")
    meta = dict(repository=owner + "/repo", split=split, license="MIT")
    return row, meta


def length(row):
    return len(row["completion"])


class Selection(unittest.TestCase):
    def test_replacement_by_length_and_owner_exclusion(self):
        previous = [pair("one", "aa", "A"), pair("two", "bbb", "B")]
        public = [
            pair(" O N E ", "aa", "C"),
            pair("third", "ccc", "D"),
            pair("fourth", "ddd", "E"),
            pair("fifth", "eeee", "F"),
            pair("sixth", "ff", "b", "validation"),
            pair("seventh", "gg", "G", "validation"),
        ]
        selected = g07.select(previous, public, length, 1)
        self.assertEqual(selected, g07.select(previous[::-1], public[::-1], length, 1))
        train, valid, kept, excluded = selected
        winner = min(public[1:3], key=g07.order)
        self.assertEqual(train, sorted([previous[0], winner], key=g07.order))
        self.assertEqual(kept, {2: 1})
        self.assertEqual(excluded, {"normalized_duplicate": 1})
        self.assertEqual(valid, [public[-1]])
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            g07.select(previous, public, length, 2)
        with self.assertRaisesRegex(ValueError, "Owner overlap"):
            g07.select(previous, [winner, pair("fresh", "zz", g07.owner(winner[1]), "validation")],
                       length, 1)

    def test_interleaved_provenance_and_verified_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pairs = [pair("abc", "αβ", "first", "validation"), pair("def", "bbb", "second")]
            for row, meta in pairs:
                meta["prompt_sha256"] = g07.prompt_hash(row)
                (root / (meta["split"] + ".jsonl")).write_text(as_json(row))
            provenance = root / "provenance.jsonl"
            provenance.write_text("".join(as_json(m) for _, m in pairs))
            self.assertEqual(list(g07.imported(root)), pairs)
            provenance.write_text(as_json(pairs[0][1]))
            with self.assertRaisesRegex(ValueError, "Uncredited"):
                list(g07.imported(root))
            provenance.write_text(as_json(dict(pairs[0][1], prompt_sha256="changed")))
            with self.assertRaisesRegex(ValueError, "attribution"):
                list(g07.imported(root))
            old = root / "old"
            old.mkdir()
            row, meta = pairs[1]
            meta.update(pair_id="p", prompt_hash=g07.prompt_hash(row),
                        completion_hash=sha(row["completion"].encode()))
            g07.write_split(old, "train", [(row, meta)], length)
            index = old / "train-index.jsonl"
            self.assertEqual(json.loads(index.read_bytes()),
                             dict(line=1, metadata=meta, tokens=3, source="G06"))
            index.write_text(as_json(meta))
            self.assertEqual(list(g07.original(old)), [(row, meta)])
            audit = old / "audit.json"
            study = old / "study.json"
            study.write_text("{}")
            files = {study.name: file_hash(study), index.name: file_hash(index)}
            audit.write_text(as_json(dict(files=files)))
            with patch.object(g07, "AUDIT", file_hash(audit)):
                self.assertEqual(g07.verify(old), file_hash(study))
                index.write_text(as_json(dict(meta, completion_hash="changed")))
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    g07.verify(old)
                audit.write_text("{}")
                with self.assertRaisesRegex(ValueError, "SHA-256.*audit"):
                    g07.verify(old)
            with self.assertRaisesRegex(ValueError, "attribution"):
                list(g07.original(old))


class Scoring(unittest.TestCase):
    def test_visible_text_and_immediate_stops(self):
        def score(text, token, supported=True):
            return grade(dict(answerable=supported, answer="item"), dict(left="item", right="copy"),
                         dict(visible=text, first_token_id=token))

        self.assertTrue(score("item", 5)["exact"])
        self.assertFalse(score("item", 5)["wrong_literal_repeat"])
        self.assertTrue(score("copy ", 5)["wrong_literal_repeat"])
        self.assertTrue(score("item ", 5)["wrong"])
        self.assertFalse(score(" ", 5, False)["passed"])
        self.assertTrue(score("", EOS, False)["passed"])
        with self.assertRaisesRegex(ValueError, "Visible"):
            score("copy", EOS)

    def test_resample_paired_owners(self):
        def scores(flags):
            return [dict(id=i, cluster=i // 2, suite="natural", exact=v, visible=True, wrong=not v)
                    for i, v in enumerate(flags)]

        before, after = scores([False, False, True]), scores([True, True, False])
        delta = paired_natural(before, after)
        self.assertEqual((delta["wins"], delta["losses"], delta["owners"]), (2, 1, 2))
        self.assertEqual(delta["exact"], dict(pp=100 / 3, lo95=-100, hi95=100))
        self.assertEqual(delta["wrong"]["pp"], -100 / 3)
        self.assertEqual(delta["visible"]["hi95"], 0)
        # Wins and losses within one owner always travel together in each draw.
        tied = paired_natural(scores([False, True, True]), scores([True, False, True]))
        self.assertEqual(tied["exact"], dict(pp=0, lo95=0, hi95=0))
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            paired_natural(before, after[::-1])
        after[0]["cluster"] = 4
        with self.assertRaisesRegex(ValueError, "owner"):
            paired_natural(before, after)


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires trainer")
class Preflight(unittest.TestCase):
    def test_release_plan_guards(self):
        import experiment

        checked(g07.CONFIG, g07.CONFIG_SHA)
        cfg = read_config(g07.CONFIG)
        self.assertEqual(cfg["run"]["validate_every"], 80)
        train = [Example([1], [2] * 15)] * 20000
        valid = [Example([1], [2] * 14)] * 512
        groups = [[[0]]] * 320
        with (
            patch.object(experiment, "verify_model"),
            patch.object(experiment, "Tokenizer"),
            patch.object(g07, "verify"),
            patch.object(experiment, "load_study", return_value=(train, valid, {})),
            patch.object(experiment, "model_plan", return_value={}),
            patch.object(experiment, "plan", return_value=groups),
            patch.object(experiment, "groups_hash", return_value="drift") as digest,
        ):
            def report(size="7b"):
                return experiment.prepare("go", size, g07.CONFIG, go_release=True)[-1]

            with self.assertRaisesRegex(ValueError, "optimizer groups"):
                report()
            digest.return_value = g07.GROUPS
            with self.assertRaisesRegex(ValueError, "budget"):
                report()
            # Synthetic groups with the same prefix and full-run token budgets.
            train[:4218] = [Example([1], [2] * 16)] * 4218
            train[15016:16682] = [Example([1], [2] * 16)] * 1666
            valid[:306] = [Example([1], [2] * 15)] * 306
            groups.clear()
            for start, end, n in ((0, 15016, 240), (15016, 20000, 80)):
                batches = [[i, i + 1] for i in range(start, end, 2)]
                groups.extend(batches[i::n] for i in range(n))
            for size, step, rows, targets in (("7b", 240, 15016, 229458),
                                              ("1.5b", 320, 20000, 305884)):
                result = report(size)
                self.assertTrue(result["stage_batches"])
                self.assertEqual(result["release_step"], step)
                self.assertEqual(result["release_rows"], rows)
                self.assertEqual(result["release_targets"], targets)

    def test_execute_and_resume_are_explicit(self):
        import experiment

        args = ["go", "--size", "7b", "--g07"]
        report = dict(device_available=True)
        with (
            tempfile.TemporaryDirectory() as tmp,
            redirect_stdout(io.StringIO()),
            patch.object(experiment, "prepare", return_value=({}, [], [], [], report)),
            patch.object(experiment, "fit") as fit,
            patch("pause.validate") as validate,
        ):
            experiment.main(args)
            fit.assert_not_called()
            for extra in (["--config", "x"], ["--fim", "x"], ["--resume", "x"]):
                with self.assertRaises(ValueError):
                    experiment.main(args + extra)
            out = Path(tmp) / "run"
            args += ["--output", str(out)]
            experiment.main(args + ["--execute"])
            self.assertEqual(fit.call_args.kwargs, dict(until=160, resume=None))
            fit.reset_mock()
            args += ["--resume", "f" * 64]
            experiment.main(args)
            validate.assert_called_once_with(out, report, 160, "f" * 64)
            fit.assert_not_called()
            experiment.main(args + ["--execute"])
            self.assertEqual(fit.call_args.kwargs, dict(until=320, resume=(160, "f" * 64)))
            validate.side_effect = ValueError("changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                experiment.main(args + ["--execute"])
            self.assertEqual(fit.call_count, 1)
