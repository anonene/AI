import os, time
import requests

API = "http://127.0.0.1:9880/tts"
OUT = r"F:\AI\gsv_out"
REF = r"F:\AI\gptsovits_dataset\2024birthdayStory-36-014.wav"
PROMPT = "ともりん、歌詞書いたり楽譜貼ったりで、いっぱい使ってるからね"

JOBS = [
    ("gsv_C_greet", "嗨嗨，是我，千早爱音！都这么晚啦，你还没睡呀？嘿嘿，正好，我陪你聊会儿。"),
    ("gsv_C_long", "明天下午我们要在Live House开会，讨论下一场演出的曲目顺序，你记得把新练的那段吉他间奏再熟悉一下哦。"),
]

for name, text in JOBS:
    t0 = time.time()
    try:
        r = requests.post(API, json={
            "text": text, "text_lang": "zh",
            "ref_audio_path": REF, "prompt_text": PROMPT, "prompt_lang": "ja",
            "text_split_method": "cut5", "batch_size": 1,
            "media_type": "wav", "streaming_mode": False,
        }, timeout=600)
        if r.status_code == 200 and len(r.content) > 1000:
            with open(os.path.join(OUT, name + ".wav"), "wb") as f:
                f.write(r.content)
            print("OK", name, len(r.content), round(time.time() - t0, 1), "s", flush=True)
        else:
            print("FAIL", name, r.status_code, r.text[:200], flush=True)
    except Exception as e:
        print("ERROR", name, repr(e), flush=True)
print("ALL_DONE", flush=True)
