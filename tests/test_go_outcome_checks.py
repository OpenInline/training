"""Synthetic captures only. No model calls or development material."""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from go_scratch.outcome_checks import compare, main


def row(kind="supported", site="private-id", *, panel="natural", role="statement"):
    target = {"gap": " expected", "a": "one", "b": "two", "supported": "edit"}.get(kind, "")
    key = json.dumps((panel, role, site, kind))
    return dict(site=site, owner="private-owner", panel=panel, role=role, kind=kind,
                target=target, text=target, prompt=hashlib.sha256(key.encode()).hexdigest(),
                eos=True, cap=False, malformed=False, stale=False, invalid=False, elapsed_ns=10)


def natural(site=0, **labels):
    return [row(kind, site, **labels) for kind in ("gap", "before", "after")]


def reversal(site=1):
    return [row(k, site, panel="switch", role="name")
            for k in ("a", "b", "ambiguous", "intact_a", "intact_b")]


class OutcomeChecks(unittest.TestCase):
    def test_net_zero_exposes_paired_regressions_in_first_lines(self):
        old = natural(role="firstline") + natural(1, role="block") + natural(panel="held")
        new = [dict(r) for r in old]
        old[3]["text"] = "wrong"
        new[0]["text"] = "expected"  # indentation is part of the answer
        new[-1]["text"] = "unwanted"
        report = compare(iter(old), reversed(new))
        self.assertEqual(report, compare(reversed(old), new))
        panel = report["by_panel"]["natural"]
        self.assertEqual(panel["metrics"]["joint"], dict(
            reference=1, candidate=1, n=2, gained=1, lost=1, delta_pp=0))
        lines = panel["by_role"]["firstline"]
        self.assertIn("joint", lines["review"])
        self.assertIn("exact", lines["review"])
        self.assertEqual(panel["by_role"]["block"]["metrics"]["joint"]["gained"], 1)
        other = report["by_panel"]["held"]
        self.assertEqual(other["metrics"]["unwanted_intact"]["delta_pp"], 50)
        self.assertEqual(other["metrics"]["both_intact"]["candidate"], 0)
        self.assertEqual(other["metrics"]["exact"]["candidate"], 1)

    def test_blanket_silence_does_not_count_as_learning_ambiguity(self):
        ref = reversal()
        ref[2]["text"] = "one"
        candidate = [dict(r, text="") for r in ref]
        report = compare(ref, candidate)["overall"]
        self.assertEqual(report["stop_contrast_pp"], dict(reference=0, candidate=0, delta=0))
        self.assertIn("nonspecific_stop_gain", report["review"])
        metrics = report["metrics"]
        self.assertEqual(metrics["ambiguous_stop"]["gained"], 1)
        self.assertEqual(metrics["reversal_clean_stops"]["gained"], 2)
        self.assertEqual(metrics["false_silence"]["candidate"], 2)
        self.assertEqual(metrics["same_action"]["candidate"], 1)
        self.assertEqual(metrics["right_actions"]["candidate"], 0)
        self.assertEqual(metrics["both_exact"]["lost"], 1)
        self.assertEqual(metrics["all_five"]["candidate"], 0)

    def test_matched_triplet_only_and_both_orientations(self):
        ref = reversal() + natural()
        ref[1]["text"] = "one"
        ref[2]["text"] = "one"
        ref[5]["text"] = ""
        new = reversal() + natural()
        report = compare(ref, new)["overall"]
        self.assertEqual(report["stop_contrast_pp"]["delta"], 100)
        m = report["metrics"]
        self.assertEqual(m["a_exact"]["lost"], 0)
        self.assertEqual(m["b_exact"]["gained"], 1)
        self.assertEqual(m["both_exact"]["gained"], 1)
        self.assertEqual(m["all_five"]["gained"], 1)
        self.assertEqual(m["same_text"]["lost"], 1)
        self.assertEqual(m["right_actions"]["gained"], 1)
        self.assertEqual(m["joint"]["candidate"], 2)
        new[3]["text"] = "stray"
        m = compare(ref, new)["overall"]["metrics"]
        self.assertEqual(m["both_exact"]["candidate"], 1)
        self.assertEqual(m["all_five"]["candidate"], 0)

    def test_bad_termination_on_edits_and_stops(self):
        for change in (dict(cap=True), dict(malformed=True), dict(eos=False),
                       dict(stale=True), dict(elapsed_ns=250000001)):
            with self.subTest(change=change):
                new = [dict(r, **change) for r in reversal()]
                m = compare(reversal(), new)["overall"]["metrics"]
                self.assertEqual(m["success"]["candidate"], 0)
                self.assertEqual(m["invalid_render"]["candidate"], 2)
                self.assertEqual(m["failed"]["candidate"], 5)
                self.assertEqual(m["right_actions"]["candidate"], 0)
                self.assertEqual(m["ambiguous_stop"]["candidate"], 0)
                self.assertEqual(m["reversal_clean_stops"]["candidate"], 0)
                self.assertEqual(m["intact_stop"]["candidate"], 0)
                self.assertEqual(m["invalid_triplet"]["candidate"], 1)

    def test_deadline_distinguishes_unserved_and_clean_stop(self):
        old = [row(site=i) for i in range(3)]
        new = [dict(old[0], elapsed_ns=250000000), dict(old[1], elapsed_ns=250000001),
               dict(old[2], text="")]
        m = compare(old, new)["overall"]["metrics"]
        self.assertEqual(m["exact"]["candidate"], 1)
        self.assertEqual(m["false_silence"]["candidate"], 2)
        self.assertEqual(m["definite_stop"]["candidate"], 1)
        self.assertEqual(m["late"]["candidate"], 1)
        self.assertNotIn("joint", m)

    def test_invalid_display_and_margin_boundary(self):
        ref = [row(site=i) for i in range(50)]
        new = [dict(r) for r in ref]
        new[0].update(text="bad", invalid=True)
        report = compare(ref, new)["overall"]
        self.assertIn("invalid_edit", report["review"])
        self.assertEqual(report["metrics"]["invalid_edit"]["delta_pp"], 2)
        self.assertEqual(report["metrics"]["false_silence"]["candidate"], 0)
        self.assertNotIn("invalid_edit", compare(ref, new, margin_pp=2.01)["overall"]["review"])

    def test_window_collisions_include_stop_conflicts_and_exclude_same_gold(self):
        old = reversal() + [row("intact", 2), row("intact", 3)]
        new = [dict(r) for r in old]
        new[1]["prompt"] = new[0]["prompt"]
        new[2]["prompt"] = new[0]["prompt"]
        new[5]["prompt"] = new[6]["prompt"]
        result = compare(old, new)
        self.assertEqual(result["changed_prompts"], 3)
        self.assertEqual(result["collisions"]["reference"]["affected_requests"], 0)
        self.assertEqual(result["collisions"]["candidate"], dict(
            distinct_prompts=4, conflicting_prompts=1, insert_stop_conflicts=1, affected_requests=3))
        self.assertEqual(result["by_panel"]["switch"]["metrics"]["conflicting_prompt"]["gained"], 3)
        self.assertNotIn("conflicting_prompt", result["by_panel"]["natural"]["review"])
        new[2]["prompt"] = old[2]["prompt"]
        report = compare(old, new)["collisions"]["candidate"]
        self.assertEqual(report["insert_stop_conflicts"], 0)
        self.assertEqual(report["affected_requests"], 2)

    def test_reject_incomplete_or_unpaired_inputs(self):
        for bad in ([], natural()[:-1], reversal()[1:], reversal() + reversal(),
                    [row("unexpected")], [dict(row(), target="")],
                    [dict(row(), prompt="digest")], [dict(row(), eos=1)],
                    [dict(row(), elapsed_ns=True)], [dict(row(), elapsed_ns=-1)],
                    [dict(row(), owner=None)], [dict(row(), text=None)], [{}]):
            with self.assertRaises(ValueError):
                compare(bad, bad)
        for change in (dict(site=2), dict(panel="other"), dict(role="other"),
                       dict(owner="other"), dict(target="changed")):
            with self.assertRaises(ValueError):
                compare([row()], [dict(row(), **change)])
        for change in (dict(target="one"), dict(owner="other"), dict(role="other")):
            bad = reversal()
            bad[1].update(change)
            with self.assertRaises(ValueError):
                compare(bad, bad)
        for params in (dict(deadline_ms=0), dict(margin_pp=float("nan")), dict(margin_pp=True)):
            with self.assertRaises(ValueError):
                compare([row()], [row()], **params)

    def test_cli_prints_aggregates_only(self):
        rows = reversal() + [row()]
        content = "\n".join(map(json.dumps, rows))
        out = StringIO()
        with patch.object(Path, "open", side_effect=[StringIO(content), StringIO(content)]), redirect_stdout(out):
            main(["ref", "new", "--deadline-ms", "120", "--margin-pp", "4"])
        self.assertEqual(json.loads(out.getvalue()), compare(rows, rows, deadline_ms=120, margin_pp=4))
        self.assertNotIn("private-", out.getvalue())
        self.assertNotIn(rows[0]["prompt"], out.getvalue())

    def test_invalid_cli_input_fails_closed(self):
        err = StringIO()
        with patch.object(Path, "open", return_value=StringIO("private-bad-data")), redirect_stderr(err):
            with self.assertRaises(SystemExit) as exc:
                main(["ref", "new"])
        self.assertEqual(exc.exception.code, 2)
        self.assertNotIn("private-", err.getvalue())


if __name__ == "__main__":
    unittest.main()
