"""Immutable UTF-8 source inventory. The catalog has no training authority."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
import re
from pathlib import Path
from typing import Callable, Iterable

FIELDS = set("owner origin revision path language kind license credit split".split())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def _unique(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read(path):
    return json.loads(Path(path).read_bytes(), object_pairs_hook=_unique)


def records(path):
    with Path(path).open("rb") as stream:
        for line in stream:
            yield json.loads(line, object_pairs_hook=_unique)


def write_new(folder, files):
    """Create a new private artifact. The receipt is the last file written."""
    folder = Path(folder)
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, body in files.items():
        with (folder / name).open("xb") as f:
            f.write(body)


@dataclass(frozen=True)
class Tokenizer:
    identity: str
    vocab: int
    tokenize: Callable[[str], Iterable[int]]

    def ids(self, data):
        # Decode each piece separately so offsets inside multibyte characters fail.
        text = data.decode("utf-8")
        result = tuple(self.tokenize(text))
        require(bool(result) == bool(text), "tokenizer changed empty/nonempty status")
        require(all(type(i) is int and 5 <= i < self.vocab for i in result),
                "content must exclude framing IDs and fit the vocabulary")
        return result

    @property
    def spec(self):
        require(isinstance(self.identity, str) and self.identity.strip()
                and type(self.vocab) is int and self.vocab > 5, "invalid tokenizer specification")
        return {"id": self.identity, "vocab": self.vocab}


BYTE = Tokenizer("utf8-byte-plus-five-v1", 261, lambda text: (b + 5 for b in text.encode("utf-8")))


def source_bytes(root, name):
    root = Path(root).resolve(strict=True)
    rel = Path(name)
    require(not rel.is_absolute() and ".." not in rel.parts and rel.as_posix() == name,
            "expected a canonical relative source path")
    path = (root / rel).resolve(strict=True)
    require(path.is_relative_to(root) and path.is_file(), "source outside root or not a file")
    return path.read_bytes()


def _validate_source(source):
    require(isinstance(source, dict) and source.keys() == FIELDS and
            all(isinstance(v, str) and v.strip() == v and v for v in source.values()),
            "invalid source metadata")
    require(source["split"] in ("train", "validation", "test"), "unknown split")


def index(root, sources, out, *, tokenizer=BYTE, prior=None):
    """Derive stable identities and counts. Each entry represents one observation."""
    rows = []
    paths = set()
    # Reuse only content measurements. Always read the current bytes and provenance.
    cache = {}
    if prior is not None:
        _, old = load_catalog(prior, tokenizer)
        cache = {r["sha256"]: (r["tokens"], r["token_sha256"]) for r in old.values()}
    for source in records(sources):
        _validate_source(source)
        name = source["path"]
        require(name not in paths, "duplicate local path")
        paths.add(name)
        data = source_bytes(root, name)
        key = digest(data)
        if key not in cache:
            ids = tokenizer.ids(data)
            cache[key] = len(ids), digest(encode(ids))
        count, pin = cache[key]
        row = dict(source, sha256=key, bytes=len(data), tokens=count,
                   token_sha256=pin, tokenizer=tokenizer.spec)
        rows.append(dict(row, id=digest(encode(row))))
    require(rows, "empty inventory")
    rows.sort(key=lambda r: r["id"])
    payload = b"".join(map(encode, rows))
    report = _summary(rows, payload, tokenizer)
    write_new(out, {"catalog.jsonl": payload, "inventory.json": encode(report)})
    return report


def _summary(rows, payload, tokenizer):
    unique = {}
    for row in rows:
        old = unique.setdefault(row["sha256"], row)
        require((old["tokens"], old["token_sha256"]) == (row["tokens"], row["token_sha256"]),
                "inconsistent tokenization for identical content")
    return dict(
        version=1, catalog=digest(payload), tokenizer=tokenizer.spec,
        observations=len(rows), distinct_files=len(unique),
        distinct_tokens=sum(r["tokens"] for r in unique.values()),
        owners=len({r["owner"] for r in rows}),
        by_split=Counter(r["split"] for r in rows),
        by_kind=Counter(r["kind"] for r in rows),
        by_language=Counter(r["language"] for r in rows),
    )


def load_catalog(folder, tokenizer):
    folder = Path(folder)
    report = read(folder / "inventory.json")
    require(report["version"] == 1 and report["tokenizer"] == tokenizer.spec, "tokenizer mismatch")
    payload = (folder / "catalog.jsonl").read_bytes()
    require(digest(payload) == report["catalog"], "catalog digest mismatch")
    result, paths = {}, set()
    for line in payload.splitlines():
        row = json.loads(line, object_pairs_hook=_unique)
        require(isinstance(row, dict) and row.keys() == FIELDS | {
            "id", "sha256", "tokenizer", "bytes", "tokens", "token_sha256"}, "invalid catalog fields")
        _validate_source({name: row[name] for name in FIELDS})
        require(row["path"] not in paths, "duplicate local path")
        paths.add(row["path"])
        require(all(type(row[name]) is int and row[name] >= 0 for name in ("bytes", "tokens"))
                and all(isinstance(row[name], str) and re.fullmatch("[0-9a-f]{64}", row[name])
                        for name in ("sha256", "token_sha256")), "invalid catalog measurements")
        key = row.pop("id")
        require(key == digest(encode(row)) and key not in result and row["tokenizer"] == tokenizer.spec,
                "invalid catalog identity")
        result[key] = row
    require(result and report == _summary(result.values(), payload, tokenizer), "catalog totals mismatch")
    return report["catalog"], result


def changes(before, after, *, tokenizer=BYTE):
    """Compare inventories by content and by provenance, using the same tokenizer."""
    old_pin, old = load_catalog(before, tokenizer)
    new_pin, new = load_catalog(after, tokenizer)
    a = {r["sha256"]: r["tokens"] for r in old.values()}
    b = {r["sha256"]: r["tokens"] for r in new.values()}
    original = {r["sha256"]: r["token_sha256"] for r in old.values()}
    require(all(r["token_sha256"] == original.get(r["sha256"], r["token_sha256"]) for r in new.values()),
            "different tokens for unchanged content")
    return dict(before=old_pin, after=new_pin,
                observations_added=len(new.keys() - old.keys()),
                observations_removed=len(old.keys() - new.keys()),
                distinct_added=len(b.keys() - a.keys()), distinct_removed=len(a.keys() - b.keys()),
                tokens_added=sum(b[k] for k in b.keys() - a.keys()),
                tokens_removed=sum(a[k] for k in a.keys() - b.keys()),
                net_tokens=sum(b.values()) - sum(a.values()))
