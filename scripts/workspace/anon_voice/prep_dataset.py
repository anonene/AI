#!/usr/bin/env python3
"""Build a GPT-SoVITS training dataset from the harvested Anon lines.
Downloads each line's mp3, converts to wav, filters, writes anon.list.
Output dir: gptsovits_dataset/  (wavs + anon.list + summary)
"""
import json, os, re, subprocess, wave
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from requests.adapters import HTTPAdapter

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "gptsovits_dataset")
RAW = os.path.join(BASE, "gptsovits_raw")
os.makedirs(OUT, exist_ok=True)
os.makedirs(RAW, exist_ok=True)

lines = json.load(open(os.path.join(BASE, "anon_lines.json")))
vmap = json.load(open(os.path.join(BASE, "voice_map.json")))

_tls = threading.local()
def session():
    s = getattr(_tls, "s", None)
    if s is None:
        s = requests.Session()
        s.headers.update({"User-Agent": "Mozilla/5.0 (personal research)"})
        s.mount("https://", HTTPAdapter(pool_connections=4, pool_maxsize=8, max_retries=2))
        _tls.s = s
    return s

def clean_ok(text):
    if not (4 <= len(text) <= 55):
        return False
    if re.search(r"[{}\[\]<>#＃@＠]", text):
        return False
    return True

jobs = []
skipped_text = 0
for ln in lines:
    vid, text = ln["voice"], ln["text"].strip()
    if vid not in vmap:
        continue
    if not clean_ok(text):
        skipped_text += 1
        continue
    jobs.append((vid, text))
print(f"download jobs: {len(jobs)} (skipped by text filter: {skipped_text})", flush=True)

def download(job):
    vid, text = job
    dst = os.path.join(RAW, vid + ".mp3")
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        return vid, text, True
    try:
        r = session().get(vmap[vid], timeout=30)
        if r.status_code == 200 and len(r.content) > 1000:
            open(dst, "wb").write(r.content)
            return vid, text, True
    except Exception:
        pass
    return vid, text, False

ok = []
done = 0
with ThreadPoolExecutor(max_workers=24) as ex:
    futs = [ex.submit(download, j) for j in jobs]
    for fut in as_completed(futs):
        done += 1
        if done % 400 == 0:
            print(f"downloaded: {done}/{len(jobs)}", flush=True)
        vid, text, good = fut.result()
        if good:
            ok.append((vid, text))
print(f"download ok: {len(ok)}", flush=True)

# convert + duration filter (2s..14s ideal for GPT-SoVITS training)
entries = []
total_dur = 0.0
for vid, text in ok:
    src = os.path.join(RAW, vid + ".mp3")
    dst = os.path.join(OUT, vid + ".wav")
    if not (os.path.exists(dst) and os.path.getsize(dst) > 5000):
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src,
                            "-ar", "44100", "-ac", "1", dst],
                           capture_output=True)
        if r.returncode != 0:
            continue
    try:
        with wave.open(dst) as w:
            dur = w.getnframes() / w.getframerate()
    except Exception:
        continue
    if dur < 1.2 or dur > 15.0:
        try: os.remove(dst)
        except OSError: pass
        continue
    entries.append((vid, text, dur))
    total_dur += dur

entries.sort(key=lambda e: e[0])
with open(os.path.join(OUT, "anon.list"), "w", encoding="utf-8") as f:
    for vid, text, dur in entries:
        f.write(f"{vid}.wav|anon|ja|{text}\n")

print(f"dataset clips: {len(entries)}", flush=True)
print(f"total duration: {total_dur/60:.1f} min", flush=True)
print("DATASET_DONE", flush=True)
