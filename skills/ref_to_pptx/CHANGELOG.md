# Ref-to-PPTX 更新公告

## 2026-12-01 安装流程更新

本次更新简化了安装流程，并新增环境自检。

- **一键安装**。准备好 Python 3.12+ 和 Node.js 20+ 后，在 Skill 目录运行 `python scripts/setup.py`，即可安装缺少的依赖。下载失败后可重新运行同一命令。
- **浏览器自动选择**。HTML 预览优先使用本机可用的 Edge 或 Chrome，必要时才下载 Chromium。
- **环境自检**。运行 `python scripts/setup.py --check`，可以查看依赖是否齐全、浏览器能否正常启动。
- **PPT Master 版本兼容**。支持 6.9.0 及以上版本，可直接复用已有的兼容安装。

完整步骤见 [README 安装说明](README.md#安装)。
