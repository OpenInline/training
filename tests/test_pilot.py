"""Fast tests with synthetic source and no network access."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import MANIFESTS, sha, table, verify_manifests
from download import fetch
from license_screen import file_risk, repository_risk
from prepare import MIX, PREFIX, SUFFIX, MIDDLE, render, validate_source
from verify import verify
from collections import Counter


class PilotTests(unittest.TestCase):
    def test_pins_and_selection(self):
        verify_manifests()
        gaps = table(MANIFESTS / "pilot-6000.tsv")
        self.assertEqual(Counter(r["kind"] for r in gaps), MIX)
        self.assertEqual(len(set(r["prompt_sha256"] for r in gaps)), 6000)
        self.assertEqual(len(set(r["pair_id"] for r in gaps)), 5393)

    def test_indent_and_short_suffix(self):
        text = "func f() {\n\treturn\n}"
        prompt, target = render(text, text.index("return"), 6)
        self.assertEqual(prompt, PREFIX + "func f() {\n" + SUFFIX + "\n}\n" + MIDDLE)
        self.assertEqual(target, "\treturn")

    def test_utf16_boundary_and_empty_suffix(self):
        text = "🚀" + "a"*3071 + "b"
        prompt, target = render(text, len(text)-1, 1)
        self.assertEqual(prompt, PREFIX + "a"*3071 + SUFFIX + MIDDLE)
        self.assertEqual(target, "b")

    def test_partial_line_window(self):
        before = "x"*5000 + "\n\treturn "
        prompt, _ = render(before + "v" + "b"*1024, len(before), 1)
        self.assertEqual(prompt, PREFIX + before[-3072:] + SUFFIX + "b"*1024 + MIDDLE)

    def test_bad_offsets(self):
        for offset, length in [(-1, 2), (0, 0), (2, 2)]:
            with self.assertRaises(ValueError):
                render("abc", offset, length)

    def test_license_exclusions(self):
        self.assertIsNone(file_risk("demo.go", "// SPDX-License-Identifier: MIT", "mit"))
        for text in ["// SPDX-License-Identifier: MPL-2.0", "// GNU Lesser General Public License",
                     "// Non-commercial use", "// SPDX-License-Identifier: MIT AND GPL-3.0",
                     "// Licensed under the Apache License", "// Adapted from another project"]:
            with self.subTest(text=text):
                self.assertTrue(file_risk("demo.go", text, "mit"))
        self.assertTrue(repository_risk(None, [], "mit"))
        self.assertTrue(repository_risk(dict(status="success", split="train",
                        declared_license="mit", license_validation="text_signature_match"), [], "mit"))

    def test_holdout_protection(self):
        row = dict(repository="Org/Code", commit="123", license="mit",
                   near_cluster_id="42", fixed_content_sha256="hash")
        for field, value in [("repo", sha(b"org/code")), ("file", "hash"), ("cluster", sha(b"42"))]:
            held = {"repo": set(), "file": set(), "cluster": set()}
            held[field].add(value)
            with self.assertRaisesRegex(ValueError, "Reserved"):
                validate_source(row, held, {}, {})

    def test_bad_download_does_not_replace_previous_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, dest = Path(tmp)/"source", Path(tmp)/"dest"
            source.write_bytes(b"corrupt")
            dest.write_bytes(b"previous")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                fetch(dest, source.as_uri(), sha(b"new"))
            self.assertEqual(dest.read_bytes(), b"previous")
            source.write_bytes(b"new")
            fetch(dest, source.as_uri(), sha(b"new"))
            self.assertEqual(dest.read_bytes(), b"new")

    def test_never_repair_tampered_output_during_verify(self):
        with tempfile.TemporaryDirectory() as tmp, patch("verify.PILOT", Path(tmp)):
            file = Path(tmp) / "train.jsonl"
            file.write_text(json.dumps({"completion": "altered"}))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                verify()
            self.assertEqual(json.loads(file.read_text())["completion"], "altered")
