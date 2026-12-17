"""Cross-check the public aggregates without importing training dependencies."""

import csv
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / "docs" / "research" / "markdown" / "r4"


def rows(name):
    with (ROOT / f"{name}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


class ResearchTables(unittest.TestCase):
    def test_step_counts_and_objectives(self):
        fits = {r["run"]: r for r in rows("optimizer")}
        self.assertEqual(len(fits), 10)
        updates = rows("updates")
        runs = {r["run"] for r in updates}
        self.assertEqual(
            runs - fits.keys(), {f"ten-{m}-702" for m in ("weight5", "binary", "rank")}
        )
        for name in runs:
            events = [r for r in updates if r["run"] == name]
            n = 104 if name in fits else 52
            self.assertEqual([int(r["step"]) for r in events], list(range(1, n + 1)))
            if n == 104:
                self.assertEqual(sum(int(r["labels"]) for r in events), 58081)
                self.assertEqual(sum(int(r["rows"]) for r in events), 8232)
                self.assertEqual(
                    sum(float(r["grad_norm"]) > 1 for r in events),
                    int(fits[name]["clipped"]),
                )
            for r in events:
                extras = sum(
                    float(r[k] or 0)
                    for k in ("extra_unresolved", "extra_continue", "extra_rank")
                )
                self.assertAlmostEqual(
                    float(r["train_loss"]) + extras,
                    float(r["objective_loss"] or r["train_loss"]),
                    places=6,
                )

    def test_panels_and_contrasts(self):
        scores = {(r["run"], r["panel"], r["step"]): r for r in rows("behavior")}
        self.assertEqual(len(scores), 40)
        for r in scores.values():
            self.assertEqual(
                sum(
                    int(r[k])
                    for k in ["open_exact", "open_false_silence", "open_wrong_visible"]
                ),
                480,
            )
            for state in ["missing", "conflict"]:
                self.assertLessEqual(
                    int(r[state + "_triple"]), int(r[state + "_selective"])
                )
                self.assertLessEqual(
                    int(r[state + "_selective"]), int(r[state + "_eos"])
                )
        effects = rows("effects")
        self.assertEqual(len(effects), 360)
        for r in effects:
            self.assertAlmostEqual(
                float(r["mean_candidate"]) - float(r["mean_base"]),
                float(r["mean_delta"]),
            )
            self.assertAlmostEqual(
                (float(r["delta702"]) + float(r["delta1702"])) / 2,
                float(r["mean_delta"]),
            )
            if r["metric"] == "matched_auc":
                for seed in ("702", "1702"):

                    def value(key):
                        return float(
                            scores[r[key] + "-" + seed, r["panel"], r["step"]][
                                "unresolved_matched_ab"
                            ]
                        )

                    self.assertAlmostEqual(
                        value("candidate") - value("baseline"), float(r["delta" + seed])
                    )
        for svg in ["loss.svg", "decisions.svg"]:
            self.assertTrue(ET.parse(ROOT / svg).getroot().tag.endswith("svg"))
