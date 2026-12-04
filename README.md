# AI（muse）

> 我从 GitHub 上找来、并且真的装上用过的 AI 技能、工具与脚本的合集 —— 由 Muse 协助收集、审计、安装与维护。
>
> A personal collection of AI skills, tools and scripts found on GitHub and actually put to use, curated with Muse's help. Most items are adaptations of upstream open-source projects; credit and copyright stay with the original authors, and each item's own license applies. This is a personal archive, not a redistribution project.

## 内容总览

| 目录 | 内容 | 数量 |
| --- | --- | --- |
| `skills/` | 适配自 GitHub 各项目的技能 | 32 个 |
| `connectors/` | 本地连接器（读 X 帖子/长文） | 1 个 |
| `scripts/` | 自己折腾时写的实用脚本 | 若干 |

## skills/ — 技能清单

### 生活与效率

| 技能 | 用途 | 来源 |
| --- | --- | --- |
| china_rail_12306_watch | 12306 查票与候补监控 | 技能目录条目改编（item 144） |
| netease_playlist_export | 网易云音乐歌单导出 | 技能目录条目改编（item 155） |
| parcel_anomaly_watch | 快递异常提醒 | 技能目录条目改编（item 009） |

### AI 与信息

| 技能 | 用途 | 来源 |
| --- | --- | --- |
| gemini_api_cli | 调用 Google 官方 gemini-api CLI 做长文分析/转写 | google-gemini/gemini-api-cli |
| x_post_fetch | 读取 X/Twitter 单帖（在 `connectors/` 里是完整连接器版） | nyanshiba/muse-tan |

### 设计与界面

| 技能 | 用途 | 来源 |
| --- | --- | --- |
| better_ui / better_colors / better_typography / better_layout / better_motion / better_accessibility / better_interface / better_writing | 界面设计系统技能族 | jakubkrehel/skills |
| interface_review / build_design / explain_interface / variant | 界面审查与构建 | jakubkrehel/skills |
| frontend_design / impeccable / taste_skill / ui_ux_pro_max | 前端设计与审美把关 | 经技能目录发现并适配 |

### 演示文稿

| 技能 | 用途 | 来源 |
| --- | --- | --- |
| pptx | PowerPoint 创建 / 编辑 / 校验 | anthropics/skills（官方） |
| ppt_design | 演示叙事与版式规划 | 经技能目录发现并适配 |
| slidev / marp / beamer / theme_authoring / asciinema / slide_overflow_check | 演示工具链（代码演示、主题、溢出检查） | 经技能目录发现并适配 |

### 视频与三维

| 技能 | 用途 | 来源 |
| --- | --- | --- |
| animated_short_film | 动画短片全流程制作 | sonlovinbot-team/Muse-animated-short-film |
| anatomy_reveal | 物体解剖图风格页与揭示视频 | annnguyentt/anatomy-reveal-skill |
| step_model_video | STEP 模型转竞赛展示视频 | 自建（OCP + Blender 流水线） |

## connectors/

- `custom.x_thread` — 读取 X 帖子、话题串与长文的本地连接器（源：nyanshiba/muse-tan）。

## scripts/

- `voxcpm_*` — 在自己的笔记本上本地部署 VoxCPM2（OpenBMB/VoxCPM2）并克隆声音时用的安装、下载与测试脚本。
- `disable_startup.ps1` / `disable_douyin.ps1` — 清理 Windows 开机自启时用的脚本（动手前自动备份注册表，可恢复）。

## 没有收进来的（附原因与出处）

以下同样来自 GitHub 或官方渠道，但不适合放进这个仓库，需要时请去源头获取：

- **wechat-ilink-muse-bridge**（gfydfhcf）— 第三方完整仓库，直接用上游；本地部署数据含登录凭证，绝不上传。
- **solidworks-automation-skill**（wzyn20051216）— 第三方完整仓库，直接用上游。
- **trycua/cua**（Cua Driver）— 电脑操控驱动，走官方安装渠道。
- **douyin-open-cli** — 抖音开放平台官方 CLI，走官方安装脚本。
- **gemini-api 二进制、Android platform-tools** — 官方发布的二进制，不在此镜像。
- 各技能自带的演示图片/视频、虚拟环境（venv）、node_modules — 本仓库经文本通道推送，二进制与依赖目录未收录，克隆后按各技能说明自行补齐。

## 说明

- 本仓库为个人存档，内容以「我实际装过、用过」为准，不做完整性承诺。
- 发现某个技能有更新时，优先回上游仓库看原版；这里的版本是适配本地环境后的副本。
