"""Anon voice generator (GPT-SoVITS fine-tuned combo 1).
Usage: python gsv_say.py "要说的话" [out_name]
Ensures the API server is up with combo-1 weights loaded, then generates a wav
into F:\AI\gsv_out\. Multiple lines: separate with |||
"""
import os, socket, subprocess, sys, time
import requests

BASE = "http://127.0.0.1:9880"
OUT = r"F:\AI\gsv_out"
ROOT = r"F:\AI\gsv\GPT-SoVITS-v2-240821"
GPT_W = ROOT + r"\GPT_weights_v2\anon-e15.ckpt"
SOV_W = ROOT + r"\SoVITS_weights_v2\anon_e20_s1260.pth"
REF = r"F:\AI\gptsovits_dataset\2024birthdayStory-36-014.wav"
PROMPT = "ともりん、歌詞書いたり楽譜貼ったりで、いっぱい使ってるからね"

def port_up():
    try:
        with socket.create_connection(("127.0.0.1", 9880), timeout=2):
            return True
    except OSError:
        return False

def ensure_server():
    if port_up():
        return
    subprocess.run(["schtasks", "/Run", "/TN", "MuseGSVServer"],
                   capture_output=True)
    for _ in range(36):
        if port_up():
            return
        time.sleep(5)
    raise RuntimeError("API server did not come up")

def set_combo1():
    r = requests.get(BASE + "/set_gpt_weights", params={"weights_path": GPT_W}, timeout=300)
    r.raise_for_status()
    r = requests.get(BASE + "/set_sovits_weights", params={
        "weights_path": SOV_W, "prompt_text": PROMPT, "prompt_lang": "ja",
        "ref_audio_path": REF}, timeout=300)
    r.raise_for_status()

def gen(text, name):
    r = requests.post(BASE + "/tts", json={
        "text": text, "text_lang": "zh",
        "ref_audio_path": REF, "prompt_text": PROMPT, "prompt_lang": "ja",
        "text_split_method": "cut5", "batch_size": 1,
        "media_type": "wav", "streaming_mode": False}, timeout=600)
    r.raise_for_status()
    p = os.path.join(OUT, name + ".wav")
    with open(p, "wb") as f:
        f.write(r.content)
    print("OK", p, len(r.content), flush=True)

if __name__ == "__main__":
    text = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else "say_%d" % int(time.time())
    ensure_server()
    set_combo1()
    parts = [t.strip() for t in text.split("|||") if t.strip()]
    for i, t in enumerate(parts):
        gen(t, name if len(parts) == 1 else "%s_%02d" % (name, i + 1))
    print("ALL_DONE", flush=True)
