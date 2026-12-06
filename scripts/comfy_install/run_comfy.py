import sys, os, runpy

_f = open(r"F:\AI\comfy_server.log", "a", encoding="utf-8", buffering=1)
sys.stdout = _f
sys.stderr = _f
os.chdir(r"F:\AI\comfyui")
sys.path.insert(0, r"F:\AI\comfyui")
sys.argv = ["main.py", "--listen", "127.0.0.1", "--port", "8188", "--enable-cors-header", "*"]
runpy.run_path(r"F:\AI\comfyui\main.py", run_name="__main__")
