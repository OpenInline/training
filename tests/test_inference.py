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

    def test_mlx_decoding_preserves_native_chunks_and_flush_boundaries(self):
        for ids, chunks, expected in (
            ([EOS], [""], [""]),
            ([856, EOS], ["x", ""], [" x", ""]),
            ([856, EOS], [" x", ""], [" x", ""]),
            ([220, EOS], ["", ""], ["", " "]),
            ([220], [""], [" "]),
            ([262, 353, EOS], ["  ", " *", ""], ["   ", " *", ""]),
            ([1, 2, 3], ["", "é", "!"], ["", " é", "!"]),
            ([1, EOS], ["\tx", ""], ["\tx", ""]),
            ([1, EOS], ["\nx", ""], ["\nx", ""]),
        ):
            with self.subTest(ids=ids, chunks=chunks):
                tokenizer = Mock()
                tokenizer.decode.return_value = "".join(expected)
                stats = (-0.2, 1, -3.0) if ids[0] == EOS else (-3.0, ids[0], -0.2)
                row = stream.observe(
                    zip(ids, chunks, [stats] + [None] * (len(ids) - 1), strict=True),
                    len(ids),
                    VOCAB,
                    mlx_tokenizer=tokenizer,
                )
                tokenizer.decode.assert_called_once_with(
                    ids[:-1] if ids[-1] == EOS else ids, skip_special_tokens=False
                )
                self.assertEqual(stream.editor_chunks(row), expected)
                self.assertEqual(stream.response(row, "")["raw"], "".join(expected))
                self.assertEqual(row["chunks"], chunks)
                self.assertEqual(row["raw"], "".join(chunks))
                self.assertEqual(
                    row["decoder_status"],
                    "matched" if chunks == expected else "leading_space_restored",
                )

    def test_mlx_space_suppression_is_distinct_from_immediate_eos(self):
        tokenizer = Mock()
        tokenizer.decode.side_effect = [" ", ""]
        rows = {
            "space": stream.observe(
                [(220, "", (-3.0, 220, -0.2)), (EOS, "", None)],
                24, VOCAB, mlx_tokenizer=tokenizer,
            ),
            "stop": stream.observe(
                [(EOS, "", (-0.2, 220, -3.0))], 24, VOCAB, mlx_tokenizer=tokenizer
            ),
        }
        cases = {key: ({"language": "markdown"}, key) for key in rows}
        suppressed = [{"key": key, "visible": ""} for key in rows]
        with patch.object(stream, "editor", return_value=suppressed) as editor:
            results = stream.replay(None, cases, rows, VOCAB, stream.MLX_DECODER)
        jobs = editor.call_args.args[1]
        self.assertEqual([job["chunks"] for job in jobs], [["", " "], [""]])
        self.assertEqual(results["space"]["first_token_id"], 220)
        self.assertEqual(results["space"]["raw"], " ")
        self.assertEqual(results["stop"]["first_token_id"], EOS)
        self.assertEqual(results["stop"]["raw"], "")

    def test_mlx_evidence_requires_matching_policy(self):
        row = answer() | {"full_decode": " x", "decoder_status": "leading_space_restored"}
        stream.validate(row, 24, VOCAB, stream.MLX_DECODER)
        with self.assertRaisesRegex(ValueError, "Unexpected decoder"):
            stream.validate(row, 24, VOCAB)
        for invalid in (
            answer(),
            row | {"full_decode": "  x"},
            row | {"decoder_status": "matched"},
        ):
            with self.assertRaisesRegex(ValueError, "decoder evidence"):
                stream.validate(invalid, 24, VOCAB, stream.MLX_DECODER)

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

    @contextlib.contextmanager
    def capture_fixture(self, backend):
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
        info = {
            "size": "7b",
            "files": {},
            "versions": {"synthetic": "1"},
            "backend": backend,
        }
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
            if backend == "mlx-q8":
                capture.extend(["--mlx-base", tmp])

            def replay_args(path):
                return [
                    "replay", *common, "--trace", path, "--trace-sha256", file_hash(path)
                ]

            yield invoke, folder, capture, replay_args, runner, mlx, tok, pin

    def test_pinned_round_trip_and_scoring(self):
        with self.capture_fixture("torch-cpu-bf16") as fixture:
            invoke, folder, capture, replay_args, runner, mlx, _, pin = fixture
            trace, output = folder / "trace.json", folder / "step.json"
            plan = json.loads(invoke(*capture))["plan_sha256"]
            with self.assertRaisesRegex(ValueError, "Plan changed"):
                invoke(*capture, "--execute", "--expected", "bad", "--output", trace)
            runner.assert_not_called()
            runner.return_value = lambda ids, limit: iter([(EOS, "", (-0.2, 3, -3.0))])
            receipt = json.loads(
                invoke(*capture, "--execute", "--expected", plan, "--output", trace)
            )
            mlx.assert_not_called()
            self.assertEqual(file_hash(trace), receipt["trace_sha256"])
            replay = replay_args(trace)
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

    def test_mlx_round_trip_and_mismatch_quarantine(self):
        with self.capture_fixture("mlx-q8") as fixture:
            invoke, folder, capture, replay_args, runner, mlx, tok, _ = fixture
            preflight = json.loads(invoke(*capture))
            policy = preflight["plan"]["shared"]["policy"]
            self.assertEqual(policy["decoder"], stream.MLX_DECODER)
            capture.extend(["--execute", "--expected", preflight["plan_sha256"]])
            mlx.return_value = lambda ids, limit: iter(
                [(856, "x", (-3.0, 856, -0.2)), (EOS, "", None)]
            )
            tok.decode.return_value = " x"
            trace = folder / "mlx.json"
            receipt = json.loads(invoke(*capture, "--output", trace))
            self.assertEqual(receipt["decoder_counts"], {"leading_space_restored": 12})
            runner.assert_not_called()
            replay = replay_args(trace)
            tok.decode.side_effect = AssertionError("No decoding during offline replay")
            result = folder / "mlx-score.json"
            self.assertEqual(
                json.loads(invoke(*replay, "--output", result))["decoder_counts"],
                receipt["decoder_counts"],
            )
            for reply in json.loads(result.read_bytes())["responses"].values():
                self.assertEqual((reply["raw"], reply["visible"]), (" x", " x"))

            tok.decode.side_effect = None
            tok.decode.return_value = "\tx"
            diagnostic = folder / "mismatch.json"
            with self.assertRaisesRegex(ValueError, "MLX decoder mismatch"):
                invoke(*capture, "--output", diagnostic)
            rows = json.loads(diagnostic.read_bytes())["observations"].values()
            for row in rows:
                self.assertEqual(row["decoder_status"], "mismatch")
                self.assertEqual(row["chunks"], ["x", ""])
                self.assertNotIn("visible", row)
            replay = replay_args(diagnostic)
            with self.assertRaisesRegex(ValueError, "MLX decoder mismatch"):
                invoke(*replay, "--output", folder / "invalid.json")
            self.assertFalse((folder / "invalid.json").exists())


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
