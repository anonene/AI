#!/usr/bin/env python3
"""Parallel range downloader (resume via per-chunk part files).
Usage: pdl.py <url> <dest> [threads]
Logs progress to F:\\AI\\comfy_install.log.
"""
import os, sys, time, threading, traceback

LOG = r"F:\AI\comfy_install.log"

def log(msg):
    line = "[%s] pdl: %s" % (time.strftime("%H:%M:%S"), msg)
    try:
        print(line, flush=True)
    except Exception:
        pass
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

if sys.stdout is None or sys.stderr is None:
    _f = open(r"F:\AI\pdl_out.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = _f
    sys.stderr = _f

import requests

def download(url, dest, threads=12):
    name = os.path.basename(dest)
    if os.path.exists(dest):
        log("%s already present (%.2f GB), skip" % (name, os.path.getsize(dest) / 1e9))
        return True
    r = requests.head(url, allow_redirects=True, timeout=60)
    total = int(r.headers.get("Content-Length", 0))
    ranges_ok = r.headers.get("Accept-Ranges", "") == "bytes"
    log("%s total %.2f GB, ranges=%s" % (name, total / 1e9, ranges_ok))
    if total == 0:
        log("%s FAIL: no content-length" % name)
        return False
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    parts_dir = dest + ".parts"
    os.makedirs(parts_dir, exist_ok=True)
    n = threads if ranges_ok else 1
    chunk = (total + n - 1) // n
    errors = []

    def worker(i):
        start = i * chunk
        end = min(total, start + chunk) - 1
        want = end - start + 1
        pf = os.path.join(parts_dir, "part%03d" % i)
        have = os.path.getsize(pf) if os.path.exists(pf) else 0
        if have >= want:
            return
        for attempt in range(80):
            try:
                have = os.path.getsize(pf) if os.path.exists(pf) else 0
                if have >= want:
                    return
                headers = {"Range": "bytes=%d-%d" % (start + have, end)}
                with requests.get(url, headers=headers, stream=True, timeout=60) as resp:
                    if resp.status_code not in (200, 206):
                        raise RuntimeError("http %d" % resp.status_code)
                    if resp.status_code == 200 and have:
                        have = 0  # range ignored, restart this chunk
                    with open(pf, "ab" if have else "wb") as f:
                        for block in resp.iter_content(1 << 20):
                            if block:
                                f.write(block)
                if os.path.getsize(pf) >= want:
                    return
            except Exception as e:
                if attempt in (0, 5, 20):
                    log("%s part%d retry %d: %s" % (name, i, attempt, e))
                time.sleep(4)
        errors.append(i)

    ts = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(n)]
    t0 = time.time()
    for t in ts:
        t.start()
    while any(t.is_alive() for t in ts):
        time.sleep(30)
        done = 0
        for i in range(n):
            pf = os.path.join(parts_dir, "part%03d" % i)
            if os.path.exists(pf):
                done += os.path.getsize(pf)
        el = time.time() - t0
        log("%s progress %.2f/%.2f GB (%.0f%%), avg %.2f MB/s" %
            (name, done / 1e9, total / 1e9, done * 100 / total,
             (done / 1e6) / el if el else 0))
    for t in ts:
        t.join()
    if errors:
        log("%s FAIL: parts %s incomplete" % (name, errors))
        return False
    tmp = dest + ".tmp"
    with open(tmp, "wb") as out:
        for i in range(n):
            with open(os.path.join(parts_dir, "part%03d" % i), "rb") as f:
                while True:
                    b = f.read(1 << 22)
                    if not b:
                        break
                    out.write(b)
    got = os.path.getsize(tmp)
    if got != total:
        log("%s FAIL: assembled %d != %d" % (name, got, total))
        return False
    os.replace(tmp, dest)
    import shutil
    shutil.rmtree(parts_dir, ignore_errors=True)
    log("%s DONE (%.2f GB)" % (name, got / 1e9))
    return True

JOBS = [
    ("https://hf-mirror.com/unsloth/Wan2.2-TI2V-5B-GGUF/resolve/main/Wan2.2-TI2V-5B-Q8_0.gguf",
     r"F:\AI\comfyui\models\unet\Wan2.2-TI2V-5B-Q8_0.gguf"),
    ("https://hf-mirror.com/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
     r"F:\AI\comfyui\models\text_encoders\umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
    ("https://hf-mirror.com/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors",
     r"F:\AI\comfyui\models\vae\wan2.2_vae.safetensors"),
]

if __name__ == "__main__":
    try:
        for url, dest in JOBS:
            if not download(url, dest):
                log("ABORT at %s" % dest)
                break
        else:
            log("ALL MODEL FILES DONE")
    except Exception:
        log("EXCEPTION:\n" + traceback.format_exc())
