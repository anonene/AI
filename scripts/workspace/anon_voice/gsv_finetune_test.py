import os, time
import requests

BASE = "http://127.0.0.1:9880"
OUT = r"F:\AI\gsv_out"
ROOT = r"F:\AI\gsv\GPT-SoVITS-v2-240821"
REF = r"F:\AI\gptsovits_dataset\2024birthdayStory-36-014.wav"
PROMPT = "ともりん、歌詞書いたり楽譜貼ったりで、いっぱい使ってるからね"
ZH = "大家好，我是千早爱音！今天也要元气满满，一起加油哦！"
GREET = "嗨嗨，是我，千早爱音！都这么晚啦，你还没睡呀？嘿嘿，正好，我陪你聊会儿。"

def set_weights(gpt, sovits):
    r = requests.get(BASE + "/set_gpt_weights", params={"weights_path": gpt}, timeout=300)
    print("set_gpt", r.status_code, flush=True)
    r = requests.get(BASE + "/set_sovits_weights", params={
        "weights_path": sovits, "prompt_text": PROMPT, "prompt_lang": "ja",
        "ref_audio_path": REF}, timeout=300)
    print("set_sovits", r.status_code, r.text[:200], flush=True)

def gen(name, text):
    t0 = time.time()
    r = requests.post(BASE + "/tts", json={
        "text": text, "text_lang": "zh",
        "ref_audio_path": REF, "prompt_text": PROMPT, "prompt_lang": "ja",
        "text_split_method": "cut5", "batch_size": 1,
        "media_type": "wav", "streaming_mode": False}, timeout=600)
    if r.status_code == 200 and len(r.content) > 1000:
        with open(os.path.join(OUT, name + ".wav"), "wb") as f:
            f.write(r.content)
        print("OK", name, len(r.content), round(time.time() - t0, 1), "s", flush=True)
    else:
        print("FAIL", name, r.status_code, r.text[:200], flush=True)

# combo 1: GPT e15 + SoVITS e20 (final)
set_weights(ROOT + r"\GPT_weights_v2\anon-e15.ckpt", ROOT + r"\SoVITS_weights_v2\anon_e20_s1260.pth")
gen("ft1_e15e20_std", ZH)
gen("ft1_e15e20_greet", GREET)
# combo 2: GPT e10 + SoVITS e15 (mid)
set_weights(ROOT + r"\GPT_weights_v2\anon-e10.ckpt", ROOT + r"\SoVITS_weights_v2\anon_e15_s945.pth")
gen("ft2_e10e15_std", ZH)
print("ALL_DONE", flush=True)
