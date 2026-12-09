import os, sys, time
import requests

API = "http://127.0.0.1:9880/tts"
ZH = "大家好，我是千早爱音！今天也要元气满满，一起加油哦！"
OUT = r"F:\AI\gsv_out"
os.makedirs(OUT, exist_ok=True)

def read_prompt(path):
    with open(path, encoding="utf-8") as f:
        return f.read().strip()

JOBS = [
    ("gsv_A_lively_longref", r"F:\AI\ref_lively.wav",
     read_prompt(r"F:\AI\ref_lively_prompt.txt")),
    ("gsv_B_lively_single", r"F:\AI\gptsovits_dataset\afterlive-AN-TA-2-002.wav",
     "それ、私も思った！みんなの気持ちが通じ合ったーって感じ！"),
    ("gsv_C_calm_single", r"F:\AI\gptsovits_dataset\2024birthdayStory-36-014.wav",
     "ともりん、歌詞書いたり楽譜貼ったりで、いっぱい使ってるからね"),
]

for name, ref, prompt in JOBS:
    t0 = time.time()
    try:
        r = requests.post(API, json={
            "text": ZH,
            "text_lang": "zh",
            "ref_audio_path": ref,
            "prompt_text": prompt,
            "prompt_lang": "ja",
            "text_split_method": "cut5",
            "batch_size": 1,
            "media_type": "wav",
            "streaming_mode": False,
        }, timeout=600)
        if r.status_code == 200 and len(r.content) > 1000:
            p = os.path.join(OUT, name + ".wav")
            with open(p, "wb") as f:
                f.write(r.content)
            print("OK", name, len(r.content), "bytes", round(time.time() - t0, 1), "s", flush=True)
        else:
            print("FAIL", name, r.status_code, r.text[:300], flush=True)
    except Exception as e:
        print("ERROR", name, repr(e), flush=True)
print("ALL_DONE", flush=True)
