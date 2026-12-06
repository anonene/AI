# Web/PPT Toolkit

「39 个 GitHub 项目」清单中库与工具类包的本地安装工程（2026-12-03 装）。
验证方式：`node verify.mjs` 逐个 require/import 解析 + 读取 node_modules 版本；CLI 类另跑 --version；PptxGenJS/Sharp 另做功能冒烟。

## 已装包与版本（全部解析验证通过）

| 包 | 版本 | 用途 |
|---|---|---|
| pptxgenjs | 4.0.1 | 生成可编辑 PPTX（冒烟：成功写出 .pptx） |
| @slidev/cli | 53.2.1 | Slidev 演示（--version 通过） |
| @marp-team/marp-cli | 4.5.1 | Marp Markdown 幻灯片（--version 通过） |
| reveal.js | 6.0.2 | Reveal.js 网页演示 |
| motion | 14.14.0 | Motion 动效 |
| gsap | 3.15.1 | GSAP 动画 |
| lenis | 1.3.30 | Lenis 平滑滚动 |
| animejs | 5.0.0 | Anime.js 动画 |
| @formkit/auto-animate | 0.11.0 | AutoAnimate |
| lottie-web | 5.13.0 | Lottie 播放器 |
| three | 0.187.0 | Three.js 3D |
| @react-spring/web | 10.1.2 | React Spring |
| @theatre/core | 0.7.2 | Theatre.js 动画编排 |
| tsparticles | 4.6.0 | tsParticles 粒子 |
| pixi.js | 8.23.0 | PixiJS 2D WebGL |
| tailwindcss | 4.3.5 | Tailwind CSS |
| lucide | 1.86.0 | Lucide 图标 |
| @tabler/icons | 3.55.0 | Tabler 图标 |
| echarts | 6.1.0 | ECharts 图表 |
| chart.js | 4.6.2 | Chart.js 图表 |
| mermaid | 12.4.1 | Mermaid 图示 |
| @iconify/iconify | 3.1.1 | Iconify 图标框架 |
| @radix-ui/react-slot | 1.5.0 | Radix 基础包（代表） |
| @playwright/test | 1.65.2 | Playwright 测试 |
| @playwright/mcp | 0.0.86 | Playwright MCP |
| lighthouse | 13.7.0 | Lighthouse 性能审计 |
| web-vitals | 6.2.3 | Web Vitals 指标 |
| sharp | 0.35.6 | Sharp 图像处理（冒烟：libvips 8.18.8 加载成功） |
| vite | 8.4.1 | Vite 构建（--version 通过） |
| @axe-core/playwright | 4.14.1 | Axe 无障碍测试（Playwright 集成） |

## 未全局安装（体系原因）

- **Shadcn UI / Radix UI**：属于“按项目复制组件源码”的体系，没有全局安装的意义；Radix 仅装了代表性基础包 `@radix-ui/react-slot`（见上表）。需要时在具体前端项目里按官方方式引入。

## Playwright 浏览器二进制

已装（`~/.cache/ms-playwright/`）：chromium-1255 与 chromium_headless_shell-1255（Chrome for Testing 159.0.8154.6），实测无头启动并渲染页面成功。
注：`npx playwright install --with-deps chromium` 的 apt 系统依赖步骤因本机 apt 源卡死未完成；只下二进制的路线已走通且可正常启动。详见 INSTALL_REPORT.md。
