"""Self-contained fixtures. Only the invented sources below receive example permissions."""
from pathlib import Path

from .catalog import digest, encode, index, records, write_new
from .dataset import build, exposure, verify


def demo(out):
    out = Path(out)
    # The extra line in inc.py must not enter the coordinate-only infill example.
    inputs = [
        ("a", "twice.py", "def twice(x):\n    return x + x\n"),
        ("b", "inc.py", "# outside the exercise\ndef inc(x):\n    return x + 1\n"),
        ("c", "empty.py", "def empty():\n    return []\n"),
        ("d", "held.py", "def held():\n    pass\n"),
        ("e", "unused.py", "def unused():\n    pass\n"),
        ("f", "control.py", "def control():\n    pass\n"),
    ]
    sources = []
    for owner, name, _ in inputs:
        sources.append(dict(owner=owner, origin="fictional/" + owner, revision="v1", path=name,
                            language="python", kind="implementation", license="MIT",
                            credit="example-" + owner, split="test" if owner == "f" else "train"))
    write_new(out, {"sources.jsonl": b"".join(map(encode, sources))})
    root, pool = out / "files", out / "pool"
    write_new(root, {name: text.encode() for _, name, text in inputs})
    inv = index(root, out / "sources.jsonl", pool)
    ids = {r["path"]: r["id"] for r in records(pool / "catalog.jsonl")}
    exercises = []
    for name, needle, width, role in [("inc.py", b"x + 1", 5, "expression"),
                                      ("empty.py", b")", 0, "intact")]:
        data = (root / name).read_bytes()
        start = data.index(needle)
        exercises.append(dict(parent=ids[name], role=role,
                              bounds=[data.index(b"def"), start, start + width, len(data)]))
    # Simulate an older file permission superseded by a hold.
    decisions = dict(edition="fixture-v1", catalog=inv["catalog"], withdrawn_owners=[],
                     held=[ids["held.py"]], whole=[ids["twice.py"], ids["held.py"]],
                     exercises=exercises)
    recipe = dict(seed=17, context=96, max_targets=128, max_owner_targets=64)
    inputs_dir = out / "review"
    write_new(inputs_dir, {"decisions.json": encode(decisions), "recipe.json": encode(recipe)})
    args = (root, pool, inputs_dir / "decisions.json", inputs_dir / "recipe.json", out / "dataset")
    build(*args)
    report, rows = verify(*args)
    receipt_sha256 = digest((out / "dataset/receipt.json").read_bytes())
    events = out / "example-events.jsonl"
    # Illustrate repeated use of one row. No model is run by this module.
    with events.open("xb") as f:
        for phase in ("primary", "replay"):
            f.write(encode(dict(run="fixture", step=1, slot=0, phase=phase, row=rows[0]["id"],
                                receipt_sha256=receipt_sha256)))
    return dict(inventory=inv, draw=report, simulated=exposure(report, rows, events))
