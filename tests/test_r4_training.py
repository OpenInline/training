"""Synthetic CPU-only loss and restart checks. No model downloads or real studies."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import ROOT, file_hash, model_spec
from pilot import Example, read_config


@unittest.skipUnless(
    all(importlib.util.find_spec(p) for p in ("torch", "peft", "transformers")),
    "Optional training dependencies",
)
class ResearchTraining(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.rows = [
            Example([1, 2, 3], [7, 8, 6]),
            Example([2, 3], [6]),
            Example([4, 5], [6]),
            Example([2, 5, 1], [9, 6]),
        ]
        self.kinds = ["answer", "missing", "intact", "answer"]
        self.pairs = [{"unresolved": 1, "supported": 0}]
        change = patch("objectives.EOS", 6)
        change.start()
        self.addCleanup(change.stop)

    def test_pair_map(self):
        from objectives import make_objective, offsets

        obj = make_objective("rank", self.kinds, self.rows, self.pairs)
        self.assertEqual(list(offsets([0, 1, 2, 3], self.rows, obj)), [3])
        for bad in (
            None,
            [],
            self.pairs * 2,
            [{"unresolved": 1, "supported": 2}],
            [{"unresolved": True, "supported": 0}],
        ):
            with self.assertRaises(ValueError):
                make_objective("rank", self.kinds, self.rows, bad)
        with self.assertRaises(ValueError):
            make_objective("plain", self.kinds, self.rows, self.pairs)

    def test_loss_values_and_gradients(self):
        import torch
        from objectives import terms, make_objective, backward
        from train import collate

        x = torch.randn(2, 10, dtype=torch.float64, requires_grad=True)
        p = x.softmax(1)[:, 6]
        binary, rank = terms(x, "rank", 6)
        self.assertAlmostEqual(binary.item(), (-4 * torch.log1p(-p[1])).item())
        self.assertAlmostEqual(
            rank.item(),
            (2 * torch.nn.functional.softplus(1 - p[0].logit() + p[1].logit())).item(),
        )
        (binary + rank).backward()
        self.assertLess(x.grad[0, 6].item(), 0)
        self.assertGreater(x.grad[1, 6].item(), 0)
        batch = collate(self.rows, "cpu")
        for mode in ("plain", "weight5"):
            logits = torch.randn(7, 10, requires_grad=True)
            obj = make_objective(mode, self.kinds, self.rows)
            stats = backward(
                None, self.rows, [[0, 1, 2, 3]], [batch], obj, 7, lambda *_: logits
            )
            ce = torch.nn.functional.cross_entropy(logits, batch[-1], reduction="none")
            want = (ce.sum() + (4 if mode == "weight5" else 0) * ce[3]) / 7
            torch.testing.assert_close(
                logits.grad, torch.autograd.grad(want, logits)[0]
            )
            self.assertAlmostEqual(stats["objective_loss"], want.item(), places=5)

    def test_preflight_guard_and_pair_pin(self):
        import research

        data = self.root / "train.jsonl"
        data.write_text("".join(json.dumps({"kind": k}) + "\n" for k in self.kinds))
        file = self.root / "pairs.json"
        file.write_text(json.dumps(self.pairs))
        report = {"inputs": {"splits": {"train": {"sha256": file_hash(data)}}}}
        cfg = {"run": {"seed": 702, "validate_every": 1}}
        argv = [
            "--study",
            str(self.root),
            "--study-sha256",
            "demo",
            "--config",
            "unused",
            "--objective",
            "binary",
            "--pairs",
            str(file),
            "--pairs-sha256",
            file_hash(file),
            "--initialization-seed",
            "1702",
        ]
        with patch.object(
            research, "prepare", return_value=(cfg, self.rows, [], [[[0, 1]]], report)
        ), patch.object(research, "fit") as fit, contextlib.redirect_stdout(
            io.StringIO()
        ):
            research.main(argv)
            self.assertEqual(report["initialization_seed"], 1702)
            self.assertEqual(cfg["run"]["seed"], 702)
            file.write_text("[]")
            with self.assertRaisesRegex(ValueError, "Pair digest"):
                research.main(argv)
            fit.assert_not_called()

    def test_paused_run_matches_uninterrupted(self):
        import torch, numpy as np
        from safetensors.torch import load_file
        from train import fit, attach, Qwen2Config, Qwen2ForCausalLM
        from objectives import make_objective
        from pause import validate

        cfg = read_config(ROOT / "configs/markdown-r4.toml")
        cfg["run"].update(device="cpu", updates=4, warmup=1, validate_every=2)
        cfg["adapter"].update(rank=2, alpha=4, last_layers=1)
        spec = model_spec("7b")
        report = dict(
            config=cfg,
            stage_batches=True,
            initialization_seed=1702,
            size="7b",
            base=spec["repo_id"],
            model_revision=spec["revision"],
        )

        def tiny(*_):
            torch.manual_seed(report["initialization_seed"])
            config = Qwen2Config(
                vocab_size=11,
                hidden_size=8,
                intermediate_size=16,
                num_attention_heads=2,
                num_key_value_heads=1,
                num_hidden_layers=1,
                tie_word_embeddings=False,
            )
            model = attach(Qwen2ForCausalLM(config), cfg["adapter"], "7b")
            return model, [p for p in model.parameters() if p.requires_grad]

        objective = make_objective("rank", self.kinds, self.rows, self.pairs)
        args = (cfg, self.rows, self.rows, [[[0]], [[1, 2]], [[1]], [[3]]], report)
        full, split = self.root / "full", self.root / "split"
        with patch("train.load_adapter", side_effect=tiny), contextlib.redirect_stdout(
            io.StringIO()
        ):
            fit(*args, full, objective=objective)
            pin = fit(*args, split, objective=objective, until=2)
            expected = (random.random(), np.random.rand(), torch.rand(1).item())
            with self.assertRaises(ValueError):
                validate(split, report, 2, "0" * 64)
            with self.assertRaises(ValueError):
                validate(split, report | {"initialization_seed": 123}, 2, pin)
            other = model_spec("1.5b")
            changed = dict(
                report,
                size="1.5b",
                base=other["repo_id"],
                model_revision=other["revision"],
            )
            with self.assertRaisesRegex(ValueError, "Run configuration changed"):
                validate(split, changed, 2, pin)
            fit(*args, split, objective=objective, resume=(2, pin))
            self.assertEqual(
                expected, (random.random(), np.random.rand(), torch.rand(1).item())
            )
            with self.assertRaises(ValueError):
                validate(split, report, 2, pin)

        def history(path):
            return [
                {k: v for k, v in json.loads(s).items() if k != "seconds"}
                for s in (path / "metrics.jsonl").read_text().splitlines()
            ]

        self.assertEqual(history(full), history(split))
        name = "step-0004/adapter_model.safetensors"
        for k, v in load_file(full / name).items():
            self.assertTrue(torch.equal(v, load_file(split / name)[k]))

    def test_order_validation(self):
        from research import read_order

        settings = dict(microbatch=2, updates=2, seed=702, warmup=1, validate_every=1)
        groups = [[[2, 0]], [[3, 1]]]
        path = self.root / "order.json"

        def write(g):
            path.write_text(
                json.dumps(dict(settings=settings, updates=g, zero_based=True))
            )
            return file_hash(path)

        pin = write(groups)
        self.assertEqual(read_order(path, pin, settings, self.rows), groups)
        with self.assertRaises(ValueError):
            read_order(path, pin, settings | {"seed": 1702}, self.rows)
        for invalid in (
            [[[2, 0]], [[3, 0]]],
            [[[2, 0, 1]], [[3]]],
            [[[2, 0]], [[3, True]]],
        ):
            with self.assertRaises(ValueError):
                read_order(path, write(invalid), settings, self.rows)
        with self.assertRaisesRegex(ValueError, "Order digest"):
            read_order(path, pin, settings, self.rows)
