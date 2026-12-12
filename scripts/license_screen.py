"""Conservative pilot inclusion rules. Passing is not a legal opinion."""
from collections import defaultdict
import re

import polars as pl

from common import SOURCES, check, sha

# SHA-256 of normalized operative terms, excluding titles and copyright holder names.
# Only the observed standard variants recorded here qualify. Full bytes are separately
# checked against the exact-commit legal file index, including each NOTICE.
TERMS = {
    "apache-2.0": ("terms and conditions for use", {
        "b42c9aa42148e9b6873b2c75c5b22ae916c356ad1e31789ac48b6a007f5f5782"}),
    "mit": ("permission is hereby granted", {
        "81a61d35f6891e560d80c95e831624d3270eb7ccf5f492522851169cb355ddab"}),
    "bsd-2-clause": ("redistribution and use", {
        "1328f1513430d5690e86eb9a63ac9031702d4570f7d910e9be7c7046cb091c85"}),
    "bsd-3-clause": ("redistribution and use", {
        "efb4863361df74d33da13e27f030067844f7b8bad1115f1d2f9ad6bb870370c6",
        "279bbb437caf5b3d48591f8e0b72d94b4b3a7c85cf924f0dfdf8e06ddfb856dd"}),
    "isc": ("permission to", {
        "4198d593db29acfd17f360d58733910d49bf346c4103850cde10da6201f02376",
        "2ca2d1ff4c9cab1849313ddab628dd0788dbfa472a7dd51d27c021daa6aa3d2e"}),
}
REVIEW = re.compile(
    r"\b(?:[al]?gpl|gnu (?:affero|lesser|general)|mozilla public|mpl[- ]?2|"
    r"creative commons|cc[- ]by|cc0|copyleft|commons clause|elastic license|sspl|"
    r"business source|proprietary|(?:non|no)[- ]?commercial|commercial (?:license|use|purposes)|"
    r"(?:research|academic|educational|personal)[ -]only|no (?:ai|ml|training)|"
    r"may not be used for|not for (?:use|commercial)|source available|"
    r"unlicense|dual[- ]licensed|all use prohibited|redistribution prohibited)\b", re.I)
OTHER_SOURCE = re.compile(
    r"stackoverflow\.com|stackexchange\.com|\b(?:copied|ported|adapted|derived|borrowed|taken) from\b|"
    r"(?i:third[_-]?party|vendor|vendored|generated|testdata)/|"
    r"\b(?:do not edit|automatically generated|code generated)\b", re.I)
EXPLICIT = {
    "apache": r"apache(?: software)? license|apache\.org/licenses/|apache[- ]2\.0",
    "bsd": r"bsd(?:[- ](?:[23]-clause|style))? licen[cs]e|bsd-[23]-clause",
    "mit": r"\bmit licen[cs]e|permission is hereby granted",
    "isc": r"\bisc licen[cs]e",
}


def file_risk(path, text, license_id):
    if license_id not in TERMS:
        return "unknown license"
    if REVIEW.search(text):
        return "secondary terms or restriction"
    if OTHER_SOURCE.search(path + "\n" + text):
        return "possible external or generated material"
    for tag in re.findall(r"(?im)SPDX-License-Identifier:\s*([^\n]+)", text):
        if tag.strip().removesuffix("*/").strip().lower() != license_id:
            return "different SPDX identifier"
    for family, pattern in EXPLICIT.items():
        if not license_id.startswith(family) and re.search(pattern, text, re.I):
            return "different license family"
    return None


def legal_index():
    base = SOURCES / "fix/third_party"
    evidence = defaultdict(list)
    for item in pl.read_parquet(base / "legal_files.parquet").iter_rows(named=True):
        data = item["content"]
        check(len(data) == item["size_bytes"] and sha(data) == item["sha256"],
              "Corrupt legal evidence")
        evidence[(item["repository"], item["commit"])].append(item)
    metadata = {}
    for item in pl.read_parquet(base / "repositories.parquet").iter_rows(named=True):
        key = (item["repository"], item["commit"])
        check(key not in metadata, "Duplicate repository/commit")
        metadata[key] = item
    return metadata, evidence


def repository_risk(meta, records, license_id, *, split="train"):
    if not meta or meta["status"] != "success" or meta["split"] != split:
        return "missing provenance"
    if license_id not in TERMS or meta["declared_license"] != license_id:
        return "unknown or conflicting repository label"
    if meta["license_validation"] != "api_spdx_match" or meta["detected_spdx"].lower() != license_id:
        return "no matching API SPDX result"
    if sum(r["kind"] == "license" for r in records) != 1:
        return "missing or ambiguous license"
    for item in records:
        if item["declared_license"] != license_id or item["kind"] not in ("license", "notice"):
            return "inconsistent legal metadata"
        s = " ".join(item["content"].decode("utf-8", "replace").lower().split())
        if REVIEW.search(s):
            return "secondary terms in license or notice"
        if item["kind"] == "license":
            start, allowed = TERMS[license_id]
            if start not in s:
                return "unrecognized license text"
            core = s[s.index(start):].split("end of terms and conditions")[0]
            if sha(re.sub("[^a-z0-9]", "", core).encode()) not in allowed:
                return "nonstandard terms"
    return None
