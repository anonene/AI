#!/usr/bin/env python3
"""Harvest Chihaya Anon (characterId 37) lines + voice paths from Bestdori.

Step 1: walk info['scenario'] -> download .asset files -> (text, voiceId) for char 37.
Step 2: walk info['sound']['voice'] -> directory listings -> voiceId -> download URL.
Outputs: anon_lines.json, voice_map.json
"""
import json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

BASE_API = "https://bestdori.com/api/explorer/jp/assets"
BASE_DL = "https://bestdori.com/assets/jp"
CHAR_ID = 37
OUT = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (personal research)"}

def fetch(url, binary=False, retries=2):
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            return data if binary else json.loads(data.decode("utf-8"))
        except Exception:
            if i == retries:
                return None
    return None

def walk_leaves(node, path):
    """Yield dir paths (list of components) for every leaf in the tree."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk_leaves(v, path + [k])
    else:
        yield path

info = json.load(open(os.path.join(OUT, "info.json")))

# ---------- Step 1: scenario assets ----------
scenario_dirs = list(walk_leaves(info["scenario"], ["scenario"]))
print(f"scenario dirs: {len(scenario_dirs)}", flush=True)

def list_dir(path):
    url = f"{BASE_API}/{'/'.join(path)}.json"
    lst = fetch(url)
    return path, lst if isinstance(lst, list) else []

def dl_asset(args):
    path, fname = args
    prefix, d = path[:-1], path[-1]
    url = f"{BASE_DL}/{'/'.join(prefix)}/{d}_rip/{fname}"
    return fetch(url)

lines = []
with ThreadPoolExecutor(max_workers=16) as ex:
    listings = list(ex.map(list_dir, scenario_dirs))
asset_jobs = []
for path, lst in listings:
    for f in lst:
        if isinstance(f, str) and f.endswith(".asset"):
            asset_jobs.append((path, f))
print(f"asset files: {len(asset_jobs)}", flush=True)

done_count = [0]
with ThreadPoolExecutor(max_workers=16) as ex:
    for data in ex.map(dl_asset, asset_jobs):
        done_count[0] += 1
        if done_count[0] % 1000 == 0:
            print(f"assets processed: {done_count[0]}/{len(asset_jobs)}", flush=True)
        if not data:
            continue
        try:
            talks = data["Base"]["talkData"]
        except Exception:
            continue
        for talk in talks:
            try:
                text = talk["body"].replace("\n", "")
                for v in talk["voices"]:
                    if v.get("characterId") == CHAR_ID:
                        lines.append({"text": text, "voice": v.get("voiceId")})
            except Exception:
                continue

# dedupe by voice id
seen = {}
for ln in lines:
    if ln["voice"]:
        seen[ln["voice"]] = ln["text"]
lines = [{"voice": k, "text": v} for k, v in seen.items()]
json.dump(lines, open(os.path.join(OUT, "anon_lines.json"), "w"), ensure_ascii=False, indent=1)
print(f"anon lines: {len(lines)}", flush=True)

# ---------- Step 2: voice file locations ----------
voice_dirs = list(walk_leaves(info["sound"]["voice"], ["sound", "voice"]))
print(f"voice dirs: {len(voice_dirs)}", flush=True)
vmap = {}
with ThreadPoolExecutor(max_workers=16) as ex:
    for path, lst in ex.map(list_dir, voice_dirs):
        prefix, d = path[:-1], path[-1]
        for f in lst:
            if isinstance(f, str) and f.endswith(".mp3"):
                vid = f[:-4]
                vmap[vid] = f"{BASE_DL}/{'/'.join(prefix)}/{d}_rip/{f}"
json.dump(vmap, open(os.path.join(OUT, "voice_map.json"), "w"), ensure_ascii=False)
print(f"voice files mapped: {len(vmap)}", flush=True)

found = sum(1 for ln in lines if ln["voice"] in vmap)
print(f"anon lines with downloadable file: {found}", flush=True)
print("HARVEST_DONE", flush=True)
