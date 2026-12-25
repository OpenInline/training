"""A disposable SQLite accelerator for repeated draws from a trusted local snapshot."""
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import file_digest
from pathlib import Path
import sqlite3

from .catalog import BYTE, digest, encode, read, require, write_new
from .dataset import _finish, _permissions, _prepare, _priority, _select, recipe_spec

SCHEMA = Path(__file__).with_name("schema.sql")


def _sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _identity(permissions, tokenizer, seed):
    return (permissions["catalog"], permissions["decisions"], permissions["edition"],
            tokenizer.spec["id"], tokenizer.spec["vocab"], str(seed))


def load_sqlite(root, pool, decisions, cache, *, seed=17, tokenizer=BYTE):
    """Validate all eligible rows once. A missing receipt means loading did not complete."""
    require(type(seed) is int, "invalid seed")
    catalog, requests, permissions, states = _permissions(pool, decisions, tokenizer)
    cache = Path(cache)
    cache.mkdir(parents=True, mode=0o700, exist_ok=False)
    path = cache / "pool.sqlite"
    schema = SCHEMA.read_bytes()
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(schema.decode("utf-8"))
        with db:
            db.execute("""
                INSERT INTO snapshot (singleton, catalog, decisions, edition, tokenizer, vocab, seed)
                VALUES (1, ?, ?, ?, ?, ?, ?)
            """, _identity(permissions, tokenizer, seed))
            db.executemany("""
                INSERT INTO sources (id, sha256, owner, origin, revision, path, language,
                    kind, license, credit, split, bytes, tokens, token_sha256, state)
                VALUES (:id, :sha256, :owner, :origin, :revision, :path, :language,
                    :kind, :license, :credit, :split, :bytes, :tokens, :token_sha256, :state)
            """, (dict(meta, id=k, state=states[k]) for k, meta in catalog.items()))
            for row in _prepare(root, catalog, requests, tokenizer):
                db.execute("""
                    INSERT INTO candidates (id, parent, kind, role, lo, a, z, hi,
                        length, targets, answer_labels, priority)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (row["id"], row["parent"], row["kind"], row["role"],
                      *(row["bounds"] or [None] * 4), row["length"], row["targets"],
                      row["answer_labels"], _priority(seed, row["id"])))
            require(db.execute("SELECT count(*) FROM candidates").fetchone()[0] == len(requests),
                    "incomplete candidate load")
            require(db.execute("PRAGMA foreign_key_check").fetchone() is None, "invalid parent")
        require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "invalid database")
    report = dict(version=1, schema=digest(schema), database=_sha(path), seed=seed,
                  permissions=permissions, tokenizer=tokenizer.spec)
    with (cache / "cache.json").open("xb") as f:
        f.write(encode(report))
    return report


def _query(db, r, seed, omitted):
    # Bind values, including the optional recipe subsets. SQL fragments are fixed here.
    predicates, params = [], []
    for key, field in (("languages", "s.language"), ("kinds", "s.kind")):
        if key in r:
            predicates.append(field + " IN (" + ",".join("?" for _ in r[key]) + ")")
            params.extend(r[key])
    table = " FROM candidates c"
    if predicates:
        table += " JOIN sources s ON s.id = c.parent WHERE " + " AND ".join(predicates)
        total = db.execute("SELECT count(*) FROM candidates").fetchone()[0]
        eligible = db.execute("SELECT count(*)" + table, params).fetchone()[0]
        if eligible < total:
            omitted["subset"] = total - eligible
        table += " AND "
    else:
        table += " WHERE "
    params.append(min(r["context"], 2**63 - 1))
    too_long = db.execute("SELECT count(*)" + table + "c.length > ?", params).fetchone()[0]
    if too_long:
        omitted["context"] = too_long
    rank = "c.priority"
    if seed != r["seed"]:
        db.create_function("draw_rank", 1, lambda key: _priority(r["seed"], key), deterministic=True)
        rank = "draw_rank(c.id)"
    fields = "c.id,c.parent,c.length,c.targets,c.answer_labels,c.lo,c.a,c.z,c.hi"
    sql = "SELECT " + fields + table + "c.length <= ? ORDER BY " + rank + ", c.id"
    return db.execute(sql, params)


def build_sqlite(root, pool, decisions, recipe, out, *, cache, tokenizer=BYTE):
    """Apply the current decisions, draw on metadata, then reconstruct selected rows."""
    catalog, requests, permissions, _ = _permissions(pool, decisions, tokenizer)
    r = recipe_spec(recipe)
    cache = Path(cache)
    info = read(cache / "cache.json")
    path = (cache / "pool.sqlite").resolve(strict=True)
    require(info["version"] == 1 and info["schema"] == _sha(SCHEMA)
            and info["permissions"] == permissions and info["tokenizer"] == tokenizer.spec
            and type(info["seed"]) is int and info["database"] == _sha(path), "stale or changed SQLite cache")
    omitted = Counter()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only = ON")
        db.execute("PRAGMA trusted_schema = OFF")
        snapshot = db.execute("SELECT catalog,decisions,edition,tokenizer,vocab,seed FROM snapshot").fetchone()
        require(snapshot == _identity(permissions, tokenizer, info["seed"]), "wrong SQLite snapshot")
        db.row_factory = sqlite3.Row
        rows = _query(db, r, info["seed"], omitted)
        plan, owners, total = _select(rows, catalog, r, omitted)

    wanted = defaultdict(set)
    for item in plan:
        bounds = () if item["lo"] is None else tuple(item[k] for k in ("lo", "a", "z", "hi"))
        wanted[item["parent"]].add(bounds)
    actual = {row["id"]: row for row in _prepare(root, catalog, requests, tokenizer, wanted=wanted)}
    require(len(actual) == len(plan), "missing authorized window")
    selected = []
    for item in plan:
        row = actual.get(item["id"])
        require(row and all(row[k] == item[k] for k in ("parent", "length", "targets", "answer_labels")),
                "indexed row mismatch")
        selected.append(row)
    files, report, _ = _finish(catalog, permissions, r, tokenizer, selected, owners, total, omitted)
    write_new(out, files)
    return report
