#!/usr/bin/env python3
"""Install or check the local Ref-to-PPTX runtime."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from ppt_master_runtime import inspect_ppt_master, resolve_ppt_master


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
VENV = ROOT / ".venv"
VENV_PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PYTHON_PACKAGES = {
    "pptx": "python-pptx>=0.6.21",
    "xlsxwriter": "XlsxWriter>=3.0.0",
    "pathops": "skia-pathops>=0.9.2",
    "uharfbuzz": "uharfbuzz>=0.50.0",
    "PIL.Image": "Pillow",
    "pymupdf": "PyMuPDF>=1.24.4,<2",
}
PLAYWRIGHT = "playwright@1.62.1"


def run_probe(command, timeout=30):
    try:
        return subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(command, 1, "", str(error))


def run_install(command, step, *, env=None):
    try:
        subprocess.run(command, cwd=ROOT, env=env, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        raise RuntimeError(f"{step}执行失败。处理上方报错后，重新运行安装命令。") from error


def python_status(python):
    probe = r"""
import importlib
import importlib.metadata
import json
import re
import sys

issues = {}
if sys.version_info < (3, 12):
    issues["Python"] = "需要 Python 3.12+"
for module, label in json.loads(sys.argv[1]).items():
    distribution, _, minimum = label.partition(">=")
    try:
        version = importlib.metadata.version(distribution)
        if minimum:
            # Check the minimum on an existing installation. The upper bound
            # only keeps new installs on the smaller PDF-only dependency line.
            needed = tuple(map(int, minimum.split(",", 1)[0].split(".")))
            release = re.match(r"\d+(?:\.\d+)*", version)
            installed = tuple(map(int, release.group().split("."))) if release else ()
            if (installed + (0,) * len(needed))[:len(needed)] < needed:
                issues[label] = f"已安装 {version}"
                continue
        importlib.import_module(module)
    except Exception as error:
        issues[label] = str(error)
print(json.dumps({"version": sys.version.split()[0], "issues": issues}, ensure_ascii=True))
"""
    result = run_probe([python, "-X", "utf8", "-c", probe, json.dumps(PYTHON_PACKAGES)])
    if result.returncode:
        raise RuntimeError(f"无法启动 Python {python}。{result.stderr.strip()}")
    status = json.loads(result.stdout.splitlines()[-1])
    if status["issues"]:
        print(f"[待配齐] Python {status['version']} 的依赖检查有问题", flush=True)
        for label, issue in status["issues"].items():
            print(f"  {label} · {issue}", flush=True)
        return False
    print(f"[通过] Python {status['version']} 和所需软件包。解释器 {python}", flush=True)
    return True


def prepare_python(check_only):
    python = VENV_PYTHON if VENV_PYTHON.is_file() else Path(sys.executable)
    ready = python_status(python)
    if ready or check_only:
        return python, ready
    if python != VENV_PYTHON:
        print("正在创建 Skill 专用的 Python 环境 .venv", flush=True)
        run_install([sys.executable, "-m", "venv", VENV], "创建 Python 环境")
    if run_probe([VENV_PYTHON, "-m", "pip", "--version"]).returncode:
        run_install([VENV_PYTHON, "-m", "ensurepip", "--upgrade"], "安装 pip")
    print("正在安装 Python 依赖", flush=True)
    run_install([VENV_PYTHON, "-m", "pip", "install", *PYTHON_PACKAGES.values()], "安装 Python 依赖")
    return VENV_PYTHON, python_status(VENV_PYTHON)


def node_status():
    node = shutil.which("node")
    if node:
        result = run_probe([node, "-p", "process.versions.node"])
        version = result.stdout.strip()
        if result.returncode == 0 and version.split(".")[0].isdigit() and int(version.split(".")[0]) >= 20:
            print(f"[通过] Node.js {version}", flush=True)
            return node
    print("[缺少] 请安装 Node.js 20+（含 npm），再打开新的终端运行。", flush=True)
    return None


def browser_status(node):
    runtime = [node, SCRIPTS / "browser_runtime.cjs"]
    result = run_probe([*runtime, "--check"], timeout=130)
    try:
        browser = json.loads(result.stdout)
    except ValueError:
        print(f"[浏览器预览待配置] {(result.stderr or result.stdout).strip()}", flush=True)
        return 3
    if result.returncode:
        print(f"[浏览器预览待配置] {browser['message']}", flush=True)
        if result.returncode == 2:
            return 2
        if any(attempt["channel"] == "chromium" and attempt["code"] == "browser_missing"
               for attempt in browser.get("attempts", [])):
            return 1
        return 3
    print(f"[通过] HTML 预览浏览器 {browser['channel']} {browser['version']}", flush=True)
    return 0


def prepare_browser(node, check_only):
    status = browser_status(node)
    if check_only or status == 0:
        return status == 0
    if status == 2:
        if os.environ.get("PLAYWRIGHT_MODULE"):
            raise RuntimeError("请修正 PLAYWRIGHT_MODULE 指定的 Playwright 路径后重试。")
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if not npm:
            raise RuntimeError("找不到 npm。请补装 Node.js 附带的 npm 后重试。")
        print("正在安装 Playwright", flush=True)
        run_install(
            [npm, "install", "--prefix", ".", "--no-save", "--package-lock=false",
             "--no-audit", "--no-fund", PLAYWRIGHT],
            "安装 Playwright",
            env={**os.environ, "PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD": "1"},
        )
        status = browser_status(node)
    if status == 1:
        print("正在安装 Playwright Chromium", flush=True)
        run_install([node, SCRIPTS / "browser_runtime.cjs", "--install-chromium"], "下载 Chromium")
        status = browser_status(node)
    return status == 0


def prepare_master(python, requested, check_only):
    try:
        master = resolve_ppt_master(requested)
    except (OSError, RuntimeError) as error:
        if check_only or requested is not None or os.environ.get("PPT_MASTER_SKILL_DIR"):
            raise RuntimeError(str(error)) from error
        print("正在下载官方 PPT Master", flush=True)
        run_install([python, SCRIPTS / "fetch_ppt_master.py"], "安装 PPT Master")
        master = resolve_ppt_master()
    version = inspect_ppt_master(master)
    guard = run_probe([python, master / "scripts/attribution_guard.py"])
    if guard.returncode:
        raise RuntimeError(f"PPT Master {version} 署名校验未通过。{(guard.stderr or guard.stdout).strip()}")
    print(f"[通过] PPT Master {version}，署名校验通过。目录 {master}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the runtime without installing anything")
    parser.add_argument("--ppt-master", type=Path, help="Use an installed PPT Master skill directory")
    args = parser.parse_args()

    if sys.version_info < (3, 12):
        parser.exit(1, "请先准备 Python 3.12+，再用它运行安装脚本。\n")
    node = node_status()
    if not node and not args.check:
        return 1

    ready = True
    python = Path(sys.executable)
    try:
        python, ready = prepare_python(args.check)
    except RuntimeError as error:
        print(f"[Python] {error}", file=sys.stderr, flush=True)
        ready = False

    try:
        prepare_master(python, args.ppt_master, args.check)
    except (RuntimeError, OSError, ValueError) as error:
        print(f"[PPT Master] {error}", file=sys.stderr, flush=True)
        ready = False

    try:
        browser_ready = bool(node and prepare_browser(node, args.check))
    except RuntimeError as error:
        print(f"[浏览器预览] {error}", file=sys.stderr, flush=True)
        browser_ready = False

    if not (ready and browser_ready):
        print("环境检查未通过。修好上述项目后，重新运行 python scripts/setup.py。", flush=True)
        return 1
    print("环境检查通过。具体项目所选字体会在预览时检查。", flush=True)
    if python == VENV_PYTHON:
        print(f"运行其他 Python 脚本时，使用这个解释器：{python}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
