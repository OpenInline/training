"""Offline checks for the repository's inline Markdown links and pipe tables."""

import re
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def prose(path):
    """Ignore examples, including literal table rows inside a fenced block."""
    fence = None
    lines = path.read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, 1):
        stripped = line.lstrip()
        if fence:
            if stripped.startswith(fence) and not stripped.rstrip().strip(fence[0]):
                fence = None
            continue
        opening = re.match(r"`{3,}|~{3,}", stripped)
        if opening:
            fence = opening[0]
            continue
        yield number, line.strip()
    if fence:
        raise ValueError(f"{path}: unclosed code fence")


def anchors(path):
    seen = set()
    for _, line in prose(path):
        heading = re.match(r"#{1,6}\s+(.+)", line)
        if heading:
            base = re.sub(r"[^\w -]", "", heading[1].lower()).replace(" ", "-")
            slug = base
            index = 0
            while slug in seen:
                index += 1
                slug = f"{base}-{index}"
            seen.add(slug)
    return seen


def problems(root, path):
    columns = None
    for number, line in prose(path):
        where = f"{path.relative_to(root)}:{number}"
        for ref in re.findall(r"\]\(([^)\s]+)\)", line):
            url = urlsplit(ref)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            if not target.is_relative_to(root) or not target.exists():
                yield f"{where}: missing local target {ref}"
            elif (
                url.fragment
                and target.suffix == ".md"
                and unquote(url.fragment) not in anchors(target)
            ):
                yield f"{where}: missing heading {ref}"

        if not line.startswith("|"):
            columns = None
            continue
        cells = re.split(r"(?<!\\)\|", line[1:].removesuffix("|"))
        if columns is None:
            columns = len(cells)
        elif len(cells) != columns:
            yield f"{where}: expected {columns} table cells, got {len(cells)}"


class DocumentationTests(unittest.TestCase):
    def test_repository_docs(self):
        files = [
            *ROOT.glob("*.md"),
            ROOT / "benchmarks/README.md",
            *(ROOT / "docs").rglob("*.md"),
        ]
        errors = [message for path in files for message in problems(ROOT, path)]
        self.assertFalse(errors, "\n".join(errors))

    def test_broken_references_and_tables(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            doc = root / "example.md"
            doc.write_text(
                "# Results\n[OK](#results) [bad](#removed) ![figure](lost.svg)\n"
                "| Type | Value |\n|---|---|\n| a | b\\|c |\n| x | y | z |\n\n"
                "```sh\n[example](ignored.md)\n| x |\n| x | y |\n```\n",
                encoding="utf-8",
            )
            errors = list(problems(root, doc))
            self.assertEqual(len(errors), 3)
            self.assertIn("missing heading", errors[0])
            self.assertIn("missing local target", errors[1])
            self.assertIn("table cells", errors[2])
