#!/usr/bin/env python3
"""Model downloads, run with the ComfyUI venv python (has huggingface_hub).
Network/disk only - no GPU, no windows. Logs to F:\\AI\\comfy_install.log.
"""
import os, sys, time, shutil, traceback

if sys.stdout is None or sys.stderr is None:  # pythonw: give tqdm/streams a file
    _f = open(r"F:\AI\dl_out.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = _f
    sys.stderr = _f

os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
ROOT = r"F:\AI\comfyui"
LOG = r"F:\AI\comfy_install.log"

def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    try:
        print(line, flush=True)
    except Exception:
        pass
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def main():
    from huggingface_hub import snapshot_download
    log("dl: start (hub ok)")
    p = snapshot_download("unsloth/Wan2.2-TI2V-5B-GGUF",
                          allow_patterns=["*Q8_0.gguf"],
                          local_dir=os.path.join(ROOT, "models", "unet"))
    log("dl: gguf done -> %s" % p)
    base = snapshot_download(
        "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        allow_patterns=["split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                        "split_files/vae/wan2.2_vae.safetensors"],
        local_dir=r"F:\AI\wan_repack")
    pairs = [
        (os.path.join(base, "split_files", "text_encoders", "umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
         os.path.join(ROOT, "models", "text_encoders", "umt5_xxl_fp8_e4m3fn_scaled.safetensors")),
        (os.path.join(base, "split_files", "vae", "wan2.2_vae.safetensors"),
         os.path.join(ROOT, "models", "vae", "wan2.2_vae.safetensors")),
    ]
    for s, d in pairs:
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if not os.path.exists(d):
            shutil.move(s, d)
        log("dl: placed %s (%.2f GB)" % (os.path.basename(d), os.path.getsize(d) / 1e9))
    log("dl: ALL MODELS DONE")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("dl: EXCEPTION:\n" + traceback.format_exc())
