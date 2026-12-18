"""Planning, launch guards and inference-only checks on a tiny random CPU fixture."""

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import MANIFESTS, ROOT, table
from pilot import Example, learning_rate, plan, read_config, target_count

CONFIG = ROOT / "configs/go-001.toml"


class PlanTests(unittest.TestCase):
    def test_update_schedule(self):
        run = read_config(CONFIG)["run"]
        self.assertAlmostEqual(learning_rate(run, 1), run["peak_lr"] / run["warmup"])
        self.assertAlmostEqual(learning_rate(run, run["warmup"]), run["peak_lr"])
        self.assertAlmostEqual(
            learning_rate(run, run["updates"]), run["peak_lr"] * run["min_lr_ratio"]
        )

    def test_epoch_coverage_and_balance(self):
        run = dict(read_config(CONFIG)["run"], updates=5)
        rows = [Example([1, 2] * (i + 1), [3] * (i % 4 + 1)) for i in range(41)]
        groups = plan(rows, run)
        self.assertEqual(groups, plan(rows, run))
        self.assertEqual(
            sorted(i for g in groups for b in g for i in b), list(range(41))
        )
        self.assertEqual(
            sum(target_count(rows, g) for g in groups), sum(len(r.target) for r in rows)
        )
        self.assertLessEqual(
            max(target_count(rows, g) for g in groups)
            - min(target_count(rows, g) for g in groups),
            8,
        )
        with self.assertRaises(ValueError):
            plan(rows, dict(run, updates=100))

    def test_validation_manifest(self):
        val = table(MANIFESTS / "validation.tsv")
        held = {
            r["sha256"]
            for r in table(MANIFESTS / "holdouts.tsv")
            if r["field"] == "prompt"
        }
        train = {r["prompt_sha256"] for r in table(MANIFESTS / "pilot-6000.tsv")}
        prompts = {r["prompt_sha256"] for r in val}
        self.assertEqual(len(prompts), 453)
        self.assertEqual(len(val), len(prompts))
        self.assertTrue(prompts <= held)
        self.assertTrue(prompts.isdisjoint(train))
        self.assertEqual({r["split"] for r in val}, {"train", "validation"})


@unittest.skipUnless(
    all(importlib.util.find_spec(p) for p in ("torch", "peft", "transformers")),
    "Install requirements-train.txt for adapter tests",
)
class AdapterTests(unittest.TestCase):
    def test_loose_7b_weights_block_planning_and_loading(self):
        import train

        cfg = read_config(CONFIG)
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(train, "model_dir", return_value=Path(tmp)),
            patch.object(train.Qwen2ForCausalLM, "from_pretrained") as load,
        ):
            (Path(tmp) / "model.safetensors").write_bytes(b"unexpected")
            with self.assertRaisesRegex(ValueError, "Unexpected base model files"):
                train.model_plan(cfg["adapter"], "7b")
            with self.assertRaisesRegex(ValueError, "Unexpected base model files"):
                train.load_adapter(cfg, {"size": "7b"})
            load.assert_not_called()

    def test_no_implicit_execution(self):
        import train

        cfg = read_config(CONFIG)
        cfg["run"]["device"] = "cpu"
        rows = [Example([1, 2], [3])] * 100
        with (
            patch.object(sys, "argv", ["train.py"]),
            patch.object(train, "fit") as fit,
            patch.object(train, "read_config", return_value=cfg),
            patch.object(train, "verify"),
            patch.object(train, "datasets", return_value=(rows, rows)),
            patch.object(train, "verify_model"),
            patch.object(train, "model_plan", return_value={}),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            train.main()
            fit.assert_not_called()

    def test_refuse_existing_run(self):
        import train

        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(sys, "argv", ["train.py", "--execute", "--output", folder]),
            patch.object(train, "fit") as fit,
            self.assertRaisesRegex(ValueError, "new --output"),
        ):
            train.main()
        fit.assert_not_called()

    def test_shifted_indices_exclude_prompt_and_padding(self):
        from train import collate

        data = [Example([2, 5, 9], [7, 4, 1]), Example([3, 9], [8, 1])]
        x, positions, labels = collate(data, "cpu")
        self.assertEqual(x.tolist(), [[2, 5, 9, 7, 4], [3, 9, 8, 0, 0]])
        self.assertEqual(positions.tolist(), [2, 3, 4, 6, 7])
        self.assertEqual(labels.tolist(), [7, 4, 1, 8, 1])

    def test_sparse_loss_matches_full_logits(self):
        import torch
        from train import Qwen2Config, Qwen2ForCausalLM, attach, loss_sum

        cfg = Qwen2Config(
            vocab_size=32,
            hidden_size=16,
            intermediate_size=32,
            num_attention_heads=2,
            num_key_value_heads=1,
            num_hidden_layers=2,
            tie_word_embeddings=True,
            bos_token_id=1,
            eos_token_id=1,
        )
        rows = [Example([2, 5, 9], [7, 4, 1]), Example([3, 9], [8, 1])]
        with torch.inference_mode():
            base = Qwen2ForCausalLM(cfg)
            adapter = dict(read_config(CONFIG)["adapter"], last_layers=1)
            model = attach(base, adapter).eval()
            self.assertEqual(sum(p.requires_grad for p in model.parameters()), 8)
            self.assertTrue(
                all(
                    "layers.1." in name and "lora_" in name
                    for name, p in model.named_parameters()
                    if p.requires_grad
                )
            )
            reference = 0.0
            for r in rows:
                ids = torch.tensor([r.prompt + r.target])
                logits = base(input_ids=ids, use_cache=False).logits[
                    0, len(r.prompt) - 1 : -1
                ]
                reference += torch.nn.functional.cross_entropy(
                    logits.float(), torch.tensor(r.target), reduction="sum"
                ).item()
            self.assertAlmostEqual(
                loss_sum(model, rows, "cpu").item(), reference, places=4
            )
