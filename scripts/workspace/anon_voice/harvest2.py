#!/usr/bin/env python3
"""Harvest v2: Chihaya Anon (characterId 37) lines + voice paths from Bestdori.
Uses requests sessions per thread + progress logging.
Outputs: anon_lines.json, voice_map.json
"""
import json, os, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from requests.adapters import HTTPAdapter

BASE_API = "https://bestdori.com/api/explorer/jp/assets"
BASE_DL = "https://bestdori.com/assets/jp"
CHAR_ID = 37
OUT = os.path.dirname(os.path.abspath(__file__))

_tls = threading.local()

def session():
    s = getattr(_tls, "s", None)
    if s is None:
        s = requests.Session()
        s.headers.update({"User-Agent": "Mozilla/5.0 (personal research)"})
        s.mount("https://", HTTPAdapter(pool_connections=4, pool_maxsize=8, max_retries=2))
        _tls.s = s
    return s

def fetch_json(url):
    try:
        r = session().get(url, timeout=30)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None

def fetch_bytes(url):
    try:
        r = session().get(url, timeout=30)
        if r.status_code == 200:
            return r.content
    except Exception:
        pass
    return None

def walk_leaves(node, path):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk_leaves(v, path + [k])
    else:
        yield path

info = json.load(open(os.path.join(OUT, "info.json")))

# ---- Step 1: scenario assets ----
scenario_dirs = list(walk_leaves(info["scenario"], ["scenario"]))
print(f"scenario dirs: {len(scenario_dirs)}", flush=True)

def list_dir(path):
    lst = fetch_json(f"{BASE_API}/{'/'.join(path)}.json")
    return path, lst if isinstance(lst, list) else []

asset_jobs = []
with ThreadPoolExecutor(max_workers=24) as ex:
    for path, lst in ex.map(list_dir, scenario_dirs):
        for f in lst:
            if isinstance(f, str) and f.endswith(".asset"):
                asset_jobs.append((path, f))
print(f"asset files: {len(asset_jobs)}", flush=True)

def parse_asset(job):
    path, fname = job
    prefix, d = path[:-1], path[-1]
    data = fetch_bytes(f"{BASE_DL}/{'/'.join(prefix)}/{d}_rip/{fname}")
    out = []
    if not data:
        return out
    try:
        talks = json.loads(data.decode("utf-8"))["Base"]["talkData"]
    except Exception:
        return out
    for talk in talks:
        try:
            text = talk["body"].replace("\n", "")
            for v in talk["voices"]:
                if v.get("characterId") == CHAR_ID and v.get("voiceId"):
                    out.append((v["voiceId"], text))
        except Exception:
            continue
    return out

seen = {}
done = 0
with ThreadPoolExecutor(max_workers=24) as ex:
    futs = [ex.submit(parse_asset, j) for j in asset_jobs]
    for fut in as_completed(futs):
        done += 1
        if done % 1500 == 0:
            print(f"assets parsed: {done}/{len(asset_jobs)}", flush=True)
        for vid, text in fut.result():
            seen[vid] = text
lines = [{"voice": k, "text": v} for k, v in seen.items()]
json.dump(lines, open(os.path.join(OUT, "anon_lines.json"), "w"), ensure_ascii=False, indent=1)
print(f"anon lines: {len(lines)}", flush=True)

# ---- Step 2: voice file locations ----
voice_dirs = list(walk_leaves(info["sound"]["voice"], ["sound", "voice"]))
print(f"voice dirs: {len(voice_dirs)}", flush=True)
vmap = {}
with ThreadPoolExecutor(max_workers=24) as ex:
    for path, lst in ex.map(list_dir, voice_dirs):
        prefix, d = path[:-1], path[-1]
        for f in lst:
            if isinstance(f, str) and f.endswith(".mp3"):
                vmap[f[:-4]] = f"{BASE_DL}/{'/'.join(prefix)}/{d}_rip/{f}"
json.dump(vmap, open(os.path.join(OUT, "voice_map.json"), "w"), ensure_ascii=False)
print(f"voice files mapped: {len(vmap)}", flush=True)
print(f"anon lines downloadable: {sum(1 for ln in lines if ln['voice'] in vmap)}", flush=True)
print("HARVEST_DONE", flush=True)
