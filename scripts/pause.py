"""Hash-bound snapshots for an intentional pause at an evaluated step."""

from contextlib import contextmanager
import json
import math
from pathlib import Path
import random
import tempfile

import numpy as np
from safetensors.torch import load_file, save_file
import torch

from common import check, checked, file_hash, unique_fields


@contextmanager
def exclusive(folder):
    lock = folder / ".fit.lock"
    lock.mkdir()
    try:
        yield
    finally:
        lock.rmdir()


def bindings(model, optimizer):
    check(
        type(optimizer) is torch.optim.Adam and len(optimizer.param_groups) == 1,
        "Expected a single Adam parameter group",
    )
    group = optimizer.param_groups[0]
    named = [(k, p) for k, p in model.named_parameters() if p.requires_grad]
    check(
        named
        and all(
            p is q and p.dtype == torch.float32
            for (_, p), q in zip(named, group["params"], strict=True)
        ),
        "Unexpected optimizer parameters",
    )
    options = {k: v for k, v in group.items() if k not in ("params", "lr")}
    return named, json.loads(json.dumps(options))


def paths(folder, step):
    files = [folder / x for x in ("run.json", "best.json", "metrics.jsonl")]
    for d in sorted(folder.glob("step-*")):
        check(d.is_dir() and int(d.name[5:]) <= step, "Later checkpoint exists")
        files.extend(
            d / x for x in ("adapter_config.json", "adapter_model.safetensors")
        )
    check(
        (folder / f"step-{step:04d}" / "adapter_config.json") in files,
        "Missing checkpoint",
    )
    return {str(p.relative_to(folder)): file_hash(p) for p in files}


def random_state(device):
    state = {"cpu": torch.get_rng_state()}
    if device == "mps":
        state["mps"] = torch.mps.get_rng_state()
    if device == "cuda":
        state["cuda"] = torch.cuda.get_rng_state()
    return state


def snapshot(folder, step, model, optimizer, device):
    named, options = bindings(model, optimizer)
    state = random_state(device)
    for name, p in named:
        state[name] = p.detach().cpu().contiguous()
        for key in ("step", "exp_avg", "exp_avg_sq"):
            state[name + "." + key] = (
                optimizer.state[p][key].detach().cpu().contiguous()
            )
    algo, values, pos, flag, cache = np.random.get_state()
    manifest = dict(
        version=1,
        step=step,
        names=[k for k, p in named],
        options=options,
        files=paths(folder, step),
        python=random.getstate(),
        numpy=[algo, values.tolist(), pos, flag, cache],
    )
    final = folder / f"pause-{step:04d}"
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp) / "state"
        stage.mkdir()
        save_file(state, stage / "state.safetensors")
        manifest["sha256"] = file_hash(stage / "state.safetensors")
        (stage / "manifest.json").write_text(
            json.dumps(manifest, sort_keys=True, allow_nan=False) + "\n"
        )
        stage.rename(final)
    return file_hash(final / "manifest.json")


def validate(folder, report, step, pin):
    path = folder / f"pause-{step:04d}"
    checked(path / "manifest.json", pin)

    def read(p):
        return json.loads(p.read_bytes(), object_pairs_hook=unique_fields)

    meta = read(path / "manifest.json")
    check(meta["version"] == 1 and meta["step"] == step, "Wrong pause boundary")
    checked(path / "state.safetensors", meta["sha256"])
    check(paths(folder, step) == meta["files"], "Changed run history or checkpoint")
    check(
        read(folder / "run.json") == json.loads(json.dumps(report)),
        "Run configuration changed",
    )
    metrics = [
        json.loads(s) for s in (folder / "metrics.jsonl").read_bytes().splitlines()
    ]
    check(
        metrics[-1]["step"] == step
        and math.isfinite(metrics[-1]["validation_loss"])
        and [r["step"] for r in metrics if "train_loss" in r]
        == list(range(1, step + 1)),
        "Not at a completed validation boundary",
    )
    return meta, read(folder / "best.json"), metrics[-1]["seconds"]


@torch.no_grad()
def restore(folder, report, step, pin, model, optimizer, device):
    meta, best, seconds = validate(folder, report, step, pin)
    named, options = bindings(model, optimizer)
    check(
        options == meta["options"] and [k for k, p in named] == meta["names"],
        "Adam layout changed",
    )
    state = load_file(folder / f"pause-{step:04d}" / "state.safetensors", device="cpu")
    for name, p in named:
        for key in ("", "exp_avg", "exp_avg_sq"):
            t = state.pop(name + ("." + key if key else ""))
            check(t.shape == p.shape and t.dtype == p.dtype, "Changed tensor layout")
            if key:
                optimizer.state[p][key] = t.to(p.device)
            else:
                p.copy_(t)
        count = state.pop(name + ".step")
        check(count.numel() == 1 and count.item() == step, "Adam step mismatch")
        optimizer.state[p]["step"] = count
    v, nums, gauss = meta["python"]
    random.setstate((v, tuple(nums), gauss))
    alg, vec, pos, flag, cache = meta["numpy"]
    np.random.set_state((alg, np.array(vec, dtype=np.uint32), pos, flag, cache))
    torch.set_rng_state(state.pop("cpu"))
    if device == "mps":
        torch.mps.set_rng_state(state.pop("mps"))
    if device == "cuda":
        torch.cuda.set_rng_state(state.pop("cuda"))
    check(not state, "Unexpected snapshot tensor")
    return best, seconds
