"""Local-only inference. Import accelerator libraries only on explicit MLX execution."""

import json
import re
from importlib.metadata import PackageNotFoundError, version

from check_adapter import check_config
from common import (
    check,
    checked,
    file_hash,
    model_dir,
    model_files,
    model_spec,
    unique_fields,
    verify_manifests,
)
from decisions import EOS
from pilot import PROJECTIONS, read_config

from instrument.stream import VOCAB

ADAPTER = "adapter_model.safetensors"
PREFIX = "base_model.model.model.layers."
# Qwen2.5-Coder Base hidden, intermediate, query and KV head counts.
SHAPES = {"1.5b": (1536, 8960, 12, 2), "7b": (3584, 18944, 28, 4)}


def load_json(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_fields)


def versions(mlx):
    result = {}
    names = ("mlx", "mlx-lm") if mlx else ("torch", "transformers", "peft")
    for name in (*names, "tokenizers", "safetensors"):
        try:
            result[name] = version(name)
        except PackageNotFoundError:
            result[name] = None
    return result


def base_identity(size, mlx_base):
    verify_manifests()
    spec = model_spec(size)
    folder = mlx_base or model_dir(size)
    check(folder.is_dir(), "Missing local model directory")
    check(
        not (folder / "adapter_config.json").exists(),
        "Base directory contains an adapter",
    )
    cfg = load_json(folder / "config.json")
    check(
        cfg.get("model_type") == "qwen2"
        and cfg.get("num_hidden_layers") == 28
        and cfg.get("vocab_size") == VOCAB[size]
        and cfg.get("eos_token_id") == EOS
        and not cfg.get("model_file")
        and not cfg.get("auto_map")
        and tuple(
            cfg[k]
            for k in (
                "hidden_size",
                "intermediate_size",
                "num_attention_heads",
                "num_key_value_heads",
            )
        )
        == SHAPES[size],
        "Expected matching Qwen2.5-Coder Base architecture",
    )
    if mlx_base:
        q = cfg.get("quantization", {})
        check(
            q.get("bits") == 8
            and q.get("group_size") == 64
            and q.get("mode", "affine") == "affine"
            and cfg.get("quantization_config", q) == q,
            "Expected affine MLX 8-bit group 64",
        )
        for name in ("tokenizer.json", "tokenizer_config.json"):
            checked(folder / name, model_files(spec)[name])
        files = {
            p.name: file_hash(p)
            for p in sorted(folder.iterdir())
            if p.is_file()
            and p.suffix in (".json", ".safetensors", ".txt", ".jinja", ".model")
        }
        shards = {k for k in files if k.endswith(".safetensors")}
        index = folder / "model.safetensors.index.json"
        expected = (
            set(load_json(index)["weight_map"].values())
            if index.exists()
            else {"model.safetensors"}
        )
        check(shards and shards == expected, "Unexpected MLX shard set")
    else:
        files = model_files(spec)
        for name, digest in files.items():
            checked(folder / name, digest)
        check(
            {p.name for p in folder.glob("*.safetensors")}
            == {n for n in files if n.endswith(".safetensors")},
            "Unexpected BF16 model shards",
        )
    return folder, files


def factor_shapes(size, settings):
    hidden, wide, heads, kv = SHAPES[size]
    dims = {
        "k_proj": (hidden, hidden * kv // heads),
        "v_proj": (hidden, hidden * kv // heads),
        "up_proj": (hidden, wide),
        "gate_proj": (hidden, wide),
        "down_proj": (wide, hidden),
    }
    rank = settings["rank"]
    shapes = {}
    for index in range(28 - settings["last_layers"], 28):
        for name in settings["projections"]:
            width, height = dims.get(name, (hidden, hidden))
            key = f"{PREFIX}{index}.{PROJECTIONS[name]}.{name}"
            shapes[key + ".lora_A.weight"] = (rank, width)
            shapes[key + ".lora_B.weight"] = (height, rank)
    return shapes


def adapter_identity(size, settings, folder):
    if folder is None:
        return None
    import numpy as np
    from safetensors import safe_open

    cfg = load_json(folder / "adapter_config.json")
    check_config(cfg, model_spec(size), settings)
    check(
        not any(
            cfg.get(k)
            for k in (
                "lora_bias",
                "layer_replication",
                "target_parameters",
                "trainable_token_indices",
                "use_qalora",
                "use_bdlora",
                "megatron_config",
                "exclude_modules",
            )
        ),
        "Unsupported adapter variant",
    )
    shapes = factor_shapes(size, settings)
    with safe_open(folder / ADAPTER, framework="numpy") as weights:
        check(set(weights.keys()) == shapes.keys(), "Wrong adapter tensor keys")
        for key, shape in shapes.items():
            tensor = weights.get_tensor(key)
            check(
                tensor.dtype == np.float32
                and tensor.shape == shape
                and np.isfinite(tensor).all()
                and tensor.any(),
                f"Invalid factor {key}",
            )
    return {
        "projections": len(shapes) // 2,
        "files": {n: file_hash(folder / n) for n in (ADAPTER, "adapter_config.json")},
    }


def inspect(args):
    check(
        args.step >= 0 and (args.step == 0) == (args.adapter is None),
        "Step zero requires the base alone. Later steps require an adapter",
    )
    if args.adapter:
        match = re.fullmatch(r"step-(\d+)", args.adapter.name)
        check(
            not match or int(match[1]) == args.step,
            "Adapter directory and checkpoint step disagree",
        )
    settings = read_config(args.config)["adapter"]
    base, files = base_identity(args.size, args.mlx_base)
    spec = model_spec(args.size)
    identity = {
        "size": args.size,
        "upstream": spec["repo_id"],
        "revision": spec["revision"],
        "files": files,
        "backend": "mlx-q8" if args.mlx_base else "torch-cpu-bf16",
        "versions": versions(bool(args.mlx_base)),
        "config_sha256": file_hash(args.config),
    }
    return base, settings, identity, adapter_identity(args.size, settings, args.adapter)


def torch_stream(model, tokenizer, ids, limit, eos=EOS):
    import torch
    from tokenizers.decoders import DecodeStream

    decoder = DecodeStream(skip_special_tokens=False)
    cache = None
    generated = []
    raw = ""
    inputs = torch.tensor([ids], device="cpu", dtype=torch.long)
    for i in range(limit):
        with torch.inference_mode():
            result = model(
                input_ids=inputs,
                cache=cache,
                use_cache=True,
                logits_to_keep=1,
            )
            cache = result.cache
            logits = result.logits[0, -1].float()
            token = int(logits.argmax().item())
            stats = None
            if i == 0:
                scores = logits.log_softmax(dim=-1)
                logp = float(scores[eos].item())
                scores[eos] = -torch.inf
                other = int(scores.argmax().item())
                stats = (logp, other, float(scores[other].item()))
        if token != eos:
            generated.append(token)
        if token == eos or i == limit - 1:
            # Flush a trailing partial UTF-8 sequence on the final step.
            full = tokenizer.decode(generated, skip_special_tokens=False)
            check(full.startswith(raw), "Non-prefix token decoding")
            piece = full[len(raw) :]
        else:
            piece = decoder.step(tokenizer, token) or ""
        yield token, piece, stats
        if token == eos:
            break
        raw += piece
        inputs = torch.tensor([[token]], device="cpu", dtype=torch.long)


def torch_runner(base, adapter, tokenizer):
    import torch
    from transformers import Qwen2ForCausalLM

    model = Qwen2ForCausalLM.from_pretrained(
        base,
        dtype=torch.bfloat16,
        local_files_only=True,
        use_safetensors=True,
        attn_implementation="eager",
        device_map={"": "cpu"},
    )
    if adapter:
        from peft import PeftModel, get_peft_model_state_dict
        from safetensors import safe_open

        model = PeftModel.from_pretrained(
            model,
            adapter,
            local_files_only=True,
            is_trainable=False,
            torch_device="cpu",
        )
        state = get_peft_model_state_dict(model, save_embedding_layers=False)
        with safe_open(adapter / ADAPTER, framework="pt", device="cpu") as saved:
            check(
                state.keys() == set(saved.keys())
                and all(torch.equal(t, saved.get_tensor(k)) for k, t in state.items()),
                "Loaded PEFT factors differ from the checked file",
            )
    check(
        all(p.device.type == "cpu" for p in model.parameters()), "Expected CPU weights"
    )
    model.eval()
    return lambda ids, limit: torch_stream(model, tokenizer, ids, limit)


def mlx_runner(base, adapter, settings):
    """One local Q8 base, optionally with a static OpenInline PEFT export."""
    import mlx.core as mx
    from mlx import nn
    from mlx_lm import load, stream_generate
    from mlx_lm.sample_utils import make_sampler

    class Projection(nn.Module):
        def __init__(self, linear, a, b):
            super().__init__()
            self.linear = linear
            dtype = linear.scales.dtype
            self.a = mx.contiguous(a.astype(dtype))
            self.b = mx.contiguous(
                (b.T * (settings["alpha"] / settings["rank"])).astype(dtype)
            )

        def __call__(self, x):
            y = self.linear(x)
            return mx.addmm(y, x @ self.a.T, self.b).astype(y.dtype)

    model, tok = load(str(base.resolve()), trust_remote_code=False)
    check(
        set(tok.eos_token_ids) == {EOS} and len(model.layers) == 28,
        "Unexpected MLX model",
    )
    if adapter:
        weights = mx.load(str(adapter / ADAPTER))
        for index in range(28 - settings["last_layers"], 28):
            for name in settings["projections"]:
                layer = getattr(model.layers[index], PROJECTIONS[name])
                key = f"{PREFIX}{index}.{PROJECTIONS[name]}.{name}"
                linear = getattr(layer, name)
                wrapped = Projection(
                    linear,
                    weights.pop(key + ".lora_A.weight"),
                    weights.pop(key + ".lora_B.weight"),
                )
                setattr(layer, name, wrapped)
                check(getattr(layer, name) is wrapped, "Failed to attach projection")
        check(not weights, "Unused MLX adapter factors")
    model.eval()
    sampler = make_sampler(temp=0.0)

    def stream(ids, limit):
        for i, item in enumerate(
            stream_generate(model, tok, ids, max_tokens=limit, sampler=sampler)
        ):
            stats = None
            if i == 0:
                scores = item.logprobs.reshape(-1)
                alternatives = mx.concatenate([scores[:EOS], scores[EOS + 1 :]])
                j = int(mx.argmax(alternatives).item())
                other = j + int(j >= EOS)
                if item.token != EOS:
                    check(
                        scores[item.token].item() == scores[other].item(),
                        "Non-greedy MLX output",
                    )
                    other = int(item.token)
                stats = (float(scores[EOS].item()), other, float(scores[other].item()))
            expected = (
                "stop" if item.token == EOS else ("length" if i + 1 == limit else None)
            )
            check(item.finish_reason == expected, "Inconsistent MLX termination")
            yield int(item.token), item.text, stats

    return stream
