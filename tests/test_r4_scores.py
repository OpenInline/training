"""Grouped selection and coverage checks using only fictional prompts."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import file_hash
from test_decisions import fixture, response


@unittest.skipUnless(
    importlib.util.find_spec("numpy"), "Research statistics require NumPy"
)
class DecisionTests(unittest.TestCase):
    def test_compare_differences_within_each_brief_before_resampling(self):
        from r4 import bootstrap

        a = {str(i): {"silent": 0} for i in range(60)}
        b = {str(i): {"silent": i % 2} for i in range(60)}
        result = bootstrap([(a, b), (b, a)], 100)
        self.assertEqual(result["silent"], dict(change=0, lower=0, upper=0))

    def test_review_boundary_and_rescue(self):
        from r4 import advise

        a = dict(
            open_visible=480,
            open_exact=320,
            matched_auc=0.6,
            briefs=3,
            missing_selective=2,
            conflict_selective=2,
            missing_triple=2,
            conflict_triple=0,
        )
        b = a | dict(open_visible=360, open_exact=250)
        self.assertEqual(advise(a, b), "review-stop")
        self.assertEqual(advise(a, b | dict(briefs=4)), "review-continue")
        self.assertEqual(advise(a, b | dict(briefs=4, open_visible=359)), "review-stop")
        self.assertEqual(advise(a, a), "continue")

    def test_secondary_requires_every_floor(self):
        from r4 import STEPS, secondary

        c = dict(
            open_exact=317,
            open_visible=456,
            intact_eos=230,
            briefs=1,
            missing_triple=2,
            conflict_triple=1,
            missing_selective=2,
            conflict_selective=1,
            four_open=10,
        )
        scores = {step: c for step in STEPS}
        losses = dict.fromkeys(STEPS, 1.95)
        self.assertEqual(secondary(scores, losses)["choice"], 0)
        for key in ("open_exact", "open_visible", "intact_eos"):
            invalid = {s: c | {key: c[key] - 1} for s in STEPS}
            self.assertIsNone(secondary(invalid, losses)["choice"])
        self.assertIsNone(secondary(scores, dict.fromkeys(STEPS, 1.951))["choice"])
        scores[78] = c | dict(conflict_triple=2, conflict_selective=2)
        self.assertEqual(secondary(scores, losses)["choice"], 78)
        with self.assertRaises(ValueError):
            secondary(scores, losses | {78: float("nan")})

    def test_cli_selection_and_screen(self):
        from r4 import main, STEPS

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p, c = fixture("r4", 60)
            path = root / "panel.json"
            path.write_text(json.dumps(p))
            pin = c["panel_sha256"] = file_hash(path)
            args = [str(path), "--sha256", pin]
            captures = []
            for step in STEPS:
                dest = root / f"{step}.json"
                dest.write_text(json.dumps(c | dict(step=step)))
                captures.append(str(dest))
            metrics = root / "metrics.jsonl"
            metrics.write_text(
                "".join(
                    json.dumps(dict(step=s, validation_loss=1.9 if s == 78 else 2.1))
                    + "\n"
                    for s in STEPS
                )
            )
            command = [
                "select",
                *args,
                "--metrics",
                str(metrics),
                "--metrics-sha256",
                file_hash(metrics),
                *captures,
            ]
            with contextlib.redirect_stdout(io.StringIO()) as stream:
                main(command)
            result = json.loads(stream.getvalue())
            self.assertEqual(result["original"]["choice"], 0)
            self.assertEqual(result["secondary"]["choice"], 78)
            metrics.write_text("")
            with self.assertRaisesRegex(ValueError, "Changed metrics"):
                main(command)
            other = root / "other.json"
            for key, r in p["cases"].items():
                if r["state"] == "a":
                    c["responses"][key] = response("")
            other.write_text(json.dumps(c | dict(run="other", step=52)))
            with contextlib.redirect_stdout(io.StringIO()) as stream:
                main(["screen", *args, "--pair", captures[2], str(other)])
            result = json.loads(stream.getvalue())
            self.assertEqual(
                result["candidate_minus_control"]["open_exact"]["change"], -0.25
            )
            self.assertEqual(result["comparisons"][0]["advice"], "review-stop")
            delta = result["candidate_minus_control"]
            self.assertEqual(delta["open_margin"]["change"], 1.5)
            self.assertEqual(delta["gap"]["change"], -1.5)
            self.assertEqual(delta["unresolved_stops"]["change"], 0)
            with self.assertRaisesRegex(ValueError, "same step"):
                main(["compare", *args, "--pair", captures[1], str(other)])
            p["partition"] = "confirmation"
            path.write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError, "Selection panel"):
                main(
                    [
                        "screen",
                        str(path),
                        "--sha256",
                        file_hash(path),
                        "--pair",
                        captures[2],
                        str(other),
                    ]
                )
