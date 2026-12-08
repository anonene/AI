---
name: freecad_modeling
description: 用本机 FreeCAD 无界面建模：写 Python 脚本生成零件、导出 STEP/STL、跑 FEM 前处理。用户要建模、出 STEP、改模型尺寸、做简单有限元时使用。
---

# FreeCAD 无界面建模

- FreeCAD 26.3 AppImage 已解包在 `~/workspace/tools/freecad/squashfs-root/`，命令入口 `~/workspace/tools/freecad/freecadcmd.sh script.py`
- FreeCADMCP addon 已装入 `~/.local/share/FreeCAD/Mod/FreeCADMCP`，但 MCP 模式需要 GUI 里手动 Start RPC Server；无界面场景直接写脚本用 freecadcmd 跑，效果等价
- 脚本里 `import FreeCAD, Part`，用 Part.makeCylinder/makeBox/cut/fuse 建模，`shape.exportStep(path)` 出 STEP，Mesh 出 STL
- 交付前打印 Volume/isValid 校验，尺寸单位 mm
- STEP 可接 step_model_video 技能出竞赛视频
