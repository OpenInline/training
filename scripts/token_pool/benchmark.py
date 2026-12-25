"""Time complete local draws over synthetic text. No training, network or persistent files."""
import argparse
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from .catalog import encode, index, records, require
from .database import build_sqlite, load_sqlite
from .dataset import build, verify


def _time(fn, *args, **kwargs):
    start = perf_counter()
    result = fn(*args, **kwargs)
    return perf_counter() - start, result


def benchmark(folder, files=512, take=32, repeats=5):
    require(1 <= take <= files and repeats >= 1, "expected 1 <= take <= files and positive repeats")
    root, pool, cache = (folder / name for name in ("files", "pool", "cache"))
    sources, decisions, recipe = (folder / name for name in ("sources.jsonl", "decisions.json", "recipe.json"))
    root.mkdir()
    with sources.open("xb") as stream:
        for i in range(files):
            name = f"item-{i}.txt"
            text = (f"Example {i}\n" + "This is synthetic local text.\n" * 140)[:4096]
            (root / name).write_bytes(text.encode())
            stream.write(encode(dict(path=name, owner=str(i), credit="demo", origin="fictional/" + name,
                                     revision="1", language="text", kind="example", license="MIT", split="train")))
    index_s, report = _time(index, root, sources, pool)
    keys = [r["id"] for r in records(pool / "catalog.jsonl")]
    decisions.write_bytes(encode(dict(catalog=report["catalog"], edition="synthetic", whole=keys,
                                      exercises=[], held=[], withdrawn_owners=[])))
    recipe.write_bytes(encode(dict(seed=17, context=4097, max_targets=4096*take, max_owner_targets=4096)))
    args = (root, pool, decisions, recipe)
    load_s, _ = _time(load_sqlite, root, pool, decisions, cache)
    times = {"jsonl": [], "sqlite": []}
    for i in range(repeats):
        draws = {}
        for name in (list(times) if i % 2 == 0 else reversed(times)):
            path = folder / f"{name}-{i}"
            if name == "sqlite":
                seconds, draw = _time(build_sqlite, *args, path, cache=cache)
            else:
                seconds, draw = _time(build, *args, path)
            require(draw["rows"] == take, "unexpected draw size")
            times[name].append(seconds)
            draws[name] = path
        for name in ("receipt.json", "rows.jsonl", "credits.jsonl"):
            require((draws["jsonl"] / name).read_bytes() == (draws["sqlite"] / name).read_bytes(),
                    "mismatched outputs")
    verify_s, _ = _time(verify, *args, draws["sqlite"])
    return dict(files=files, selected=take, repeats=repeats, catalog_seconds=index_s,
                load_seconds=load_s, verify_seconds=verify_s, identical=True,
                draw_median_seconds={name: median(values) for name, values in times.items()})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--files", type=int, default=512)
    cli.add_argument("--take", type=int, default=32)
    cli.add_argument("--repeats", type=int, default=5)
    with TemporaryDirectory() as tmp:
        print(json.dumps(benchmark(Path(tmp), **vars(cli.parse_args())), indent=2))
