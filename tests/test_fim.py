import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fim
from prepare import PREFIX, MIDDLE, SUFFIX, as_json


def row(repo, text, target="λ", suffix="🐍"):
    pair = dict(
        prompt=PREFIX + text + "\n" + SUFFIX + suffix + "\n" + MIDDLE,
        completion="  " + target,
    )
    uid = fim.sha(("openinline/fim/1/" + fim.sha(as_json(pair).encode())).encode())
    return dict(
        id=uid,
        prefix=text + "\n  ",
        insertion=target,
        suffix=suffix,
        credit_id="b" * 64,
        language="rust",
        repository=repo,
        source_url="https://example.org/",
        publisher="",
        license="MIT",
        origin="github",
        task="line",
    )


class PublicFIM(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.folder = Path(td.name)
        direct = self.folder / "data/direct"
        direct.mkdir(parents=True)
        self.sample = row("org/project", "hello")
        pl.DataFrame([self.sample]).write_parquet(direct / "rust.parquet")
        paths = [
            "data/direct/rust.parquet",
            "NOTICE.md",
            "data/direct/go.parquet",
            "data/stack-v3/java.parquet",
        ]
        for key in paths[1:]:
            path = self.folder / key
            path.parent.mkdir(exist_ok=True)
            path.write_text("fixture")
        manifest = self.folder / "SHA256SUMS"
        manifest.write_text(
            "".join(f"{fim.file_hash(self.folder/key)}  {key}\n" for key in paths)
        )
        pin = patch.object(fim, "MANIFEST", fim.file_hash(manifest))
        pin.start()
        self.addCleanup(pin.stop)

    def test_configs(self):
        with patch.object(fim, "fetch") as fetch:
            fim.acquire(self.folder, "rust")
            self.assertEqual(
                set(fetch.call_args.args[2]), {"NOTICE.md", "data/direct/rust.parquet"}
            )
            self.assertEqual(
                fetch.call_args.args[0]["revision"], fim.RELEASE["revision"]
            )
        self.assertEqual(len(fim.paths(self.folder, "default")), 3)
        self.assertEqual(len(fim.paths(self.folder, "all")), 4)
        self.assertEqual(len(fim.paths(self.folder, "stack-v3")), 2)
        (self.folder / "SHA256SUMS").write_text("changed")
        with self.assertRaises(ValueError):
            fim.paths(self.folder, "rust")

    def test_roundtrip_and_tampering(self):
        out = self.folder / "out"
        pin = fim.prepare(self.folder, "rust", out)
        self.assertEqual(pin, fim.prepare(self.folder, "rust", out, verify=True))
        pair = json.loads((out / "train.jsonl").read_text())
        self.assertEqual(pair["completion"], "  λ")
        self.assertEqual(set(pair), {"prompt", "completion"})
        self.assertEqual(
            json.loads((out / "provenance.jsonl").read_text())["id"], self.sample["id"]
        )
        with self.assertRaises(ValueError):
            fim.prepare(self.folder, "rust", out)
        (out / "train.jsonl").write_text("changed")
        with self.assertRaises(ValueError):
            fim.prepare(self.folder, "rust", out, verify=True)
        (self.folder / "NOTICE.md").write_text("changed")
        with self.assertRaises(ValueError):
            fim.prepare(self.folder, "rust", self.folder / "new")
        self.assertFalse((self.folder / "new").exists())

    def test_grouping_and_pins(self):
        samples = [
            row(f"org{i}/{t}", f"{i}-{t}") for i in range(50) for t in ["a", "b"]
        ]
        self.folder = self.folder / "study"
        self.folder.mkdir()
        pin = fim.write_rows(samples, self.folder, "rust", True)
        self.assertEqual(
            fim.check_import(self.folder, pin, "rust"),
            fim.file_hash(self.folder / "study.json"),
        )
        owners = {}
        for rec in map(
            json.loads, (self.folder / "provenance.jsonl").read_text().splitlines()
        ):
            self.assertEqual(
                owners.setdefault(fim.owner(rec), rec["split"]), rec["split"]
            )
        self.assertEqual(set(owners.values()), {"train", "validation"})
        with self.assertRaises(ValueError):
            fim.check_import(self.folder, pin, "python")
        (self.folder / "provenance.jsonl").write_text("changed")
        with self.assertRaises(ValueError):
            fim.check_import(self.folder, pin, "rust")

    def test_bad_id_and_overlap(self):
        with self.assertRaises(ValueError):
            fim.convert(self.sample | {"insertion": "changed"})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            fim.write_rows(
                [self.sample, row("other/repo", "hello", "new")],
                self.folder,
                "rust",
                False,
            )
