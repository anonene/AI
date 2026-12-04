# AI

我从 GitHub 上找来、并且真的装上用过的 AI 技能、工具与脚本的合集。

A personal collection of AI skills, tools and scripts that I found on GitHub and actually installed and used, gathered here for backup and reuse. Most items are adaptations of upstream open-source projects — credit and copyright stay with the original authors; see each item's own license files. This repo is a personal archive, not a redistribution project.

## 内容 Contents

### skills/ — 32 个技能（适配自 GitHub 各项目）

| 技能 | 用途 | 来源 |
| --- | --- | --- |
| china_rail_12306_watch | 12306 查票与候补监控 | 由技能目录条目改编（item 144） |
| netease_playlist_export | 网易云歌单导出 | 由技能目录条目改编（item 155） |
| parcel_anomaly_watch | 快递异常提醒 | 由技能目录条目改编（item 009） |
| gemini_api_cli | 调用 Google 官方 gemini-api CLI | google-gemini/gemini-api-cli |
| x_post_fetch（在 connectors/） | 读取 X/Twitter 帖子与长文 | nyanshiba/muse-tan |
| anatomy_reveal | 物体解剖图风格页与视频 | annnguyentt/anatomy-reveal-skill |
| animated_short_film | 动画短片全流程制作 | sonlovinbot-team/Muse-animated-short-film |
| step_model_video | STEP 模型转竞赛展示视频 | 自建（OCP + Blender 流水线） |
| pptx | PowerPoint 创建/编辑/校验 | anthropics/skills（官方） |
| better_ui / better_colors / better_typography / better_layout / better_motion / better_accessibility / better_interface / better_writing / interface_review / build_design / explain_interface / variant | 界面设计与审查技能族 | jakubkrehel/skills |
| frontend_design / ui_ux_pro_max / impeccable / taste_skill / ppt_design | 前端与演示设计 | 经技能目录发现并适配 |
| slidev / marp / beamer / asciinema / theme_authoring / slide_overflow_check | 演示文稿工具链 | 经技能目录发现并适配 |

### connectors/

- `custom.x_thread` — 读取 X 帖子/话题串的本地连接器（源：nyanshiba/muse-tan）。

### scripts/

- `voxcpm_*` — 在自己笔记本上本地部署 VoxCPM2 并克隆声音时用的安装/测试脚本（模型：OpenBMB/VoxCPM2）。
- `disable_startup.ps1` / `disable_douyin.ps1` — 清理 Windows 开机自启时用的脚本（改前自动备份注册表）。

## 没有收进来的（附原因与出处）

以下东西同样来自 GitHub 或官方渠道，但不适合放进这个仓库，需要时请去源头获取：

- **wechat-ilink-muse-bridge**（gfydfhcf）— 第三方完整仓库，直接用上游；本地部署数据里含登录凭证，绝不上传。
- **solidworks-automation-skill**（wzyn20051216）— 第三方完整仓库，直接用上游。
- **trycua/cua**（Cua Driver）— 电脑操控驱动，用官方安装渠道。
- **douyin-open-cli** — 抖音开放平台官方 CLI，用官方安装脚本。
- **gemini-api 二进制、Android platform-tools** — 官方发布的二进制文件，不在此镜像。
- 各技能自带的演示图片/视频、虚拟环境（venv）、node_modules — 本仓库经文本通道推送，二进制与依赖目录未收录，克隆后按各技能说明自行补齐。
