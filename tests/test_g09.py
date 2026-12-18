"""Offline checks of G09-C selection with synthetic rows."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import g09
from common import checked


def example(key, text, split="train"):
    return (
        {"prompt": text, "completion": " x", "kind": "answer"},
        {"id": key, "language": "go", "split": split},
    )


class WarmupTests(unittest.TestCase):
    def test_order_and_pin(self):
        checked(g09.ORDER, g09.ORDER_SHA)
        order = g09.read_order(g09.ORDER)
        self.assertEqual(len(order), 2500)
        self.assertEqual([s for s, _ in order].count(4), 64)
        self.assertEqual([s for s, _ in order].count(5), 62)
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "order.tsv"
            for first in [(2, order[0][1]), order[1]]:
                changed = [first, *order[1:]]
                path.write_text("step\tid\n" + "".join(f"{i}\t{k}\n" for i, k in changed))
                with self.assertRaises(ValueError):
                    g09.read_order(path)

    def test_reconstruct_in_manifest_order(self):
        public = [example("a", "alpha"), example("b", "beta"), example("c", "gamma")]
        result = list(g09.reconstruct([(1, "c"), (2, "a")], public, set()))
        self.assertEqual([(x["step"], x["prompt"]) for x in result], [(1, "gamma"), (2, "alpha")])
        self.assertNotIn("step", public[0][0])

    def test_reject_wrong_split_missing_duplicate_and_overlap(self):
        a = example("a", "alpha")
        b = example("b", "beta")
        blocked = {g09.g07.normalized({"prompt": " A L P H A "})}
        for public, excluded in [
            ([a], set()),
            ([a, b, a], set()),
            ([a, example("b", "beta", "validation")], set()),
            ([a, b], blocked),
            ([a, example("b", "ALPHA ")], set()),
        ]:
            with self.assertRaises(ValueError):
                list(g09.reconstruct([(1, "a"), (1, "b")], public, excluded))
