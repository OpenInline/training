"""Offline checks for documentation, release pins and published comparisons."""

import csv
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


def records(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class ReleaseDocsTests(unittest.TestCase):
    def test_versioned_downloads(self):
        models = ROOT / "docs/models"
        pins = {}
        names = {}
        for row in records(models / "adapters.csv"):
            key = (row["language"].lower(), row["size"], row["version"])
            self.assertEqual(names.setdefault(key[0], row["language"]), row["language"])
            self.assertNotIn(key, pins)
            self.assertRegex(row["adapter_sha256"], r"^[0-9a-f]{64}$")
            pins[key] = row["adapter_sha256"]

        pages = list(models.glob("*/v*.md"))
        self.assertTrue(pages)
        for page in pages:
            with self.subTest(page=page.name):
                text = page.read_text(encoding="utf-8")
                version = re.sub(r"-(1\.5b|7b)$", "", page.stem)
                language = page.parent.name
                sizes = [
                    size
                    for lang, size, tag in pins
                    if lang == language
                    and tag == version
                    and (version == page.stem or page.stem.endswith("-" + size.lower()))
                ]
                self.assertTrue(sizes)
                for size in sizes:
                    stem = f"OpenInline/Qwen2.5-Coder-{size}-{names[language]}-FIM"
                    for build in ("LoRA", "BF16", "MLX-8bit", "MLX-4bit", "GGUF"):
                        url = f"https://huggingface.co/{stem}-{build}/tree/{version}"
                        self.assertIn(f"]({url})", text)
                    digest = pins[language, size, version]
                    if len(sizes) == 1:
                        self.assertIn(digest, text)
                    else:
                        lines = [line for line in text.splitlines() if digest in line]
                        self.assertEqual(len(lines), 1)
                        self.assertIn(size, lines[0].split("|")[1])
                self.assertIn(f"--revision {version} ", text)
                self.assertIn("shasum -a 256 -c SHA256SUMS", text)

    def test_java_score_components(self):
        components = {
            "functional": (160, 35), "natural": (512, 25),
            "prefix": (432, 7.5), "suffix": (432, 7.5),
            "partial_edit": (96, 7.5), "suffix_edit": (96, 7.5),
            "missing_stop": (432, 5), "intact_stop": (96, 5),
        }
        rows = records(ROOT / "docs/research/figures/java-evidence.csv")
        expected = {(s, v) for s in ("1.5B", "7B") for v in ("v0.1.0", "v0.2.0")}
        self.assertCountEqual(((r["size"], r["version"]) for r in rows), expected)
        for row in rows:
            with self.subTest(size=row["size"], version=row["version"]):
                score = 0
                for field, (total, weight) in components.items():
                    count = int(row[field])
                    self.assertTrue(0 <= count <= total)
                    score += weight * count / total
                self.assertEqual(f"{score:.2f}", row["oqs"])

    def test_go_paired_comparison(self):
        research = ROOT / "docs/research"
        guide = (research / "go/ordinary-practice.md").read_text(encoding="utf-8")
        rows = records(research / "figures/go-practice.csv")
        self.assertCountEqual(
            ((r["size"], r["seed"]) for r in rows),
            [("1.5B", "1702"), ("1.5B", "702"), ("7B", "702")],
        )
        for row in rows:
            with self.subTest(size=row["size"], seed=row["seed"]):
                change = float(row["change"])
                self.assertLessEqual(float(row["lower"]), change)
                self.assertGreaterEqual(float(row["upper"]), change)
                interval = f"{change:+.2f} [{row['lower']}, {row['upper']}]"
                expected = (
                    f"| {row['size']} · {row['seed']} | {row['reference']} | "
                    f"{row['candidate']} | {interval.replace('-', '−')} |"
                )
                self.assertIn(expected, guide)

    def test_markdown_schedule_comparison(self):
        research = ROOT / "docs/research"
        source = (research / "markdown/practice-and-rehearsal.md").read_text(encoding="utf-8")
        lesson = (research / "lessons.md").read_text(encoding="utf-8")
        for label, summary in [
            ("7B regular Y", "Regular training"),
            ("7B practice then regular X", "Practice, then regular training"),
            ("7B practice then regular with rehearsal Z", "Practice, then regular training with rehearsal"),
        ]:
            with self.subTest(schedule=label):
                line, = [s for s in source.splitlines() if s.startswith(f"| {label} |")]
                _, exact, offers, guesses, _, useful = map(str.strip, line.strip("|").split("|"))
                self.assertIn(f"| {summary} | {exact} | {offers} | {guesses} | {useful} |", lesson)
