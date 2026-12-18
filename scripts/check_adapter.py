"""Check a standalone OpenInline PEFT export against the pinned unquantized base."""

import argparse
import json
from pathlib import Path

from common import (
    SIZES,
    check,
    check_base_layout,
    file_hash,
    model_dir,
    model_files,
    model_spec,
    verify_model,
)


def check_config(cfg, spec, settings, depth=28):
    check(
        cfg["base_model_name_or_path"] == spec["repo_id"]
        and cfg["revision"] == spec["revision"],
        "Incorrect base model or revision",
    )
    check(
        cfg["peft_type"] == "LORA"
        and cfg["task_type"] == "CAUSAL_LM"
        and cfg["bias"] == "none",
        "Expected a causal LoRA adapter",
    )
    check(
        cfg["r"] == settings["rank"]
        and cfg["lora_alpha"] == settings["alpha"]
        and set(cfg["target_modules"]) == set(settings["projections"])
        and cfg["layers_to_transform"]
        == list(range(depth - settings["last_layers"], depth)),
        "Adapter settings differ from the recipe",
    )
    check(
        not any(
            cfg.get(k)
            for k in (
                "bias_pattern",
                "alpha_pattern",
                "rank_pattern",
                "use_dora",
                "use_rslora",
                "modules_to_save",
                "fan_in_fan_out",
                "lora_dropout",
                "alora_invocation_tokens",
            )
        ),
        "Unexpected PEFT settings",
    )


def verify(folder, size, config, load=False):
    import torch
    from peft import PeftModel, get_peft_model_state_dict
    from pilot import read_config
    from safetensors import safe_open
    from train import attach
    from transformers import Qwen2Config, Qwen2ForCausalLM

    verify_model(size)
    path = folder / "adapter_model.safetensors"
    cfg = json.loads((folder / "adapter_config.json").read_text())
    settings = read_config(config)["adapter"]
    base = model_dir(size)
    model_config = Qwen2Config.from_json_file(str(base / "config.json"))
    check_config(cfg, model_spec(size), settings, model_config.num_hidden_layers)
    with torch.device("meta"):
        reference = attach(
            Qwen2ForCausalLM(model_config).to(dtype=torch.bfloat16), settings, size
        )
        shapes = {
            name: p.shape
            for name, p in get_peft_model_state_dict(
                reference, save_embedding_layers=False
            ).items()
        }
    with safe_open(path, framework="pt") as f:
        check(set(f.keys()) == set(shapes), "Incorrect PEFT tensor names")
        for name, shape in shapes.items():
            value = f.get_tensor(name)
            check(
                value.shape == shape
                and value.dtype == torch.float32
                and torch.isfinite(value).all().item()
                and torch.count_nonzero(value).item() > 0,
                f"Invalid factor {name}",
            )
        if load:
            check_base_layout(base, model_files(model_spec(size)))
            model = Qwen2ForCausalLM.from_pretrained(
                base, local_files_only=True, use_safetensors=True, dtype=torch.bfloat16
            )
            loaded = PeftModel.from_pretrained(
                model, folder, local_files_only=True, is_trainable=False
            )
            state = get_peft_model_state_dict(loaded, save_embedding_layers=False)
            check(
                state.keys() == shapes.keys()
                and all(torch.equal(state[k], f.get_tensor(k)) for k in state),
                "PEFT round trip changed factors",
            )
    print(size, len(shapes), "factors verified", file_hash(path), "CPU load", load)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("adapter", type=Path)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--size", choices=SIZES, required=True)
    parser.add_argument(
        "--load",
        action="store_true",
        help="Also load the full local BF16 base and adapter on CPU",
    )
    args = parser.parse_args()
    verify(args.adapter, args.size, args.config, args.load)
