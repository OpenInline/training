"""Instrumented generation checks with local synthetic streams and CPU tensors."""

import contextlib
import importlib.util
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import inference
from common import ROOT, file_hash, sha
from decisions import EOS, report
from instrument import runtime, stream

VOCAB = stream.VOCAB["7b"]


def answer():
    return stream.observe([(42, "x", (-3.0, 42, -1.0)), (EOS, "", None)], 24, VOCAB)


class EvidenceTests(unittest.TestCase):
    def test_stop_length_and_suppression(self):
        stop = stream.observe([(EOS, "", (-0.5, EOS + 1, -2.0))], 24, VOCAB)
        self.assertAlmostEqual(stop["eos_probability"], math.exp(-0.5))
        self.assertEqual(stop["eos_margin"], 1.5)
        result = stream.observe([(5, "", (-1.0, 5, -1.0)), (6, "é", None)], 2, VOCAB)
        self.assertEqual(result["finish_reason"], "length")
        self.assertEqual(result["raw"], "é")
        key = "a" * 64
        cases = {key: ({"language": "markdown"}, "prompt")}
        with patch.object(stream, "editor", return_value=[{"key": key, "visible": ""}]):
            hidden = stream.replay(None, cases, {key: answer()}, VOCAB)[key]
            self.assertEqual(hidden["raw"], "x")
            self.assertEqual(hidden["visible"], "")
            self.assertNotEqual(hidden["first_token_id"], EOS)
        with self.assertRaisesRegex(ValueError, "request IDs"):
            stream.replay(None, cases, {}, VOCAB)

    def test_reject_broken_evidence(self):
        for change in [
            {"raw": "other"},
            {"chunks": ["x"]},
            {"token_ids": [EOS, EOS]},
            {"first_token_id": 44},
            {"best_other_id": EOS},
            {"eos_logprob": float("nan")},
            {"eos_probability": 0.1},
            {"eos_margin": -9},
            {"finish_reason": "length"},
            {"best_other_logprob": -4, "eos_margin": 1},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                stream.validate(answer() | change, 24, VOCAB)
        with self.assertRaisesRegex(ValueError, "Empty"):
            stream.observe([], 24, VOCAB)
        with self.assertRaisesRegex(ValueError, "after termination"):
            stream.observe([(EOS, "", (0.0, 2, -5.0)), (1, "oops", None)], 24, VOCAB)
        with self.assertRaisesRegex(ValueError, "termination"):
            stream.observe([(42, "x", (-2.0, 42, -1.0))], 24, VOCAB)

    def test_blind_inputs_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "requests.jsonl"
            row = {"language": "go", "left": "x", "right": "."}
            for change in [
                {"answer": "secret"},
                {"language": "unknown"},
                {"left": None},
            ]:
                data.write_text(json.dumps(row | change))
                with self.assertRaisesRegex(ValueError, "language"):
                    stream.requests(data, Path(tmp))
            data.write_text((json.dumps(row) + "\n") * 2)
            with (
                patch.object(stream, "editor", return_value=["a", "a"]),
                self.assertRaisesRegex(ValueError, "Repeated"),
            ):
                stream.requests(data, Path(tmp))

    def test_control_tokens_and_budget(self):
        tok = Mock()
        for ids in (
            [151659, 151661, EOS, 151660],
            [151659, 151660, 151661],
            [151659] + [1] * 2022 + [151661, 151660],
        ):
            tok.encode.return_value.ids = ids
            with self.assertRaises(ValueError):
                stream.tokenize(tok, "x", 24)
        self.assertEqual(stream.budget({"language": "typescriptreact"}), 128)
        self.assertEqual(stream.budget({"language": "markdown"}), 24)

    def test_architecture_and_route_guards(self):
        for size, dims in [("1.5b", (1536, 8960)), ("7b", (3584, 18944))]:
            cfg = runtime.read_config(ROOT / "configs/markdown-full.toml")["adapter"]
            shapes = runtime.factor_shapes(size, cfg)
            self.assertEqual(len(shapes), 392)
            self.assertEqual(
                shapes[runtime.PREFIX + "0.mlp.down_proj.lora_A.weight"], (16, dims[1])
            )
            self.assertEqual(
                shapes[runtime.PREFIX + "27.self_attn.q_proj.lora_B.weight"],
                (dims[0], 16),
            )
        for step, folder in [(0, Path(".")), (1, None), (-1, Path("."))]:
            with self.assertRaisesRegex(ValueError, "Step zero"):
                runtime.inspect(SimpleNamespace(step=step, adapter=folder))

        with self.assertRaisesRegex(ValueError, "checkpoint step"):
            runtime.inspect(SimpleNamespace(step=23, adapter=Path("step-0092")))

    def test_no_accidental_generation(self):
        with patch.object(inference, "requests") as requests:
            for extra in [
                ["--execute"],
                ["--output", "new.json"],
                ["--expected", "bad"],
            ]:
                with self.assertRaisesRegex(ValueError, "together"):
                    inference.main(
                        [
                            "capture",
                            "--editor",
                            ".",
                            "--requests",
                            "r",
                            "--size",
                            "7b",
                            "--run",
                            "x",
                            "--step",
                            "0",
                            "--config",
                            "c",
                            *extra,
                        ]
                    )
            requests.assert_not_called()

    def test_pinned_round_trip_and_scoring(self):
        def mock_editor(folder, rows):
            prompts = [r["left"] + "·" + r["right"] for r in rows]
            if "chunks" not in rows[0]:
                return prompts
            return [
                {"key": sha(p.encode()), "visible": "".join(row["chunks"])}
                for p, row in zip(prompts, rows, strict=True)
            ]

        def invoke(*args):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                inference.main([*map(str, args), "--editor", "."])
                return out.getvalue().strip()

        tok = Mock()
        tok.encode.return_value.ids = [151659, 42, 151661, 151660]
        info = {"size": "7b", "files": {}, "versions": {"synthetic": "1"}}
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(inference, "editor", mock_editor),
            patch.object(stream, "editor", mock_editor),
            patch("tokenizers.Tokenizer") as tokenizer,
            patch.object(runtime, "inspect", return_value=(Path(tmp), {}, info, None)),
            patch.object(runtime, "torch_runner") as runner,
            patch.object(runtime, "mlx_runner") as mlx,
        ):
            tokenizer.from_file.return_value = tok
            folder = Path(tmp) / "demo"
            pin = invoke("example", "--output-dir", folder)
            trace, output = folder / "trace.json", folder / "step.json"
            common = ["--requests", folder / "requests.jsonl"]
            capture = [
                "capture",
                *common,
                "--config",
                "unused",
                "--run",
                "fixture",
                "--size",
                "7b",
                "--step",
                "0",
                "--panel-sha256",
                pin,
            ]
            plan = json.loads(invoke(*capture))["plan_sha256"]
            with self.assertRaisesRegex(ValueError, "Plan changed"):
                invoke(*capture, "--execute", "--expected", "bad", "--output", trace)
            runner.assert_not_called()
            runner.return_value = lambda ids, limit: iter([(EOS, "", (-0.2, 3, -3.0))])
            receipt = json.loads(
                invoke(*capture, "--execute", "--expected", plan, "--output", trace)
            )
            mlx.assert_not_called()
            replay = [
                "replay",
                *common,
                "--trace",
                trace,
                "--trace-sha256",
                receipt["trace_sha256"],
            ]
            self.assertEqual(json.loads(invoke(*replay))["count"], 12)
            invoke(*replay, "--output", output)
            summary = report(folder / "panel.json", pin, [output])
            counts = summary["scores"][0]["all"]["counts"]
            self.assertEqual(counts["intact_eos"], 4)
            self.assertEqual(counts["open_false_silence"], 4)
            self.assertEqual(counts["missing_triple"], 0)
            with self.assertRaisesRegex(ValueError, "new output"):
                invoke(*replay, "--output", output)
            with self.assertRaises(FileExistsError):
                stream.publish(output, {})
            trace.write_bytes(trace.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "Trace SHA"):
                invoke(*replay)
            self.assertNotEqual(file_hash(trace), receipt["trace_sha256"])


@unittest.skipUnless(
    importlib.util.find_spec("torch"), "Optional training dependencies"
)
class TorchTests(unittest.TestCase):
    def test_static_projection_and_competitor_math_on_cpu(self):
        # Exercise the MLX wrapper with NumPy stand-ins. No MLX import or device.
        import numpy as np

        class Linear:
            scales = np.array([1.0], dtype=np.float32)

            def __call__(self, x):
                return x

        module = SimpleNamespace(q_proj=Linear())
        model = SimpleNamespace(
            layers=[None] * 27 + [SimpleNamespace(self_attn=module)], eval=lambda: None
        )
        key = runtime.PREFIX + "27.self_attn.q_proj.lora_"
        weights = {
            key + "A.weight": np.array([[2.0, 1.0]]),
            key + "B.weight": np.array([[3.0], [4.0]]),
        }
        mx = SimpleNamespace(
            load=lambda _: weights,
            contiguous=np.ascontiguousarray,
            addmm=lambda y, a, b: y + a @ b,
            concatenate=np.concatenate,
            argmax=np.argmax,
        )
        scores = np.full(EOS + 3, -20.0)
        scores[EOS], scores[EOS + 2] = -0.25, -2.0
        token = SimpleNamespace(
            token=EOS, text="", finish_reason="stop", logprobs=scores
        )
        lm = SimpleNamespace(
            load=lambda *a, **k: (model, SimpleNamespace(eos_token_ids={EOS})),
            stream_generate=lambda *a, **k: iter([token]),
        )
        modules = {
            "mlx": SimpleNamespace(core=mx, nn=SimpleNamespace(Module=object)),
            "mlx.core": mx,
            "mlx_lm": lm,
            "mlx_lm.sample_utils": SimpleNamespace(make_sampler=lambda **k: None),
        }
        settings = {"last_layers": 1, "projections": ["q_proj"], "rank": 1, "alpha": 2}
        with patch.dict(sys.modules, modules):
            run = runtime.mlx_runner(Path("."), Path("."), settings)
            self.assertEqual(list(run([1], 24)), [(EOS, "", (-0.25, EOS + 2, -2.0))])
            np.testing.assert_allclose(
                module.q_proj(np.array([[1.0, 2.0]])), [[25.0, 34.0]]
            )
            scores[9] = -0.1
            token.token = 9
            token.finish_reason = "length"
            self.assertEqual(next(run([1], 1))[2], (-0.25, 9, -0.1))

    def test_first_token_logits_and_cache_reset(self):
        import torch
        from tokenizers import Tokenizer, models

        tok = Tokenizer(models.WordLevel({"a": 0, "b": 1, "c": 2}, unk_token="a"))

        def model(input_ids, cache, **kwargs):
            self.assertEqual(input_ids.device.type, "cpu")
            self.assertEqual(kwargs, {"use_cache": True, "logits_to_keep": 1})
            logits = [1.0, 2.0, 5.0] if cache is None else [2.0, 4.0, 0.0]
            return SimpleNamespace(logits=torch.tensor([[logits]]), cache=1)

        for _ in range(2):
            first, last = runtime.torch_stream(model, tok, [0], 2, eos=1)
            self.assertEqual(first[:2], (2, "c"))
            self.assertEqual(last, (1, "", None))
            eos, other, score = first[2]
            self.assertEqual(other, 2)
            self.assertAlmostEqual(eos - score, -3, places=5)
