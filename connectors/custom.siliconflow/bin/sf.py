#!/usr/bin/env python3
"""SiliconFlow (硅基流动) API helper.

Usage:
  sf.py models [substr]            list models (optionally filter by substring)
  sf.py chat <model> <prompt...>   one-shot chat completion, prints reply text
  sf.py chat <model> --file <p>    prompt from a file (for long code/text)

Credential comes from the registered custom.siliconflow connection via
dynamic_credentials; the real key never appears here.
"""
import json, sys, urllib.request
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

BASE = "https://api.siliconflow.cn"
HOSTS = ["api.siliconflow.cn"]

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")

def call(method, path, payload=None, timeout=120):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data:
        req.add_header("Content-Type", "application/json")
    add_surrogate_to_request(req, "custom.siliconflow", allowed_hosts=HOSTS)
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as resp:
        return read_json_response(resp)

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    if cmd == "models":
        sub = sys.argv[2] if len(sys.argv) > 2 else ""
        d = call("GET", "/v1/models")
        ids = [m["id"] for m in d.get("data", [])]
        if sub:
            ids = [i for i in ids if sub.lower() in i.lower()]
        print("\n".join(ids))
        print("total:", len(ids), file=sys.stderr)
    elif cmd == "chat":
        model = sys.argv[2]
        if len(sys.argv) > 4 and sys.argv[3] == "--file":
            with open(sys.argv[4], encoding="utf-8") as f:
                prompt = f.read()
        else:
            prompt = " ".join(sys.argv[3:])
        d = call("POST", "/v1/chat/completions", {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        }, timeout=300)
        print(d["choices"][0]["message"]["content"])
        u = d.get("usage", {})
        print("[usage] %s" % json.dumps(u), file=sys.stderr)
    else:
        print("unknown command: %s" % cmd, file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
