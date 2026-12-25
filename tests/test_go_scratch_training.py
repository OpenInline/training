"""CPU fixtures for packing, accumulation, replay and visible decisions."""
from dataclasses import replace
from hashlib import sha256
import importlib.util
from io import BytesIO
import math
import unittest

HAS_TORCH = importlib.util.find_spec("torch") is not None
if HAS_TORCH:
    import torch
    from torch.nn import functional as F

    from scripts.go_scratch import demo
    from scripts.go_scratch.model import EOS, PAD, Shape, initialize
    from scripts.go_scratch.training import Infill, Ordinary, Trainer, Update, loss_sum, pack

    SMALL = Shape(1, 16, 2, 24, vocab=32, context=16)
    ROWS = (Ordinary((5, 6)), Infill((7, 8), (9,), (10, 11)), Infill((12,), (13, 14), ()))
    WEIGHTED = Update(ROWS, 0.0006, answer_weight=8)


@unittest.skipUnless(HAS_TORCH, "install requirements-train.txt for training tests")
class TrainingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)

    def test_marker_inputs_and_ignored_targets(self):
        [(x, y, w)], denominator = pack(WEIGHTED, SMALL, 3)
        self.assertEqual(x.tolist(), [
            [5, 6, PAD, PAD, PAD, PAD, PAD, PAD],
            [2, 9, 1, 7, 8, 3, 10, 11],
            [2, 13, 14, 1, 12, 3, PAD, PAD],
        ])
        self.assertEqual(y.tolist(), [
            [6, EOS, PAD, PAD, PAD, PAD, PAD, PAD],
            [9, PAD, 7, 8, PAD, 10, 11, EOS],
            [13, 14, PAD, 12, PAD, EOS, PAD, PAD],
        ])
        self.assertEqual(w.tolist(), [
            [1, 1, 0, 0, 0, 0, 0, 0],
            [1, 0, 1, 1, 0, 8, 8, 8],
            [1, 1, 0, 1, 0, 8, 0, 0],
        ])
        self.assertEqual(denominator, 40)
        self.assertEqual(pack(replace(WEIGHTED, answer_weight=1), SMALL, 1)[1], 12)

    def test_gradient_matches_individual_predictions(self):
        # Independent manual positions in the three rows. Include each EOS.
        expected = initialize(SMALL)
        terms = []
        for tokens, positions in [
            ([5, 6, 0], {1: 1, 2: 1}),
            ([2, 9, 1, 7, 8, 3, 10, 11, 0], {1: 1, 3: 1, 4: 1, 6: 8, 7: 8, 8: 8}),
            ([2, 13, 14, 1, 12, 3, 0], {1: 1, 2: 1, 4: 1, 6: 8}),
        ]:
            for i, weight in positions.items():
                logits = expected(torch.tensor([tokens[:i]]))[0, -1]
                terms.append(-weight * F.log_softmax(logits, dim=-1)[tokens[i]])
        reference = torch.stack(terms).sum() / 40
        reference.backward()
        for width in (1, 2, 3):
            with self.subTest(microbatch=width):
                model = initialize(SMALL)
                batches, denominator = pack(WEIGHTED, SMALL, width)
                total = 0
                for x, y, w in batches:
                    loss = loss_sum(model(x), y, w) / denominator
                    loss.backward()
                    total += loss.item()
                self.assertAlmostEqual(total, reference.item(), places=5)
                for p, q in zip(model.parameters(), expected.parameters(), strict=True):
                    torch.testing.assert_close(p.grad, q.grad, rtol=1e-5, atol=1e-6)

    def test_invalid_data_before_training(self):
        for row in (Ordinary(()), Ordinary((1,)), Ordinary((5, EOS)), Ordinary((5, PAD)),
                    Ordinary((32,)), Ordinary((True,)), Ordinary((6,) * 16),
                    Infill((), (7,), ()), Infill((7,), (), ()), Infill((6,), (7,), (3,))):
            with self.subTest(row=row), self.assertRaises(ValueError):
                Trainer(SMALL, [WEIGHTED, Update((row,), 0.001)])
        for update in (replace(WEIGHTED, rows=()), replace(WEIGHTED, learning_rate=math.nan),
                       replace(WEIGHTED, learning_rate=math.inf), replace(WEIGHTED, answer_weight=0),
                       replace(WEIGHTED, answer_weight=True), replace(WEIGHTED, answer_weight=1.5)):
            with self.assertRaises(ValueError):
                pack(update, SMALL, 2)
        with self.assertRaises(ValueError):
            Trainer(SMALL, [])
        with self.assertRaises(ValueError):
            Trainer(SMALL, [WEIGHTED], microbatch=0)

    def test_schedule_and_replay(self):
        plan = (replace(WEIGHTED, answer_weight=1), replace(WEIGHTED, learning_rate=0.0003))
        direct = Trainer(SMALL, plan)
        first = direct.step()
        saved = direct.checkpoint()
        resumed = Trainer(SMALL, plan)
        resumed.restore(*saved)
        demo.check_replay(direct, resumed)
        second = direct.step()
        self.assertEqual(first["weight_sum"], 12)
        self.assertEqual(second["weight_sum"], 40)
        self.assertEqual(resumed.step(), second)
        self.assertEqual(resumed.optimizer.param_groups[0]["lr"], 0.0003)
        self.assertLessEqual(torch.nn.utils.get_total_norm(
            [p.grad for p in direct.model.parameters()]).item(), 1.00001)
        demo.check_replay(direct, resumed)
        with self.assertRaises(StopIteration):
            resumed.step()

    def test_mismatched_or_damaged_snapshots(self):
        source = Trainer(SMALL, [WEIGHTED])
        source.step()
        data, digest = source.checkpoint()
        for change in (replace(WEIGHTED, answer_weight=3), replace(WEIGHTED, learning_rate=0.01),
                       replace(WEIGHTED, rows=ROWS[::-1]), replace(WEIGHTED, rows=ROWS[:1])):
            with self.assertRaisesRegex(ValueError, "schedule"):
                Trainer(SMALL, [change]).restore(data, digest)
        for args in (dict(seed=1), dict(microbatch=1)):
            with self.assertRaisesRegex(ValueError, "schedule"):
                Trainer(SMALL, [WEIGHTED], **args).restore(data, digest)
        target = Trainer(SMALL, [WEIGHTED])
        with self.assertRaisesRegex(ValueError, "digest"):
            target.restore(data[:-1], digest)
        state = torch.load(BytesIO(data), weights_only=True)
        state["cursor"] = 2
        stream = BytesIO()
        torch.save(state, stream)
        invalid = stream.getvalue()
        with self.assertRaisesRegex(ValueError, "cursor"):
            target.restore(invalid, sha256(invalid).hexdigest())
        demo.check_replay(target, Trainer(SMALL, [WEIGHTED]))

    def test_demo(self):
        result = demo.run()
        self.assertTrue(result["replay_exact"])
        self.assertEqual([r["weight_sum"] for r in result["updates"]], [155, 211])
        self.assertEqual(result["grading"]["joint"]["n"], 1)
        self.assertEqual(result["grading"]["intact_stop"]["n"], 2)

    def test_generator_stop_cap_and_invalid(self):
        class Stub:
            shape = demo.TINY

            def __init__(self, tokens):
                self.tokens = iter(tokens)

            def __call__(self, inputs):
                return F.one_hot(torch.tensor([[next(self.tokens)]]), self.shape.vocab)

        def run(tokens):
            return demo.generate(Stub(tokens), (2, 6, 1, 5, 3), limit=len(tokens))

        self.assertEqual(run([EOS]), dict(text="", cap=False, eos=True, malformed=False))
        self.assertTrue(run([PAD])["malformed"])
        self.assertTrue(run([demo.OFFSET + 255, EOS])["malformed"])
        self.assertTrue(run(demo.encode("x"))["cap"])
        self.assertEqual(run((*demo.encode("π"), EOS))["text"], "π")
