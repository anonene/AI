# 「39 个 GitHub 项目」清单安装报告

执行时间：2026-12-03（Asia/Shanghai）。原则：只认实际命令输出与目录/解析验证，不虚构。
环境：Node v24.22.1 / npm 10.9.4 / Python 3.12.3，磁盘余 148G。

---

## ① 本次新装

### A. 技能类 → `~/workspace/custom-skills/`（均已补 skill.yaml，且经 muse.skill_search 实测可被发现）

| 技能（slug） | 来源 | 验证依据 |
|---|---|---|
| frontend_design | anthropics/skills 的 skills/frontend-design（sparse clone 单目录） | 目录含 SKILL.md+LICENSE.txt；skill_search 命中 |
| ui_ux_pro_max | nextlevelbuilder/ui-ux-pro-max-skill 的 `.claude/skills/ui-ux-pro-max`（v2.15.0，自带数据/脚本/references，3.9M） | skill_search 命中；脚本安全扫描无外传/无 curl\|bash |
| impeccable | pbakaus/impeccable 仓库内 `workspace/custom-skills/impeccable`（v4.13.1，2.3M） | skill_search 命中；其 live-browser 脚本仅连 localhost 会话服务，属设计用途 |
| taste_skill | Leonxlnx/taste-skill 的 `skills/taste-skill`（tasteskill 2.5.1，整包约 40M，含被 SKILL.md 引用的 assets 素材库，未裁剪） | skill_search 命中 |
| ppt_design | Userrober/awesome-ppt-skill 的 `skills/ppt-design`（该仓库内真实存在的 SKILL.md 技能） | skill_search 命中；仅带一个 contrast.py，无风险 |
| slidev | dro42/presentation-kit 的 skills/slidev | skill_search 命中 |
| marp | dro42/presentation-kit 的 skills/marp | 目录+SKILL.md 核实 |
| beamer | dro42/presentation-kit 的 skills/beamer | 目录+SKILL.md 核实 |
| asciinema | dro42/presentation-kit 的 skills/asciinema | 目录+SKILL.md 核实 |
| theme_authoring | dro42/presentation-kit 的 skills/theme-authoring | skill_search 命中 |
| slide_overflow_check | dro42/presentation-kit 的 skills/slide-overflow-check | skill_search 命中 |

说明：Presentation Kit 本身是“多技能插件包”（无根 SKILL.md），故按其构成逐个安装子技能；Awesome PPT Skill 除 ppt-design 外还有一份 resources.md 资源清单，那部分是列表不是技能，未安装（见 ③）。

### B. 库与工具类 → npm 工程 `~/workspace/tools/web-ppt-toolkit/`

30 个包全部 `npm install` 成功，并逐个通过 Node 解析验证（`node verify.mjs`：require.resolve / import.resolve 均 OK），版本见工程 README.md。要点版本：pptxgenjs 4.0.1、@slidev/cli 53.2.1、@marp-team/marp-cli 4.5.1、reveal.js 6.0.2、motion 14.14.0、gsap 3.15.1、lenis 1.3.30、animejs 5.0.0、@formkit/auto-animate 0.11.0、lottie-web 5.13.0、three 0.187.0、@react-spring/web 10.1.2、@theatre/core 0.7.2、tsparticles 4.6.0、pixi.js 8.23.0、tailwindcss 4.3.5、lucide 1.86.0、@tabler/icons 3.55.0、echarts 6.1.0、chart.js 4.6.2、mermaid 12.4.1、@iconify/iconify 3.1.1、@radix-ui/react-slot 1.5.0、@playwright/test 1.65.2、@playwright/mcp 0.0.86、lighthouse 13.7.0、web-vitals 6.2.3、sharp 0.35.6、vite 8.4.1、@axe-core/playwright 4.14.1。

功能冒烟（非仅解析）：marp/slidev/vite 的 --version 均正常；PptxGenJS 实测生成了一个 44KB 的 .pptx；Sharp 实测加载 libvips 8.18.8 成功。

### C. Playwright 浏览器二进制 → `~/.cache/ms-playwright/`

- chromium_headless_shell-1255 与 chromium-1255（Chrome for Testing 159.0.8154.6）均下载完成；
- 实测启动成功：无头 Chromium 打开测试页并读出标题（LAUNCH OK）。

---

## ② 本来就有（未重复装）

| 项目 | 状态 | 验证依据 |
|---|---|---|
| anthropics PPTX Skill（清单第 1 项） | 已在 `~/workspace/custom-skills/pptx/` | 目录与 skill.yaml 在位 |
| python-pptx（清单第 3 项） | 系统 Python 已装 1.0.2 | `python3 -c "import pptx"` 输出 1.0.2 |

## ③ 跳过 / 未完整（附具体原因）

| 项目 | 结论 | 原因 |
|---|---|---|
| Presentation Kit 内的 pptx 子技能 | 跳过 | 与已装的 Anthropic 官方 pptx 技能同名同域，装入会冲突/覆盖官方版，故保留官方版 |
| Awesome PPT Skill 的 resources.md | 不安装 | 是资源链接清单，不是可安装的技能格式；仓库内真正的技能 ppt-design 已装（见 ①） |
| Shadcn UI（shadcn-ui/ui） | 不全局安装 | “按项目复制组件源码”体系，没有全局安装的意义；要用时在具体前端项目里按官方 CLI 引入 |
| Radix UI（radix-ui/primitives） | 不整包安装 | 同上，组件按项目引入；仅装了代表性基础包 @radix-ui/react-slot 1.5.0（已含在 ①B 验证名单内） |
| Playwright `--with-deps` 系统依赖步骤 | 未完成（不影响使用） | `apt-get update` 在本机 apt 源上卡死逾 10 分钟后终止；改为只下浏览器二进制，已全部到位且实测可启动，说明所需系统库本机已有 |
| 清单中其余未点名项 | 不在本轮范围 | 本轮按派工单执行 A/B 两类指定项；清单其余条目（如各家零散仓库）未逐项派工，不在此虚报 |
