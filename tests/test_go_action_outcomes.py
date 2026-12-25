"""Offline checks for paired edit and intact-control transitions."""

import json
import sys
import unittest
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from go_scratch.action_outcomes import compare_outcomes


def row(site, action="exact", stops=(True, True), owner="private-owner", role="operator"):
    return dict(site=site, owner=owner, role=role, offered=action != "silent",
                exact=action == "exact", before_stop=stops[0], after_stop=stops[1])


class OutcomeTests(unittest.TestCase):
    def test_reordered_input_and_net_zero_can_hide_losses(self):
        old = [
            row(0, stops=(False, False)), row(1), row(2, "wrong"), row(3, "silent"),
            row(4, "wrong", (False, True), role="header"),
            row(5, owner="second-owner", role="header"),
        ]
        new = [
            row(0, "silent"), row(1, "wrong"), row(2), row(3),
            row(4, "silent", (True, True), role="header"),
            row(5, owner="second-owner", role="header"),
        ]
        result = compare_outcomes(iter(old), reversed(new))
        self.assertEqual(result, compare_outcomes(reversed(old), new))
        total = result["overall"]
        self.assertEqual((total["examples"], total["owners"]), (6, 2))
        self.assertEqual(total["exact"], dict(reference=3, candidate=3, delta=0,
                                              gained=2, lost=2, both=1, neither=1))
        self.assertEqual(total["new_silences"], 2)
        self.assertEqual(total["exact_to_silence"], 1)
        self.assertEqual(total["exact_to_wrong_offer"], 1)
        self.assertEqual(total["silence_to_exact"], 1)
        self.assertEqual(total["wrong_offer_to_exact"], 1)
        self.assertEqual(total["new_silences_with_stop_gain"], 2)
        self.assertEqual(total["exact_to_silence_with_stop_gain"], 1)
        self.assertEqual(total["joint"]["delta"], 1)
        self.assertEqual(result["by_role"]["header"]["owners"], 2)
        self.assertEqual(result["by_role"]["operator"]["owners"], 1)
        self.assertEqual(result["by_role"]["header"]["exact_to_silence"], 0)

    def test_all_single_site_transitions(self):
        states = list(product(("silent", "wrong", "exact"), product((False, True), repeat=2)))
        for (a, x), (b, y) in product(states, repeat=2):
            r = compare_outcomes([row(1, a, x)], [row(1, b, y)])["overall"]
            for name, old, new in (
                ("offered", a != "silent", b != "silent"),
                ("exact", a == "exact", b == "exact"),
                ("before_stop", x[0], y[0]), ("after_stop", x[1], y[1]),
                ("both_stops", all(x), all(y)),
                ("joint", a == "exact" and all(x), b == "exact" and all(y)),
            ):
                self.assertEqual(r[name], dict(
                    reference=int(old), candidate=int(new), delta=int(new) - int(old),
                    gained=int(new and not old), lost=int(old and not new),
                    both=int(old and new), neither=int(not old and not new)))
            silent = a != "silent" and b == "silent"
            self.assertEqual(r["new_silences"], int(silent))
            self.assertEqual(r["new_silences_with_stop_gain"], int(silent and sum(y) > sum(x)))
            self.assertEqual(r["exact_to_silence_with_stop_gain"],
                             int(a == "exact" and b == "silent" and sum(y) > sum(x)))

    def test_mismatches_and_invalid_grades(self):
        valid = row("private-site")
        others = [
            [], [valid, valid], [row(2)], [row("private-site", owner="different")],
            [row("private-site", role="header")], [None], [{}],
            [dict(valid, offered=False)], [dict(valid, owner="")],
            [dict(valid, site=False)], [dict(valid, role=None)],
        ]
        for k in ("offered", "exact", "before_stop", "after_stop"):
            others.append([{f: v for f, v in valid.items() if f != k}])
            others.extend([dict(valid, **{k: v})] for v in (1, None, "false"))
        for bad in others:
            for inputs in ((bad, [valid]), ([valid], bad)):
                with self.assertRaises(ValueError) as ex:
                    compare_outcomes(*inputs)
                self.assertNotIn("private", str(ex.exception))

    def test_empty_and_no_identifier_output(self):
        empty = compare_outcomes([], [])
        self.assertEqual(empty["by_role"], {})
        self.assertEqual(empty["overall"]["examples"], 0)
        self.assertEqual(empty["overall"]["joint"]["delta"], 0)
        valid = dict(row("private-site"), text="private-source")
        self.assertNotIn("private", json.dumps(compare_outcomes([valid], [valid])))


if __name__ == "__main__":
    unittest.main()
