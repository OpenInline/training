"""Rebuild frozen Markdown rows from pinned text spans and deterministic recipes."""

import json
import re
from collections import Counter

from common import MANIFESTS, SOURCES, check, checked, sha, table
from license_screen import REVIEW, TERMS, file_risk
from prepare import as_json, render

from . import diagnostics, natural, transforms, writing
from .policy import measures


def articles(licenses):
    docs = {}
    approved = {}
    sources = json.loads((MANIFESTS / "articles.json").read_text())
    for blob, r in sorted(
        sources.items(), key=lambda entry: not entry[1]["path"].startswith("LICENSE")
    ):
        path = SOURCES / "articles" / blob
        checked(path, r["sha256"])
        text = path.read_bytes().decode().replace("\r\n", "\n")
        repo = r["repo"]
        lic = {
            "rust-lang/compiler-team": "mit",
            "golang/proposal": "bsd-3-clause",
            "kubernetes/community": "apache-2.0",
        }[repo]
        if r["path"].startswith("LICENSE"):
            marker, pins = TERMS[lic]
            body = " ".join(text.lower().split())
            terms = body[body.index(marker) :].split("end of terms and conditions")[0]
            check(
                sha(re.sub("[^a-z0-9]", "", terms).encode()) in pins
                and not REVIEW.search(text),
                "Unrecognized license",
            )
            approved[repo] = r["rev"]
            licenses.write(
                f"\n--- {repo} @ {r['rev']} / {r['path']} ---\n".encode()
                + path.read_bytes()
                + b"\n"
            )
        else:
            check(
                approved.get(repo) == r["rev"] and not file_risk(r["path"], text, lic),
                "Article license mismatch",
            )
            docs[blob] = text
    return docs


def modules(licenses):
    index = {}
    for spec in json.loads((MANIFESTS / "modules.json").read_text()):
        docs, legal = natural.check_archive(spec)
        for name, body in sorted(legal.items()):
            licenses.write(
                f"\n--- {spec['repo']} @ {spec['commit']} / {name} ---\n".encode()
                + body
                + b"\n"
            )
        for row in natural.candidates(spec, docs):
            index[row["group"], row["path"], row["line"], row["turn"]] = row
    return index


def reconstruct(row, i, split, index, docs):
    domain, source = row["domain"], row["source"]
    args = json.loads(row["parameters"])
    if source == "module":
        result = index[tuple(args)]
        check(result["split"] == split, "Module holdout violation")
        return result
    if source == "write":
        kind, recipe = args
        return writing.generate(split, domain, recipe, kind)
    check(split == "train", "Unexpected validation recipe")
    if source == "replace":
        group, recipe = args
        return transforms.replacement(dict(row, group=group, row=i), recipe)
    if source == "article":
        blob, offset, left, size, right = args
        text = docs[blob]
        start = offset + left
        end = start + size
        return {
            "left": text[offset:start],
            "answer": text[start:end],
            "right": text[end : end + right],
        }
    if source == "extend":
        return transforms.extend(args[0], domain)
    check(source == "pair", "Unknown recipe")
    task, recipe, side = args
    return list(transforms.proposals(domain, task, recipe, row["position"] == "eof"))[
        side
    ]


def build(folder):
    with (folder / "licenses.txt").open("wb") as notices:
        docs = articles(notices)
        index = modules(notices)
    paired = diagnostics.cases() + list(diagnostics.panel())
    reserved = {
        render(r["left"] + r["answer"] + r["right"], len(r["left"]), len(r["answer"]))[
            0
        ]
        for r in paired
    }
    check(len(reserved) == 288, "Duplicate diagnostic prompts")
    splits = {}
    for split, n in [("validation", 450), ("train", 10200)]:
        meta = table(MANIFESTS / f"markdown-{split}.tsv")
        check(
            Counter((r["domain"], r["position"]) for r in meta)
            == {
                (d, p): count
                for d in ["docs", "notes", "reports"]
                for p, count in [("eof", n // 10), ("fim", 7 * n // 30)]
            },
            "Wrong domain mix",
        )
        items = []
        copies = 0
        for i, row in enumerate(meta, 1):
            x = reconstruct(row, i, split, index, docs)
            l, a, r = x["left"], x["answer"], x["right"]
            check(
                bool(r) == (row["position"] == "fim")
                and a.strip()
                and len(a.splitlines()) == 1,
                "Invalid Markdown target",
            )
            pair = render(l + a + r, len(l), len(a))
            check(pair[0] not in reserved, "Diagnostic overlap")
            if split == "train":
                stats = measures(l, r, pair[1])
                check(not stats["last_code"], "Last code span copied")
                check(
                    not stats["later_only"] and (not stats["copy"] or stats["earlier"]),
                    "Unexpected near copy",
                )
                copies += stats["earlier"]
            items.append(pair)
        if split == "train":
            check(copies == 279, "Unexpected earlier match count")
        splits[split] = items
    (folder / "diagnostics.jsonl").write_text(
        "".join(as_json(r) for r in paired), encoding="utf-8"
    )
    return splits
