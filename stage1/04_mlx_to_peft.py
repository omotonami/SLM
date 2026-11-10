"""Đổi adapter MLX-LM (adapters.safetensors) sang định dạng PEFT để llama.cpp convert_lora_to_gguf.py đọc được.
Dùng: python 04_mlx_to_peft.py adapters/test Qwen/Qwen3.5-2B
Sinh ra adapters/test/peft/{adapter_model.safetensors, adapter_config.json}
"""
import json, struct, sys, glob, os
import numpy as np
from safetensors import safe_open
from safetensors.numpy import save_file

adir, base = sys.argv[1], sys.argv[2]
cfg = json.load(open(os.path.join(adir, "adapter_config.json")))
rank = cfg["lora_parameters"]["rank"]; scale = cfg["lora_parameters"]["scale"]

# 1) Tìm tiền tố tên module của model HF gốc từ chính file safetensors đã tải về
from huggingface_hub import snapshot_download
snap = glob.glob(os.path.expanduser("~/.cache/huggingface/hub/models--" + base.replace("/", "--") + "/snapshots/*"))[0]
hf_keys = []
for fp in glob.glob(os.path.join(snap, "*.safetensors")):
    with open(fp, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        hf_keys += [k for k in json.loads(f.read(n)) if k != "__metadata__"]
probe = [k for k in hf_keys if ".layers.0." in k and k.endswith(".weight")]
print("Mẫu tên khóa HF:", probe[:3])
prefix = probe[0].split(".layers.0.")[0]  # ví dụ model.language_model
print("Tiền tố HF:", prefix)

# 2) Đổi tên + chuyển vị
src = safe_open(os.path.join(adir, "adapters.safetensors"), "np")
out, modules = {}, set()
for k in src.keys():
    # language_model.model.layers.10.linear_attn.in_proj_a.lora_a
    assert ".layers." in k, k
    rest = k.split(".layers.", 1)[1]
    mod, kind = rest.rsplit(".", 1)
    t = src.get_tensor(k).astype(np.float32).T.copy()  # lora_a (in,r)->A (r,in); lora_b (r,out)->B (out,r)
    name = {"lora_a": "lora_A", "lora_b": "lora_B"}[kind]
    out[f"base_model.model.{prefix}.layers.{mod}.{name}.weight"] = t
    modules.add(mod.split(".", 1)[1])
os.makedirs(os.path.join(adir, "peft"), exist_ok=True)
save_file(out, os.path.join(adir, "peft", "adapter_model.safetensors"))
json.dump({"peft_type": "LORA", "task_type": "CAUSAL_LM", "base_model_name_or_path": base,
           "r": rank, "lora_alpha": scale * rank,  # PEFT scaling = alpha/r phải bằng scale của MLX
           "lora_dropout": 0.0, "bias": "none", "target_modules": sorted(modules),
           "use_rslora": False, "fan_in_fan_out": False}, open(os.path.join(adir, "peft", "adapter_config.json"), "w"), indent=2)
print(f"OK: {len(out)} tensor, rank={rank}, alpha={scale*rank}, module={sorted(modules)}")
