"""Exercise CLI selection, integrity checks and local reuse without Hub access."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import ROOT, data_dir, model_files, sha, sources, verify_manifests, verify_model
from download import download_data, download_model, fetch


class DownloadTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dataset = sources()["fix"]
        self.qwen = sources()["qwen"]
        self.specs = {"qwen": {**self.qwen,
                                "files": {"tokenizer.json": sha(b"tok"), "LICENSE": sha(b"lic")},
                                "model_files": {"model.safetensors": sha(b"weights")}}}
        self.enterContext(patch("download.hf_cli", return_value="hf"))
        self.run_hf = self.enterContext(patch("download.subprocess.run"))

    def test_source_manifests_without_downloads(self):
        verify_manifests()

    def test_data_root_requires_a_nonempty_override(self):
        with patch.dict(os.environ):
            os.environ.pop("OPENINLINE_DATA", None)
            self.assertEqual(data_dir(), (ROOT / "data").resolve())
            target = self.root / "custom data"
            os.environ["OPENINLINE_DATA"] = str(target)
            self.assertEqual(data_dir(), target.resolve())
            for blank in ("", "  "):
                os.environ["OPENINLINE_DATA"] = blank
                with self.assertRaisesRegex(ValueError, "OPENINLINE_DATA is empty"):
                    data_dir()

    def test_cli_arguments_and_cached_data(self):
        dest = self.root / "data directory"
        name = "examples/split=train/data_0.parquet"
        files = {name: sha(b"parquet"), "README.md": sha(b"card")}
        dest.mkdir()
        (dest / "README.md").write_bytes(b"card")

        def cli(args, check):
            self.assertTrue(check)
            self.assertEqual(args[:-1], ["hf", "download", "sumpterc/go-fix-sft", name,
                                         "--repo-type", "dataset", "--revision",
                                         self.dataset["revision"], "--local-dir"])
            path = Path(args[-1]) / name
            path.parent.mkdir(parents=True)
            path.write_bytes(b"parquet")

        self.run_hf.side_effect = cli
        fetch(self.dataset, dest, files)
        fetch(self.dataset, dest, files)
        self.run_hf.assert_called_once()
        self.assertEqual((dest / name).read_bytes(), b"parquet")

    def test_failed_check_preserves_previous_files(self):
        (self.root / "one").write_bytes(b"previous")

        def cli(args, check):
            (Path(args[-1]) / "one").write_bytes(b"new")
            (Path(args[-1]) / "two").write_bytes(b"corrupt")

        self.run_hf.side_effect = cli
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            fetch(self.dataset, self.root, {"one": sha(b"new"), "two": sha(b"good")})
        self.assertEqual((self.root / "one").read_bytes(), b"previous")
        self.assertFalse((self.root / "two").exists())

    def test_cli_error_preserves_cache(self):
        self.run_hf.side_effect = subprocess.CalledProcessError(1, ["hf"])
        with self.assertRaises(subprocess.CalledProcessError):
            fetch(self.dataset, self.root, {"missing": sha(b"expected")})
        self.assertEqual(list(self.root.iterdir()), [])

    def test_data_only_never_requests_weights(self):
        with patch("download.fetch") as call, patch("download.verify_sources"):
            download_data()
        self.assertEqual(len(call.call_args_list), 2)
        files = call.call_args_list[1].args[2]
        self.assertEqual(set(files), {"tokenizer.json", "LICENSE"})
        self.assertIn("model.safetensors", model_files(self.qwen))

    def test_pilot_can_reuse_tokenizer_and_license_offline(self):
        folder = self.root / "snapshot"
        folder.mkdir()
        (folder / "tokenizer.json").write_bytes(b"tok")
        (folder / "LICENSE").write_bytes(b"lic")
        cache = self.root / "sources"
        with patch.dict(os.environ, OPENINLINE_MODEL=str(folder)), \
             patch("download.SOURCES", cache), patch("common.SOURCES", cache), \
             patch("download.sources", return_value=self.specs), \
             patch("common.sources", return_value=self.specs):
            download_data()
        self.assertEqual((cache / "qwen" / "tokenizer.json").read_bytes(), b"tok")
        self.assertEqual((cache / "qwen" / "LICENSE").read_bytes(), b"lic")
        self.run_hf.assert_not_called()

    def test_managed_model_reuses_pilot_tokenizer_and_repairs_weights(self):
        cache = self.root / "sources" / "qwen"
        cache.mkdir(parents=True)
        (cache / "tokenizer.json").write_bytes(b"tok")
        (cache / "LICENSE").write_bytes(b"lic")
        dest = self.root / "models" / "Qwen2.5-Coder-1.5B"
        dest.mkdir(parents=True)
        (dest / "model.safetensors").write_bytes(b"bad")

        def cli(args, check):
            self.assertEqual(args[:-1], ["hf", "download", self.qwen["repo_id"],
                                         "model.safetensors", "--repo-type", "model",
                                         "--revision", self.qwen["revision"], "--local-dir"])
            (Path(args[-1]) / "model.safetensors").write_bytes(b"weights")

        self.run_hf.side_effect = cli
        with patch.dict(os.environ, {}, clear=True), patch("common.ROOT", self.root), \
             patch("download.SOURCES", cache.parent), patch("download.sources", return_value=self.specs), \
             patch("common.sources", return_value=self.specs):
            download_model()
            download_model()
            verify_model()
        self.run_hf.assert_called_once()
        self.assertEqual((dest / "model.safetensors").read_bytes(), b"weights")

    def test_existing_model_is_read_only_and_fails_closed(self):
        folder = self.root / "existing model"
        with patch.dict(os.environ, OPENINLINE_MODEL=str(folder)), \
             patch("common.sources", return_value=self.specs):
            with self.assertRaisesRegex(ValueError, "Missing model directory"):
                download_model()
            self.assertFalse(folder.exists())
            folder.mkdir()
            (folder / "tokenizer.json").write_bytes(b"tok")
            (folder / "LICENSE").write_bytes(b"lic")
            with self.assertRaisesRegex(ValueError, "Missing .*model.safetensors"):
                download_model()
            weights = folder / "model.safetensors"
            weights.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                download_model()
            self.assertEqual(weights.read_bytes(), b"wrong")
            weights.write_bytes(b"weights")
            download_model()
            verify_model()
        self.run_hf.assert_not_called()

    def test_sharded_snapshot_rejects_loose_weights_without_mutation(self):
        folder = self.root / "snapshot"
        folder.mkdir()
        (folder / ".cache").mkdir()
        (folder / "README.md").write_text("model card")
        blob = self.root / "blob"
        blob.write_bytes(b"verified")
        names = ["model.safetensors.index.json"] + [
            f"model-{i:05d}-of-00004.safetensors" for i in range(1, 5)
        ]
        for name in names:
            (folder / name).symlink_to(blob)
        spec = {"repo_id": "fixture/7B", "files": dict.fromkeys(names, sha(b"verified"))}
        with (
            patch.dict(os.environ, OPENINLINE_MODEL=str(folder)),
            patch("common.model_spec", return_value=spec),
        ):
            verify_model("7b")
            loose = folder / "model.safetensors"
            loose.write_bytes(b"unverified")
            with self.assertRaisesRegex(ValueError, "Unexpected .*model.safetensors"):
                download_model("7b")
            self.assertEqual(loose.read_bytes(), b"unverified")
        self.run_hf.assert_not_called()

    def test_conflicts_stop_managed_repair_before_download(self):
        folder = self.root / "models" / self.qwen["repo_id"].split("/")[-1]
        folder.mkdir(parents=True)
        with patch.dict(os.environ, {}, clear=True), patch("common.ROOT", self.root):
            for name in (
                "extra.safetensors", "model.safetensors.index.json",
                "Adapter_Config.json", "adapter_config.json", "pytorch_model.bin",
                "adapter_model.bin", "adapter_model.safetensors",
            ):
                with self.subTest(name=name):
                    conflict = folder / name
                    conflict.write_bytes(b"keep")
                    with self.assertRaisesRegex(ValueError, "Unexpected base model files") as err:
                        download_model()
                    self.assertIn(name, str(err.exception))
                    self.assertEqual(list(folder.iterdir()), [conflict])
                    self.assertEqual(conflict.read_bytes(), b"keep")
                    conflict.unlink()
        self.run_hf.assert_not_called()

    def test_empty_override_does_not_trigger_a_download(self):
        with patch.dict(os.environ, OPENINLINE_MODEL=""):
            with self.assertRaisesRegex(ValueError, "OPENINLINE_MODEL is empty"):
                download_model()
        self.run_hf.assert_not_called()
