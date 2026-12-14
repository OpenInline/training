"""Fabricated captures exercise the CLI and both frozen checkpoint protocols."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import ROOT, file_hash, sha
from decisions import (
    EOS,
    EXTRA,
    SIDES,
    STOPS,
    placements,
    report,
    score,
    select,
    validate_reply,
)


def response(text):
    return {
        "raw": text,
        "visible": text,
        "first_token_id": 42 if text else EOS,
        "eos_margin": -2.0 if text else 1.0,
    }


def fixture(protocol="r3", briefs=1):
    cases, replies = {}, {}
    for i in range(briefs):
        for side in SIDES:
            states = ("a", "b", *STOPS) + (EXTRA if protocol == "r4" else ())
            for state in states:
                key = sha(f"demo {i} {side} {state}".encode())
                answer = (
                    ""
                    if state in STOPS
                    else ("red" if state in ("b", "retarget") else "sky")
                )
                cases[key] = {
                    "brief": str(i),
                    "side": side,
                    "state": state,
                    "answer": answer,
                }
                replies[key] = response(answer)
    return (
        {"partition": "selection", "protocol": protocol, "cases": cases},
        {"panel_sha256": "pin", "run": "demo", "step": 0, "responses": replies},
    )


class ScoreTests(unittest.TestCase):
    def test_suppression_and_wrong_answers(self):
        p, c = fixture()
        groups = placements(p)
        ids = groups["0", "before"]
        r = c["responses"]
        r[ids["missing"]] = response("guess") | {"visible": ""}
        r[ids["intact-b"]] = response("red")
        r[ids["a"]]["visible"] = ""
        r[ids["b"]] = response("other")
        result = score(p, groups, "pin", c)
        before = result["before"]["counts"]
        self.assertEqual(before["missing_eos"], 0)
        self.assertEqual(before["missing_hidden"], 1)
        self.assertEqual(before["intact_visible"], 1)
        self.assertEqual(before["open_wrong_visible"], 1)
        self.assertEqual(before["open_raw_exact"], 1)
        self.assertEqual(before["open_false_silence"], 1)
        self.assertEqual(before["open_eos"], 0)
        self.assertEqual(before["conflict_triple"], 0)
        self.assertEqual(result["before"]["auc"]["missing"]["matched"], 0.5)
        self.assertEqual(result["all"]["auc"]["missing"]["pooled"], 0.75)
        self.assertEqual(result["after"]["counts"]["all_six"], 1)

    def test_no_credit_for_always_stopping(self):
        p, c = fixture("r4")
        c["responses"] = {key: response("") for key in p["cases"]}
        result = score(p, placements(p), "pin", c)["all"]
        counts = result["counts"]
        self.assertEqual(counts["open_n"], 8)
        self.assertEqual(counts["open_false_silence"], 8)
        self.assertEqual(counts["simple_n"], 2)
        self.assertEqual(counts["intact_eos"], 4)
        for key in ("four_open", "missing_triple", "conflict_triple", "intact_pairs"):
            self.assertEqual(counts[key], 0)
        self.assertEqual(result["auc"]["intact"]["pooled"], 0.5)

    def test_refuse_incomplete_or_inconsistent(self):
        p, c = fixture("r4")
        groups = placements(p)
        key = groups["0", "before"]["b"]
        for change in [
            {"first_token_id": None},
            {"first_token_id": True},
            {"first_token_id": EOS},
            {"eos_margin": float("nan")},
            {"eos_margin": 1.0},
            {"raw": ""},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_reply(response("red") | change)
        with self.assertRaises(ValueError):
            score(p, groups, "wrong", c)
        del c["responses"][key]
        with self.assertRaises(ValueError):
            score(p, groups, "pin", c)
        p["cases"][key]["answer"] = "sky"
        with self.assertRaises(ValueError):
            placements(p)
        del p["cases"][key]
        with self.assertRaises(ValueError):
            placements(p)

    def test_selector_boundary_and_fallback(self):
        for protocol, n, stride, floor, fallback in (
            ("r3", 36, 23, 123, 0),
            ("r4", 60, 26, 408, None),
        ):
            p, c = fixture(protocol, n)
            groups = placements(p)
            offered = [
                key
                for key, v in p["cases"].items()
                if v["state"] in ("a", "b", "irrelevant", "retarget")
            ]
            for key in offered[floor - 1 :]:
                c["responses"][key] = response("")
            quiet = score(p, groups, "pin", c)
            scores = {i * stride: quiet for i in range(5)}
            decision = select(protocol, scores)
            self.assertTrue(decision["coverage_failed"])
            self.assertEqual(decision["choice"], fallback)
            key = offered[floor - 1]
            c["responses"][key] = response(p["cases"][key]["answer"])
            scores[stride] = scores[2 * stride] = score(p, groups, "pin", c)
            result = select(protocol, scores)
            self.assertEqual(result["eligible"], [stride, 2 * stride])
            self.assertEqual(result["choice"], stride)
            del scores[0]
            with self.assertRaises(ValueError):
                select(protocol, scores)

    def test_full_cli_and_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p, c = fixture("r4", 60)
            panel = root / "panel.json"
            panel.write_text(json.dumps(p))
            c["panel_sha256"] = pin = file_hash(panel)
            paths = []
            for step in [0, 26, 52, 78, 104]:
                path = root / f"{step}.json"
                path.write_text(json.dumps(c | {"step": step}))
                paths.append(path)
            command = [
                sys.executable,
                ROOT / "scripts/decisions.py",
                "select",
                panel,
                "--sha256",
                pin,
                *paths,
            ]
            result = json.loads(subprocess.check_output(command))
            self.assertEqual(result["selection"]["choice"], 0)
            self.assertEqual(
                result["selection"]["ranks"]["0"], [720, 120, 240, 240, 0, 0]
            )
            self.assertEqual(
                result["scores"]["0"]["all"]["counts"]["simple_exact"], 120
            )
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                report(panel, pin, paths[:1] * 2)
            paths[1].write_text(json.dumps(c | {"step": 26, "run": "other"}))
            with self.assertRaisesRegex(ValueError, "mixed runs"):
                report(panel, pin, paths[:2])
            panel.write_text(json.dumps(p | {"partition": "confirmation"}))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                report(panel, pin, paths)
            with self.assertRaisesRegex(ValueError, "confirmation"):
                report(panel, file_hash(panel), paths, True)
