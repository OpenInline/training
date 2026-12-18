"""Shared LoRA trainer and original Go pilot entry point. The default operation is a read-only, shape-only preflight."""

import argparse
import json
import math
import os
import time
from importlib.metadata import version
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"

import torch
from common import (
    ROOT,
    check,
    check_base_layout,
    model_dir,
    model_files,
    model_spec,
    pins,
    sources,
    verify_model,
)
from peft import LoraConfig, TaskType, get_peft_model
from pilot import (
    PROJECTIONS,
    batches,
    datasets,
    learning_rate,
    plan,
    read_config,
    target_count,
)
from safetensors import safe_open
from torch.nn import functional as F
from transformers import Qwen2Config, Qwen2ForCausalLM
from verify import verify


def attach(base, settings, size="1.5b"):
    depth = base.config.num_hidden_layers
    first = depth - settings["last_layers"]
    check(first >= 0, "Requested adapter depth exceeds decoder depth")
    layers = list(range(first, depth))
    spec = model_spec(size)
    config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=settings["rank"],
        lora_alpha=settings["alpha"],
        bias="none",
        lora_dropout=0.0,
        target_modules=settings["projections"],
        layers_to_transform=layers,
    )
    base.requires_grad_(False)
    model = get_peft_model(
        base, config, revision=spec["revision"], autocast_adapter_dtype=True
    )
    model.peft_config["default"].base_model_name_or_path = spec["repo_id"]
    expected = {
        f"model.layers.{i}.{PROJECTIONS[name]}.{name}.lora_{side}.default.weight"
        for i in layers
        for name in settings["projections"]
        for side in ("A", "B")
    }
    actual = {k: p for k, p in base.named_parameters() if p.requires_grad}
    check(
        set(actual) == expected, "Only the requested LoRA factors should be trainable"
    )
    check(
        all(p.dtype == torch.float32 for p in actual.values()),
        "Expected FP32 LoRA factors",
    )
    return model


def model_plan(adapter, size="1.5b"):
    # Meta tensors carry only shapes. The safetensors header is checked independently.
    folder = model_dir(size)
    check_base_layout(folder, model_files(model_spec(size)))
    config = Qwen2Config.from_json_file(str(folder / "config.json"))
    with torch.device("meta"):
        base = Qwen2ForCausalLM(config).to(dtype=torch.bfloat16)
        check(
            (base.lm_head.weight is base.model.embed_tokens.weight) == (size == "1.5b"),
            "Unexpected embedding sharing",
        )
        expected = dict(base.named_parameters())
        if size == "7b":
            index = json.loads((folder / "model.safetensors.index.json").read_text())[
                "weight_map"
            ]
        else:
            index = {k: "model.safetensors" for k in expected}
        check(set(index) == set(expected), "Unexpected checkpoint tensor names")
        for name in sorted(set(index.values())):
            with safe_open(folder / name, framework="pt") as weights:
                check(
                    set(weights.keys()) == {k for k, v in index.items() if v == name},
                    "Unexpected shard",
                )
                for key in sorted(weights.keys()):
                    header = weights.get_slice(key)
                    check(
                        tuple(header.get_shape()) == tuple(expected[key].shape)
                        and header.get_dtype() == "BF16",
                        f"Unexpected tensor {key}",
                    )
        model = attach(base, adapter, size)
        trainable, total = model.get_nb_trainable_parameters()
    return {
        "layers": [
            config.num_hidden_layers - adapter["last_layers"],
            config.num_hidden_layers - 1,
        ],
        "trainable_parameters": trainable,
        "total_parameters": total,
    }


def collate(rows, device):
    # Right padding is always in the future of every scored position.
    # At position P-1 the last prompt token predicts the first answer token.
    width = max(map(len, rows)) - 1
    inputs, positions, labels = [], [], []
    for i, row in enumerate(rows):
        seq = row.prompt + row.target[:-1]
        inputs.append(seq + [0] * (width - len(seq)))
        start = i * width + len(row.prompt) - 1
        positions.extend(range(start, start + len(row.target)))
        labels.extend(row.target)
    return tuple(
        torch.tensor(x, dtype=torch.long, device=device)
        for x in (inputs, positions, labels)
    )


def loss_sum(model, rows, device):
    return batch_loss(model, collate(rows, device))


def project(model, batch):
    inputs, positions, labels = batch
    base = model.get_base_model()
    hidden = base.model(input_ids=inputs, use_cache=False).last_hidden_state
    # Avoid allocating [batch, context, vocabulary] logits for the masked prompt.
    selected = hidden.flatten(0, 1).index_select(0, positions)
    return base.lm_head(selected).float()


def batch_loss(model, batch):
    return F.cross_entropy(project(model, batch), batch[2], reduction="sum")


def stage_batches(rows, groups, device):
    """Collate once, retaining the original ordering and right padding."""
    staged = []
    for group in groups:
        ready = []
        for batch in group:
            tensors = collate([rows[i] for i in batch], "cpu")
            ready.append(tuple(t.to(device, non_blocking=True) for t in tensors))
        staged.append(ready)
    if device == "mps":
        torch.mps.synchronize()
    elif device == "cuda":
        torch.cuda.synchronize()
    return staged


def read_losses(total, losses):
    # Synchronize once per block. Keep the original order of host additions.
    for value in torch.stack(losses).cpu().tolist():
        total += value
    return total


@torch.no_grad()
def evaluate(model, rows, run, staged=None):
    model.eval()
    total = 0.0
    pending = []
    if staged is None:
        staged = (
            collate([rows[i] for i in batch], run["device"])
            for batch in batches(rows, run["microbatch"])
        )
    for batch in staged:
        pending.append(batch_loss(model, batch))
        if len(pending) == 32:
            total = read_losses(total, pending)
            pending.clear()
    if pending:
        total = read_losses(total, pending)
    check(math.isfinite(total), "Non-finite validation loss")
    return total / sum(len(r.target) for r in rows)


def load_adapter(config, report):
    """Load an immutable local BF16 base and fresh PEFT factors for either pilot."""
    run = config["run"]
    device = run["device"]
    size = report.get("size", "1.5b")
    torch.manual_seed(report.get("initialization_seed", run["seed"]))
    folder = model_dir(size)
    check_base_layout(folder, model_files(model_spec(size)))
    base = Qwen2ForCausalLM.from_pretrained(
        folder,
        dtype=torch.bfloat16,
        local_files_only=True,
        use_safetensors=True,
        attn_implementation="eager",
    )
    model = attach(base, config["adapter"], size).to(device)
    params = [p for p in model.parameters() if p.requires_grad]
    check(
        sum(p.numel() for p in params) == report["trainable_parameters"],
        "Model differs from preflight",
    )
    return model, params


def fit(
    config,
    train,
    valid,
    groups,
    report,
    output,
    *,
    objective=None,
    until=None,
    resume=None,
):
    from pause import exclusive

    last = len(groups) if until is None else until
    first = resume[0] if resume else 0
    check(
        0 <= first < last <= len(groups) and len(groups) == config["run"]["updates"],
        "Invalid update range",
    )
    check(
        last == len(groups) or last % config["run"]["validate_every"] == 0,
        "Pause only after validation",
    )
    if not resume:
        output.mkdir(parents=True, exist_ok=False)
        (output / "run.json").write_text(json.dumps(report, indent=2) + "\n")
    with exclusive(output):
        return run_fit(
            config, train, valid, groups, report, output, objective, last, resume
        )


def run_fit(config, train, valid, groups, report, output, objective, last, resume):
    import pause
    import objectives

    run = config["run"]
    device = run["device"]
    model, params = load_adapter(config, report)
    optimizer = torch.optim.Adam(params, lr=run["peak_lr"], foreach=False)
    training = validation = None
    if report.get("stage_batches"):
        training = stage_batches(train, groups, device)
        (validation,) = stage_batches(
            valid, [batches(valid, run["microbatch"])], device
        )
    first = 0
    elapsed = 0.0
    if resume:
        first, pin = resume
        best, elapsed = pause.restore(
            output, report, first, pin, model, optimizer, device
        )
    start = time.monotonic() - elapsed

    def record(**values):
        line = json.dumps(
            dict(seconds=time.monotonic() - start, **values), allow_nan=False
        )
        print(line, flush=True)
        with (output / "metrics.jsonl").open("a", encoding="utf-8") as f:
            print(line, file=f)

    if not resume:
        baseline = evaluate(model, valid, run, validation)
        best = {"step": 0, "validation_loss": baseline, "adapter": None}
        record(**best)
    for step in range(first + 1, last + 1):
        group = groups[step - 1]
        model.train()
        optimizer.zero_grad(set_to_none=True)
        lr = learning_rate(run, step)
        optimizer.param_groups[0]["lr"] = lr
        n = target_count(train, group)
        tensors = (
            training[step - 1]
            if training is not None
            else (collate([train[i] for i in batch], device) for batch in group)
        )
        if objective is not None:
            stats = objectives.backward(
                model, train, group, tensors, objective, n, project
            )
            check(math.isfinite(stats["objective_loss"]), "Non-finite objective")
        else:
            losses = []
            for batch in tensors:
                loss = batch_loss(model, batch) / n
                loss.backward()
                losses.append(loss.detach())
            stats = {"train_loss": read_losses(0.0, losses)}
        check(math.isfinite(stats["train_loss"]), "Non-finite training loss")
        norm = torch.nn.utils.clip_grad_norm_(
            params, run["max_grad_norm"], error_if_nonfinite=True, foreach=False
        )
        optimizer.step()
        if objective is not None:
            stats.update(
                clipped=norm.item() > run["max_grad_norm"], rows=sum(map(len, group))
            )
        record(step=step, targets=n, lr=lr, grad_norm=norm.item(), **stats)
        if step % run["validate_every"] == 0 or step == len(groups):
            score = evaluate(model, valid, run, validation)
            name = f"step-{step:04d}"
            model.save_pretrained(
                output / name, safe_serialization=True, save_embedding_layers=False
            )
            checkpoint = {"step": step, "validation_loss": score, "adapter": name}
            record(**checkpoint)
            if score < best["validation_loss"]:
                best = checkpoint
            (output / "best.json").write_text(json.dumps(best, indent=2) + "\n")
    if last < len(groups):
        pin = pause.snapshot(output, last, model, optimizer, device)
        print("Paused after update", last, "manifest SHA-256", pin)
        return pin
    print("Best validation result", best)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/go-001.toml")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/go-001")
    parser.add_argument(
        "--execute", action="store_true", help="Explicitly authorize training"
    )
    args = parser.parse_args()
    config = read_config(args.config)
    run = config["run"]
    if args.execute:
        check(not args.output.exists(), "Choose a new --output directory")
    verify_model()
    verify()
    train, valid = datasets()
    groups = plan(train, run)
    counts = [target_count(train, g) for g in groups]
    device = run["device"]
    available = {
        "mps": torch.backends.mps.is_available,
        "cuda": torch.cuda.is_available,
        "cpu": lambda: True,
    }[device]()
    report = dict(
        config=config,
        hashes=pins(),
        model_revision=sources()["qwen"]["revision"],
        device_available=available,
        train_rows=len(train),
        validation_rows=len(valid),
        train_targets=sum(counts),
        validation_targets=sum(len(r.target) for r in valid),
        min_targets_per_update=min(counts),
        max_targets_per_update=max(counts),
        microbatches=sum(map(len, groups)),
        updates=len(groups),
        versions={
            p: version(p) for p in ("torch", "transformers", "peft", "tokenizers")
        },
        **model_plan(config["adapter"]),
    )
    print(json.dumps(report, indent=2), flush=True)
    check(available, f"Requested device {device} unavailable")
    if not args.execute:
        print("Preflight complete. No model execution, optimizer or checkpoints.")
        return
    fit(config, train, valid, groups, report, args.output)


if __name__ == "__main__":
    main()
