# -*- coding: utf-8 -*-
"""爱音语音台 - local web app for the fine-tuned GPT-SoVITS Anon voice.
Stdlib only. Serves the page on :9899 and drives api_v2 on :9880.
"""
import json, os, socket, subprocess, sys, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = r"F:\AI\gsv_out"
API = "http://127.0.0.1:9880"
ROOT = r"F:\AI\gsv\GPT-SoVITS-v2-240821"
GPT_W = ROOT + r"\GPT_weights_v2\anon-e15.ckpt"
SOV_W = ROOT + r"\SoVITS_weights_v2\anon_e20_s1260.pth"
REF = r"F:\AI\gptsovits_dataset\2024birthdayStory-36-014.wav"
PROMPT = "ともりん、歌詞書いたり楽譜貼ったりで、いっぱい使ってるからね"
os.makedirs(OUT, exist_ok=True)

state = {"weights_ready": False}

def api_up():
    try:
        with socket.create_connection(("127.0.0.1", 9880), timeout=2):
            return True
    except OSError:
        return False

def http_get(url, timeout=300):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read()

def http_post_json(url, payload, timeout=600):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def ensure_api():
    if api_up():
        return
    subprocess.run(["schtasks", "/Run", "/TN", "MuseGSVServer"], capture_output=True)
    for _ in range(40):
        if api_up():
            return
        time.sleep(5)
    raise RuntimeError("语音引擎启动超时，请稍后再试")

def ensure_weights(force=False):
    if state["weights_ready"] and not force:
        return
    ensure_api()
    from urllib.parse import urlencode
    http_get(API + "/set_gpt_weights?" + urlencode({"weights_path": GPT_W}))
    http_get(API + "/set_sovits_weights?" + urlencode({
        "weights_path": SOV_W, "prompt_text": PROMPT, "prompt_lang": "ja",
        "ref_audio_path": REF}))
    state["weights_ready"] = True

def say(text):
    ensure_weights()
    name = "voice_%d" % int(time.time() * 1000)
    try:
        data = http_post_json(API + "/tts", {
            "text": text, "text_lang": "zh",
            "ref_audio_path": REF, "prompt_text": PROMPT, "prompt_lang": "ja",
            "text_split_method": "cut5", "batch_size": 1,
            "media_type": "wav", "streaming_mode": False})
    except Exception:
        state["weights_ready"] = False
        ensure_weights(force=True)
        data = http_post_json(API + "/tts", {
            "text": text, "text_lang": "zh",
            "ref_audio_path": REF, "prompt_text": PROMPT, "prompt_lang": "ja",
            "text_split_method": "cut5", "batch_size": 1,
            "media_type": "wav", "streaming_mode": False})
    path = os.path.join(OUT, name + ".wav")
    with open(path, "wb") as f:
        f.write(data)
    return name + ".wav"

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif self.path.startswith("/out/"):
            name = os.path.basename(self.path[5:])
            p = os.path.join(OUT, name)
            if name.endswith(".wav") and os.path.exists(p):
                with open(p, "rb") as f:
                    self._send(200, f.read(), "audio/wav")
            else:
                self._send(404, "{}")
        elif self.path == "/api/list":
            files = sorted((f for f in os.listdir(OUT) if f.startswith("voice_")),
                           reverse=True)[:30]
            self._send(200, json.dumps({"files": files}))
        else:
            self._send(404, "{}")

    def do_POST(self):
        if self.path != "/api/say":
            self._send(404, "{}")
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(n).decode("utf-8"))
            text = (payload.get("text") or "").strip()
            if not text:
                self._send(400, json.dumps({"error": "先输入要说的话"}))
                return
            lines = [t.strip() for t in text.split("\n") if t.strip()]
            made = [say(t) for t in lines]
            self._send(200, json.dumps({"files": made}))
        except Exception as e:
            self._send(500, json.dumps({"error": str(e)}))

if __name__ == "__main__":
    print("爱音语音台 running on http://127.0.0.1:9899", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 9899), H).serve_forever()
