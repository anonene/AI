import json, time, urllib.request

WF = {
    "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "Wan2.2-TI2V-5B-Q8_0.gguf"}},
    "12": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors", "strength_model": 1.0}},
    "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan"}},
    "3": {"class_type": "VAELoader", "inputs": {"vae_name": "wan2.2_vae.safetensors"}},
    "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": "A red paper airplane glides over green rolling hills on a sunny day, soft white clouds, gentle tracking camera movement, cinematic lighting, smooth motion"}},
    "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": "色调艳丽，过曝，静态，细节模糊不清，字幕，画面静止，整体发灰，最差质量，低质量，丑陋的，残缺的，多余的手指"}},
    "6": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["12", 0], "shift": 8.0}},
    "7": {"class_type": "EmptyHunyuanLatentVideo", "inputs": {"width": 832, "height": 480, "length": 49, "batch_size": 1}},
    "8": {"class_type": "KSampler", "inputs": {"model": ["6", 0], "seed": 42, "steps": 4, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "positive": ["4", 0], "negative": ["5", 0], "latent_image": ["7", 0], "denoise": 1.0}},
    "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
    "10": {"class_type": "CreateVideo", "inputs": {"images": ["9", 0], "fps": 24.0}},
    "11": {"class_type": "SaveVideo", "inputs": {"video": ["10", 0], "filename_prefix": "wan_turbo", "format": "mp4", "codec": "h264"}},
}

def req(method, path, data=None):
    r = urllib.request.Request("http://127.0.0.1:8188" + path,
                               data=json.dumps(data).encode() if data else None,
                               headers={"Content-Type": "application/json"}, method=method)
    with urllib.request.urlopen(r, timeout=60) as resp:
        return json.loads(resp.read())

t0 = time.time()
out = req("POST", "/prompt", {"prompt": WF})
pid = out["prompt_id"]
print("submitted", pid, flush=True)
while time.time() - t0 < 900:
    time.sleep(5)
    h = req("GET", "/history/" + pid)
    if pid in h:
        st = h[pid]["status"]
        if st.get("completed"):
            print("status: success, elapsed %.0fs" % (time.time() - t0), flush=True)
            for node_out in h[pid]["outputs"].values():
                for v in node_out.get("gifs", []) + node_out.get("videos", []) + node_out.get("images", []):
                    print("OUTPUT:", v.get("filename"), v.get("subfolder", ""), v.get("type"), flush=True)
            break
        if st.get("status_str") == "error":
            print("status: error, elapsed %.0fs" % (time.time() - t0), flush=True)
            print("ERROR DETAIL:", json.dumps(h[pid]["status"], ensure_ascii=False)[:3000], flush=True)
            break
else:
    print("TIMEOUT", flush=True)
print("total elapsed %.0fs" % (time.time() - t0), flush=True)
