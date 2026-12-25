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

    def test_documented_entry_points(self):
        # Check literal paths and commands without executing examples or downloading anything.
        makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
        targets = {name for line in makefile.splitlines()
                   if re.match(r"^[a-z][a-z0-9 -]*:", line)
                   for name in line.split(":", 1)[0].split()}
        for doc in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")]:
            text = doc.read_text(encoding="utf-8")
            for command in re.findall(r"(?:^|`)make ((?:[a-z][a-z0-9-]*\b *)+)", text, re.M):
                for target in command.split():
                    self.assertIn(target, targets, f"{doc}: unknown make target {target}")
            for path in re.findall(r"(?<![\w/])scripts/[\w./-]+\.py\b", text):
                self.assertTrue((ROOT / path).is_file(), f"{doc}: missing script {path}")
            for name in re.findall(r"-m (scripts(?:\.\w+)+)", text):
                module = ROOT.joinpath(*name.split("."))
                self.assertTrue(module.with_suffix(".py").is_file() or (module / "__main__.py").is_file(),
                                f"{doc}: missing module entry point {name}")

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


class ScratchDocsTests(unittest.TestCase):
    root = ROOT / "docs/research/go/scratch"

    def setUp(self):
        rows = records(self.root / "checkpoints.csv")
        self.points = {(r["model"], int(r["step"])): r for r in rows}
        self.assertEqual(len(self.points), len(rows))
        checkpoints = {
            **dict.fromkeys(("Go50-060", "Go50-080", "Go100-060", "Go100-075", "Go250-060"),
                            (8192, 16384, 24576, 27776, 30720, 33792)),
            **dict.fromkeys(("Go100-A", "Go100-B", "Go100-C", "Go100-R3", "Go250-Calls"),
                            (30720, 33792)),
            **dict.fromkeys(("Studio-Control", "Studio-Calls", "Studio-Combined",
                             "Studio-Drift", "Studio-HalfCalls"), (33792,)),
        }
        self.assertEqual(set(self.points), {(m, s) for m, steps in checkpoints.items() for s in steps})
        self.guide = (self.root / "README.md").read_text(encoding="utf-8")

    def test_size_comparison(self):
        for r in self.points.values():
            complete = int(r["main.complete"])
            self.assertEqual(complete, int(r["Natural.complete"]) + int(r["guard.complete"]))
            gap, quiet = int(r["main.gap"]), int(r["main.quiet"])
            self.assertTrue(0 <= complete <= min(gap, quiet) <= max(gap, quiet) <= 1536)
            self.assertGreaterEqual(complete, gap + quiet - 1536)
            self.assertTrue(0 <= int(r["external.complete"]) - int(r["external.clean"]) <= 33)
        sizes = ("Go50", "Go100", "Go250")
        for step in (8192, 16384, 24576, 27776, 30720, 33792):
            counts = [self.points[size + "-060", step]["main.complete"] for size in sizes]
            self.assertIn(f"| {step:,} | " + " | ".join(counts) + " |", self.guide)
        for size in sizes:
            r = self.points[size + "-060", 33792]
            metrics = ("main.complete", "main.gap", "main.quiet", "transfer.complete", "external.complete")
            row = " | ".join(f"{int(r[k]):,}" for k in metrics)
            self.assertIn(f"| {size} at 0.00060 | {row} | {float(r['p95_ms']):.2f} |", self.guide)

    def test_scratch_figure(self):
        import xml.etree.ElementTree as ET

        chart = ET.parse(self.root.parents[1] / "figures/go-scratch.svg")
        labels = {t.text for t in chart.iter("{http://www.w3.org/2000/svg}text")}
        rows = records(self.root / "effects.csv")
        self.assertCountEqual(
            [(r["reference"], r["candidate"]) for r in rows],
            [("Go50-060", "Go100-060"), ("Go100-060", "Go250-060"), ("Go100-060", "Go100-075"),
             ("Go250-060", "Go250-Calls"), ("Studio-Control", "Studio-Calls")],
        )
        for r in rows:
            candidate = self.points[r["candidate"], 33792]
            reference = self.points[r["reference"], 33792]
            net = int(candidate["main.complete"]) - int(reference["main.complete"])
            self.assertEqual(net, int(r["net"]))
            change = 100 * net / 1536
            self.assertAlmostEqual(change, float(r["pp"]), places=2)
            lo, hi = float(r["lo"]), float(r["hi"])
            self.assertTrue(lo <= change <= hi)
            self.assertIn(r["label"], labels)
            expected = f"{change:+.2f}  [{lo:+.2f}, {hi:+.2f}]"
            self.assertIn(expected.replace("-", "−"), labels)

    def test_screens(self):
        rows = records(self.root / "calibration.csv")
        rates = ("0.00030", "0.00045", "0.00060", "0.00075", "0.00080", "0.00100")
        results = {(r["model"], int(r["step"]), r["peak"]): r["complete"] for r in rows}
        self.assertEqual(len(rows), len(results))
        self.assertEqual(len(results), 22)
        for model, name, step in (("Go50", "R6", 4608), ("Go100", "R1", 2816), ("Go250", "R1", 2816)):
            cells = [results.get((model, step, rate), "—") for rate in rates]
            for rate, cell in zip(rates, cells):
                self.assertEqual((model, step - 512, rate) in results, cell != "—")
            self.assertIn(f"| {model} {name} | {step:,} | " + " | ".join(cells) + " |", self.guide)

    def test_calls(self):
        text = (self.root / "calls.md").read_text(encoding="utf-8")
        rows = records(self.root / "contrasts.csv")
        self.assertCountEqual([r["model"] for r in rows],
                              [m for m, step in self.points if step == 33792 and not m.startswith("Go50-")])
        contrasts = {r["model"]: r for r in rows}
        for r in contrasts.values():
            self.assertEqual(int(r["binding.four"]),
                             int(r["binding.direct.four"]) + int(r["binding.method.four"]))
        for key, label in [("Go100-060", "R1"), ("Go100-A", "R2-A"), ("Go100-B", "R2-B Calls"),
                           ("Go100-C", "R2-C"), ("Go100-R3", "R3")]:
            r = self.points[key, 33792] | contrasts[key]
            fields = ("main.complete", "natural.pair", "probe.empty", "binding.four", "pooled_long.complete")
            self.assertIn(f"| {label} | " + " | ".join(r[k] for k in fields) + " |", text)
        labels = {"R1": "R1", "Go250-Calls": "CUDA Calls", "Studio-Control": "Studio control",
                  "Studio-Calls": "Studio Calls", "Studio-Combined": "Studio Combined",
                  "Studio-Drift": "R1 + Studio control average",
                  "Studio-HalfCalls": "R1 + Studio Calls average"}
        checks = records(self.root / "robustness.csv")
        self.assertCountEqual([r["model"] for r in checks], list(labels))
        for check in checks:
            tag = check["model"]
            model = "Go250-060" if tag == "R1" else tag
            r = self.points[model, 33792] | contrasts[model]
            self.assertEqual(r["natural.pair"], check["pair"])
            pair, six, both = (int(check[k]) for k in ("pair", "six_controls", "both"))
            self.assertTrue(0 <= pair <= 128 and 0 <= six <= 128)
            self.assertTrue(max(0, pair + six - 128) <= both <= min(pair, six))
            self.assertLessEqual(six, int(r["natural.format"]))
            fields = ("main.complete", "transfer.complete", "external.complete",
                      "natural.pair", "probe.empty", "probe.trailing")
            self.assertIn(f"| {labels[tag]} | " + " | ".join(r[k] for k in fields) + " |", text)

    def test_go50_pilots_and_finishes(self):
        pilots = records(self.root / "pilot.csv")
        self.assertEqual(len(pilots), 28)
        self.assertEqual(len({r["study"] for r in pilots}), 28)
        for r in pilots:
            self.assertTrue(0 <= int(r["ordinary"]) <= 255)
            self.assertTrue(0 <= int(r["switched"]) <= 256)
        results = records(self.root / "finishes.csv")
        self.assertCountEqual([r["arm"] for r in results],
                              ["FT2Quiet", "Cont", "Fresh", "More", "Wide", "Focus", "Less", "FLess", "FWide"])
        ft2, = [int(r["complete"]) for r in results if r["arm"] == "FT2Quiet"]
        for r in results:
            self.assertEqual(int(r["complete"]) - ft2, int(r["wins_vs_ft2"]) - int(r["losses_vs_ft2"]))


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
