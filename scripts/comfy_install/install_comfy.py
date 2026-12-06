#!/usr/bin/env python3
"""ComfyUI + Wan2.2 TI2V-5B GGUF installer for TIAN (user laptop).
Phases: 1) ComfyUI code  2) python env + torch  3) nodes  4) models.
Logs to F:\\AI\\comfy_install.log. Resumable: reruns skip finished parts.
"""
import os, sys, time, subprocess, shutil, zipfile, io

ROOT = r"F:\AI\comfyui"
LOG = r"F:\AI\comfy_install.log"
PY = sys.executable  # system python 3.14 runs this installer
TSINGHUA = "https://pypi.tuna.tsinghua.edu.cn/simple"
TORCH_IDX = "https://download.pytorch.org/whl/cu130"

def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def run(cmd, cwd=None, timeout=3600):
    log("RUN: %s" % " ".join(cmd))
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           timeout=timeout, encoding="utf-8", errors="replace")
    except Exception as e:
        log("  EXCEPTION: %r" % e)
        return -1
    tail = (r.stdout or "")[-1500:] + (r.stderr or "")[-1500:]
    for ln in tail.strip().splitlines()[-12:]:
        log("  | " + ln)
    log("  rc=%d" % r.returncode)
    return r.returncode

def download(url, dest, retries=60):
    """Resume-capable download with requests."""
    import requests
    if os.path.exists(dest):
        done = os.path.getsize(dest)
    else:
        done = 0
    for attempt in range(retries):
        try:
            headers = {"Range": "bytes=%d-" % done} if done else {}
            with requests.get(url, headers=headers, stream=True, timeout=60) as resp:
                if resp.status_code == 200 and done:
                    done = 0  # server ignored range, restart
                if resp.status_code not in (200, 206):
                    log("  http %d for %s" % (resp.status_code, url))
                    time.sleep(5)
                    continue
                mode = "ab" if done else "wb"
                with open(dest, mode) as f:
                    for chunk in resp.iter_content(1 << 20):
                        if chunk:
                            f.write(chunk)
                            done += len(chunk)
            log("  downloaded %s (%.1f MB)" % (os.path.basename(dest), done / 1e6))
            return True
        except Exception as e:
            log("  retry %d: %s" % (attempt, e))
            time.sleep(5)
            if os.path.exists(dest):
                done = os.path.getsize(dest)
    return False

def unzip(zip_path, dest_dir):
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dest_dir)

def phase1_code():
    marker = os.path.join(ROOT, "main.py")
    if os.path.exists(marker):
        log("phase1 skip: ComfyUI present")
        return True
    os.makedirs(ROOT, exist_ok=True)
    z = r"F:\AI\comfyui_master.zip"
    if not download("https://github.com/comfyanonymous/ComfyUI/archive/refs/heads/master.zip", z):
        log("phase1 FAIL: github download")
        return False
    tmp = r"F:\AI\comfyui_extract"
    if os.path.exists(tmp):
        shutil.rmtree(tmp)
    unzip(z, tmp)
    src = os.path.join(tmp, "ComfyUI-master")
    for name in os.listdir(src):
        shutil.move(os.path.join(src, name), os.path.join(ROOT, name))
    shutil.rmtree(tmp)
    log("phase1 done: ComfyUI code in place")
    return True

def venv_py():
    return os.path.join(ROOT, "venv", "Scripts", "python.exe")

def phase2_env():
    vpy = venv_py()
    if os.path.exists(vpy):
        log("phase2 skip: venv present")
    else:
        # ensure uv
        if shutil.which("uv") is None:
            run([PY, "-m", "pip", "install", "-i", TSINGHUA, "uv"])
        candidates = [shutil.which("uv"),
                      os.path.expandvars(r"%LOCALAPPDATA%\Python\pythoncore-3.14-64\Scripts\uv.exe"),
                      os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python314\Scripts\uv.exe"),
                      r"C:\Users\15641\AppData\Local\Python\pythoncore-3.14-64\Scripts\uv.exe"]
        uv = next((c for c in candidates if c and os.path.exists(c)), None)
        log("phase2 uv = %s" % uv)
        if uv is None:
            log("phase2 FAIL: uv not found")
            return False
        rc = run([uv, "venv", os.path.join(ROOT, "venv"), "--python", "3.12"], cwd=ROOT)
        if rc != 0 or not os.path.exists(vpy):
            log("phase2 FAIL: venv create")
            return False
        log("phase2 venv created")
    # torch (skip if importable)
    chk = subprocess.run([vpy, "-c", "import torch; print(torch.__version__)"],
                         capture_output=True, text=True)
    if chk.returncode != 0:
        candidates = [shutil.which("uv"),
                      r"C:\Users\15641\AppData\Local\Python\pythoncore-3.14-64\Scripts\uv.exe",
                      os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python314\Scripts\uv.exe")]
        uv = next((c for c in candidates if c and os.path.exists(c)), None)
        rc = run([uv, "pip", "install", "--python", vpy,
                  "torch", "torchvision", "torchaudio",
                  "--index-url", TORCH_IDX], timeout=7200)
        if rc != 0:
            log("phase2 FAIL: torch install")
            return False
    else:
        log("phase2 torch present: %s" % chk.stdout.strip())
    candidates = [shutil.which("uv"),
                  r"C:\Users\15641\AppData\Local\Python\pythoncore-3.14-64\Scripts\uv.exe",
                  os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python314\Scripts\uv.exe")]
    uv = next((c for c in candidates if c and os.path.exists(c)), None)
    rc = run([uv, "pip", "install", "--python", vpy, "--index-url", TSINGHUA, "--extra-index-url", "https://pypi.org/simple", "-r",
              os.path.join(ROOT, "requirements.txt")], timeout=3600)
    if rc != 0:
        log("phase2 FAIL: requirements")
        return False
    rc = run([uv, "pip", "install", "--python", vpy, "--index-url", TSINGHUA, "--extra-index-url", "https://pypi.org/simple", "gguf", "huggingface_hub"], timeout=1200)
    log("phase2 done rc=%d" % rc)
    return rc == 0

def phase3_nodes():
    nodes = os.path.join(ROOT, "custom_nodes")
    os.makedirs(nodes, exist_ok=True)
    ok = True
    for repo, folder, branch in [
        ("city96/ComfyUI-GGUF", "ComfyUI-GGUF", "main"),
        ("ltdrdata/ComfyUI-Manager", "ComfyUI-Manager", "main"),
    ]:
        dest = os.path.join(nodes, folder)
        if os.path.exists(dest):
            log("phase3 skip %s" % folder)
            continue
        z = r"F:\AI\%s.zip" % folder
        url = "https://github.com/%s/archive/refs/heads/%s.zip" % (repo, branch)
        if not download(url, z):
            log("phase3 FAIL download %s" % folder)
            ok = False
            continue
        tmp = r"F:\AI\extract_%s" % folder
        if os.path.exists(tmp):
            shutil.rmtree(tmp)
        unzip(z, tmp)
        inner = os.listdir(tmp)[0]
        shutil.move(os.path.join(tmp, inner), dest)
        shutil.rmtree(tmp)
        log("phase3 done %s" % folder)
    return ok

def phase4_models():
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
    from huggingface_hub import snapshot_download
    jobs = [
        ("unsloth/Wan2.2-TI2V-5B-GGUF", ["*Q8_0.gguf"],
         os.path.join(ROOT, "models", "unet")),
        ("Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
         ["split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
          "split_files/vae/wan2.2_vae.safetensors"],
         None),  # handled specially below
    ]
    try:
        p = snapshot_download("unsloth/Wan2.2-TI2V-5B-GGUF",
                              allow_patterns=["*Q8_0.gguf"],
                              local_dir=os.path.join(ROOT, "models", "unet"))
        log("phase4 gguf at %s" % p)
    except Exception as e:
        log("phase4 FAIL gguf: %s" % e)
        return False
    try:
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
            log("phase4 placed %s (%.2f GB)" % (os.path.basename(d), os.path.getsize(d) / 1e9))
    except Exception as e:
        log("phase4 FAIL repack: %s" % e)
        return False
    log("phase4 done")
    return True

def main():
    log("=== install start ===")
    os.makedirs(r"F:\AI", exist_ok=True)
    os.makedirs(ROOT, exist_ok=True)
    if not phase1_code():
        return
    if not phase2_env():
        return
    if not phase3_nodes():
        return
    if not phase4_models():
        return
    log("=== ALL DONE ===")

if __name__ == "__main__":
    main()
