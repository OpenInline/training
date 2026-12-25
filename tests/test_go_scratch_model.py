"""Check full layouts without allocating checkpoints and use a tiny CPU decoder for behavior."""
import importlib.util
import unittest

HAS_TORCH = importlib.util.find_spec("torch") is not None
if HAS_TORCH:
    import torch
    from torch.nn import functional as F

    from scripts.go_scratch.model import Decoder, Shape, initialize
    from scripts.go_scratch.shapes import CONFIGS


@unittest.skipUnless(HAS_TORCH, "install requirements-train.txt for decoder tests")
class ScratchModelTests(unittest.TestCase):
    def test_tied_layouts(self):
        totals = {"Go50-P0-A": 48_777_600, "Go50": 49_295_872,
                  "Go100": 99_635_840, "Go250": 247_497_728}
        self.assertEqual(CONFIGS.keys(), totals.keys())
        with torch.device("meta"):
            for name, shape in CONFIGS.items():
                with self.subTest(name=name):
                    model = Decoder(shape)
                    self.assertEqual(sum(p.numel() for p in model.parameters()), totals[name])
                    self.assertEqual(len(model.state_dict()), 9 * shape.layers + 2)
                    self.assertEqual(shape.width // shape.heads, 64)

    def test_initialize_ignores_an_outer_device_context(self):
        shape = Shape(2, 16, 2, 24, vocab=32, context=6)
        expected = initialize(shape, seed=23)
        state = torch.get_rng_state()
        with torch.device("meta"):
            model = initialize(shape, seed=23)
            self.assertEqual(torch.empty(0).device.type, "meta")
        self.assertTrue(torch.equal(state, torch.get_rng_state()))
        for tensor in (*model.parameters(), *model.buffers()):
            self.assertEqual(tensor.device.type, "cpu")
        for name, value in model.state_dict().items():
            self.assertTrue(torch.equal(value, expected.state_dict()[name]))

    def test_causality_tied_output_and_initialization(self):
        self.enterContext(torch.inference_mode())
        state = torch.get_rng_state()
        model = initialize(Shape(2, 16, 2, 24, vocab=32, context=6))
        self.assertTrue(torch.equal(state, torch.get_rng_state()))
        ids = torch.tensor([[2, 5, 1, 6, 3, 7], [2, 5, 1, 6, 3, 8]])
        logits = model(ids)
        torch.testing.assert_close(logits[0, :-1], logits[1, :-1])
        x = model.embed_tokens(ids)
        for layer in model.layers:
            x = layer(x, model.cos, model.sin)
        torch.testing.assert_close(logits, F.linear(model.norm(x), model.embed_tokens.weight))
        self.assertTrue(torch.equal(logits, initialize(model.shape)(ids)))
        for length in (0, 7):
            with self.assertRaises(ValueError):
                model(torch.zeros((1, length), dtype=torch.long))

    def test_odd_rotary_dimension(self):
        with self.assertRaises(ValueError):
            Decoder(Shape(1, 12, 4, 16))
