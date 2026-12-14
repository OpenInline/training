"""Synthetic inputs only. Never load a checkpoint or start an optimizer."""

import contextlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import ROOT, model_spec
from pilot import Example, batches, plan, read_config
from prepare import MIDDLE, PREFIX, SUFFIX, guard_tokens
from study import freeze, groups_hash, load_study, matched_plan, read_split

FULL = ROOT / "configs/markdown-full.toml"


class Tokens:
    tokens: ClassVar = {
        PREFIX: 151659,
        SUFFIX: 151661,
        MIDDLE: 151660,
        "<|endoftext|>": 151643,
    }

    def token_to_id(self, text):
        return self.tokens[text]

    def get_added_tokens_decoder(self):
        return {v: k for k, v in self.tokens.items()}

    def encode_batch(self, texts, add_special_tokens):
        pattern = "|".join(map(re.escape, self.tokens)) + "|."
        return [
            SimpleNamespace(
                ids=[
                    self.tokens[c] if c in self.tokens else ord(c)
                    for c in re.findall(pattern, text, re.DOTALL)
                ]
            )
            for text in texts
        ]

    def decode(self, ids, skip_special_tokens=True):
        special = self.get_added_tokens_decoder()
        return "".join(special[i] if i in special else chr(i) for i in ids)


def row(n, kind="answer", answer="oak"):
    return {
        "prompt": f"{PREFIX}Tree {n}{SUFFIX}.{MIDDLE}",
        "completion": answer,
        "kind": kind,
    }


def lines(*rows):
    return "".join(json.dumps(r) + "\n" for r in rows).encode()


class StudyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.train = self.folder / "train.jsonl"
        self.train.write_bytes(
            lines(
                row(1),
                row(2, "intact", ""),
                row(3, "missing", ""),
                row(4, "conflict", ""),
            )
        )
        (self.folder / "validation.jsonl").write_bytes(lines(row(5)))

    def test_explicit_eos_only(self):
        pin = freeze(self.folder)
        t, v, inputs = load_study(self.folder, pin, Tokens())
        self.assertEqual(
            [x.target for x in t], [[111, 97, 107, 151643]] + [[151643]] * 3
        )
        self.assertEqual(len(v), 1)
        self.assertEqual(inputs["splits"]["train"]["counts"]["missing"], 1)
        with self.assertRaisesRegex(ValueError, "empty target"):
            guard_tokens(Tokens(), [(row(2)["prompt"], "")])
        with self.assertRaises(FileExistsError):
            freeze(self.folder)
        with self.assertRaisesRegex(ValueError, "manifest"):
            load_study(self.folder, "0" * 64, Tokens())
        self.train.write_bytes(lines(row(9)))
        with self.assertRaisesRegex(ValueError, "Changed"):
            load_study(self.folder, pin, Tokens())

    def test_matched_schedule(self):
        pin = freeze(self.folder)
        control, _, inputs = load_study(self.folder, pin, Tokens())
        run = {"updates": 2, "microbatch": 2, "seed": 702}
        expected = plan(control, run)
        match = (self.folder, pin, groups_hash(expected))

        # A longer prompt moves the intact row under ordinary length sorting.
        variant = control.copy()
        variant[1] = Example(control[1].prompt + [33] * 30, control[1].target)
        self.assertNotEqual(plan(variant, run), expected)
        groups, audit = matched_plan(match, Tokens(), variant, inputs, run)
        self.assertEqual(groups, expected)
        self.assertTrue(audit["same_targets"])
        self.assertFalse(audit["same_prompts"])

        # A length-only target experiment keeps the prompts fixed.
        changed = control.copy()
        changed[0] = Example(control[0].prompt, [42, 151643])
        groups, audit = matched_plan(match, Tokens(), changed, inputs, run)
        self.assertEqual(groups, expected)
        self.assertFalse(audit["same_targets"])
        self.assertTrue(audit["same_prompts"])

        with self.assertRaisesRegex(ValueError, "optimizer groups"):
            matched_plan(match, Tokens(), variant, inputs, run | {"updates": 1})
        with self.assertRaisesRegex(ValueError, "manifest"):
            matched_plan(
                (self.folder, "0" * 64, match[2]), Tokens(), control, inputs, run
            )
        with self.assertRaisesRegex(ValueError, "validation"):
            matched_plan(match, Tokens(), variant, {"splits": {"validation": {}}}, run)
        with self.assertRaisesRegex(ValueError, "row counts"):
            matched_plan(match, Tokens(), variant[:-1], inputs, run)
        with self.assertRaisesRegex(ValueError, "ordered"):
            matched_plan(match, Tokens(), list(reversed(control)), inputs, run)
        changed[0] = Example(control[0].prompt, [151643])
        with self.assertRaisesRegex(ValueError, "Stop positions"):
            matched_plan(match, Tokens(), changed, inputs, run)

    def test_structural_failures(self):
        for invalid in [
            row(2, "missing", "x"),
            row(2, "intact", " "),
            row(2, "other", ""),
            row(2, "answer", ""),
            row(2, "answer", "  "),
            row(2, "answer", None),
            row(2) | {"extra": 123},
            row(2) | {"prompt": "no FIM"},
        ]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                read_split(lines(row(1), invalid))
        for payload in [
            lines(row(1), row(1)),
            lines(row(5)),
            lines(row(2, "missing", "")),
            b'{"kind":"answer","kind":"missing"}',
            lines(row(1)) + b"\n",
        ]:
            self.train.write_bytes(payload)
            with self.assertRaises(ValueError):
                freeze(self.folder)

    def test_token_limits_and_control_tokens(self):
        for n, target in [
            (1, "a" * 24),
            (2, "<|endoftext|>"),
            ("a" * 2048, "x"),
            ("<|endoftext|>", "x"),
        ]:
            with self.subTest(n=str(n)[:10]), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                (folder / "train.jsonl").write_bytes(lines(row(n, "answer", target)))
                (folder / "validation.jsonl").write_bytes(lines(row(0)))
                with self.assertRaises(ValueError):
                    load_study(folder, freeze(folder), Tokens())

    def test_invalid_config(self):
        path = self.folder / "bad.toml"
        for val in ['"bad_proj"', '"q_proj"', "12"]:
            path.write_text(FULL.read_text().replace('"up_proj"', val))
            with self.assertRaisesRegex(ValueError, "projections"):
                read_config(path)
        path.write_text(
            FULL.read_text().replace("last_layers = 28", "last_layers = 29")
        )
        with self.assertRaises(ValueError):
            read_config(path)


@unittest.skipUnless(
    all(importlib.util.find_spec(p) for p in ("torch", "peft", "transformers")),
    "Optional training dependencies",
)
class ResearchTests(unittest.TestCase):
    def test_research_size_preflight(self):
        import experiment
        import research

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            cfg = read_config(FULL)
            run = cfg["run"]
            count = run["updates"] * run["microbatch"]
            (folder / "train.jsonl").write_bytes(lines(*(row(i) for i in range(count))))
            (folder / "validation.jsonl").write_bytes(lines(row(count)))
            args = [
                "--study",
                tmp,
                "--study-sha256",
                freeze(folder),
                "--config",
                str(FULL),
            ]
            for flags, size in [
                ([], "7b"),
                (["--size", "7b"], "7b"),
                (["--size", "1.5b"], "1.5b"),
            ]:
                with (
                    self.subTest(size=flags),
                    patch.object(experiment, "verify_model") as verify,
                    patch.object(experiment, "Tokenizer") as tokenizer,
                    patch.object(experiment, "model_plan", return_value={}) as plan,
                    patch.object(research, "fit") as fit,
                    contextlib.redirect_stdout(io.StringIO()) as output,
                ):
                    tokenizer.from_file.return_value = Tokens()
                    research.main(args + flags)
                    verify.assert_called_once_with(size)
                    plan.assert_called_once_with(cfg["adapter"], size)
                    fit.assert_not_called()
                    report, _ = json.JSONDecoder().raw_decode(output.getvalue())
                    spec = model_spec(size)
                    self.assertEqual(report["run"]["size"], size)
                    self.assertEqual(report["run"]["base"], spec["repo_id"])
                    self.assertEqual(report["run"]["model_revision"], spec["revision"])
            with (
                patch.object(research, "prepare") as prepare,
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                research.main(args + ["--size", "3b"])
            prepare.assert_not_called()

    def test_meta_full_depth(self):
        import torch
        from check_adapter import check_config
        from instrument.runtime import factor_shapes
        from peft import get_peft_model_state_dict
        from train import Qwen2Config, Qwen2ForCausalLM, attach

        adapter = read_config(FULL)["adapter"]
        for size, hidden, wide, heads, kv, count in [
            ("1.5b", 1536, 8960, 12, 2, 18_464_768),
            ("7b", 3584, 18944, 28, 4, 40_370_176),
        ]:
            with self.subTest(size=size), torch.device("meta"):
                config = Qwen2Config(
                    hidden_size=hidden,
                    intermediate_size=wide,
                    num_attention_heads=heads,
                    num_key_value_heads=kv,
                    num_hidden_layers=28,
                    tie_word_embeddings=size == "1.5b",
                )
                base = Qwen2ForCausalLM(config).to(dtype=torch.bfloat16)
                tied = base.lm_head.weight is base.model.embed_tokens.weight
                self.assertEqual(tied, size == "1.5b")
                model = attach(base, adapter, size)
                cfg = model.peft_config["default"].to_dict()
                check_config(cfg, model_spec(size), adapter)
                state = get_peft_model_state_dict(model, save_embedding_layers=False)
                self.assertEqual(
                    {k: tuple(v.shape) for k, v in state.items()},
                    factor_shapes(size, adapter),
                )
                self.assertEqual(len(state), 392)
                self.assertEqual(sum(t.numel() for t in state.values()), count)
                self.assertEqual(sum(".mlp." in k for k in state), 168)
                self.assertEqual(sum(".self_attn." in k for k in state), 224)
                self.assertTrue(all(v.dtype == torch.float32 for v in state.values()))

    def test_staging_padding_and_reduction(self):
        import torch
        from train import collate, evaluate, read_losses, stage_batches

        data = [Example([1, 2, 3], [4, 5, 6]), Example([1, 2], [6])]
        batch = stage_batches(data, [[[0, 1]]], "cpu")[0][0]
        self.assertEqual(batch[1].tolist(), [2, 3, 4, 6])
        self.assertEqual(batch[2].tolist(), [4, 5, 6, 6])
        self.assertTrue(
            all(
                torch.equal(a, b)
                for a, b in zip(batch, collate(data, "cpu"), strict=True)
            )
        )
        self.assertEqual(
            read_losses(0.0, [torch.tensor(v) for v in (1e8, 1.0, -1e8)]), 1.0
        )
        rows = data * 33
        run = {"device": "cpu", "microbatch": 2}
        model = torch.nn.Identity()
        staged = stage_batches(rows, [batches(rows, 2)], "cpu")[0]
        with patch("train.batch_loss", side_effect=lambda m, b: b[2].float().sum()):
            self.assertEqual(evaluate(model, rows, run), 21 / 4)
            self.assertEqual(evaluate(model, rows, run, staged), 21 / 4)

    def test_preflight_only(self):
        import experiment

        args = ["markdown", "--size", "7b", "--config", str(FULL), "--study", "unused"]
        with (
            patch.object(experiment, "fit") as fit,
            patch.object(
                experiment, "prepare", return_value=({}, [], [], [], {})
            ) as prep,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            with self.assertRaises(ValueError):
                experiment.main(args)
            with self.assertRaises(ValueError):
                experiment.main(["go", *args[1:], "--study-sha256", "a" * 64])
            match = ["--match-plan", "control", "b" * 64, "c" * 64]
            with self.assertRaisesRegex(ValueError, "requires --study"):
                experiment.main(["markdown", "--size", "7b", *match])
            prep.assert_not_called()
            experiment.main(args + ["--study-sha256", "a" * 64, "--stage-batches"])
            self.assertTrue(prep.call_args.kwargs["stage"])
            experiment.main(args + ["--study-sha256", "a" * 64, *match])
            self.assertEqual(prep.call_args.kwargs["match"], match[1:])
            fit.assert_not_called()
