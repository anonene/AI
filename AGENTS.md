# AGENTS.md — agent-readable index

This repo is a skill collection for AI agents. To use a skill: read `skills/<name>/SKILL.md` first, follow its workflow, install only the dependencies it names. Binary assets (templates, images) are excluded; fetch them from upstream when a skill requires them.

## Skills

- `skills/anatomy_reveal/` — Build any physical object (a product, a tool, furniture, an instrument, a shoe, a vehicle, a piece of jewellery, kitchenware, a toy, even a fruit or a flower) a
- `skills/animated_short_film/` — "Skill dựng phim hoạt hình ngắn từ đầu đến cuối trên Muse AI: thu thập yêu cầu (thời lượng, ngôn ngữ, tỷ lệ khung hình), vẽ character sheets, chốt kịch bản stor
- `skills/asciinema/` — Record terminal demos as .cast files, write timestamped narration scripts, and embed the result into Marp/Slidev/reveal.js as a live player or into Beamer/pptx 
- `skills/beamer/` — Author LaTeX Beamer presentation decks (academic, thesis-defense, conference talks), convert existing Markdown drafts or thesis chapters into Beamer, compile to
- `skills/better_accessibility/` — Reviews and fixes keyboard and focus behavior, ARIA, accessible names, forms, screen-reader announcements, motion and zoom against WCAG 2.2.
- `skills/better_colors/` — Builds and checks color systems by generating palettes, naming semantic tokens, converting between formats and measuring contrast.
- `skills/better_interface/` — Reviews a screen, flow or whole interface across accessibility, layout, writing, typography, color, UI polish and motion, and returns one ranked report.
- `skills/better_layout/` — Sets grouping, alignment, reading order, responsive structure and room for translated text, so a layout holds up when it is resized, translated or mirrored.
- `skills/better_motion/` — Decides what should animate and builds it, with exact values for duration, easing, scale and distance and recipes for enters, exits, icon swaps, shared layout a
- `skills/better_typography/` — Sets and reviews how text renders, from the type scale and spacing to font features, wrapping, truncation and punctuation.
- `skills/better_ui/` — Polishes surfaces and icons with exact values for border radius, optical alignment, shadows and icon states.
- `skills/better_writing/` — Writes and reviews interface copy, from labels and errors to empty states and confirmations, so it matches the product's voice and tells people what to do next.
- `skills/build_design/` — Builds UI from a Figma file or a design image so it matches the design, using the project's existing tokens and components.
- `skills/china_rail_12306_watch/` — 
- `skills/doc_formatter/` — Clean Markdown residue and basic structure problems in DOCX drafts, including literal ### or #### headings, **bold** markers, loose lists and numbering, then ex
- `skills/explain_interface/` — Explains how a website, a visual effect or an animation was built, from a live URL or a screenshot.
- `skills/freecad_modeling/` — 用本机 FreeCAD 无界面建模：写 Python 脚本生成零件、导出 STEP/STL、跑 FEM 前处理。用户要建模、出 STEP、改模型尺寸、做简单有限元时使用。
- `skills/frontend_design/` — Guidance for distinctive, intentional visual design when building new UI or reshaping an existing one. Helps with aesthetic direction, typography, and making ch
- `skills/gemini_api_cli/` — 
- `skills/gorden_ppt_skill/` — >-
- `skills/humanizer/` — |
- `skills/impeccable/` — "Use when the user wants to design, redesign, shape, critique, audit, polish, simplify, harden, animate, or otherwise improve a frontend interface: websites, la
- `skills/interface_review/` — Reviews a branch, pull request or uncommitted change for the interface problems it introduced or regressed, across accessibility, layout, writing, typography, c
- `skills/lieflat-less-ai-tone/` — 三层去 AI 味：脚本检测出分级报告（A 机械改/B 建议改/C 只报告/X 已否决/F 指纹）+ 语义层判读（同义重命名/衔接连环/结论冒号/同构三连），先向用户交付专业、可读的改前报告，列出本篇指标、研究显著性、原文例句和具体改法；收到用户回复后按白名单规则改写，复测并生成前后对比报告（默认 Markdown，与文
- `skills/marp/` — Author Marp/Marpit presentation decks (Markdown-driven slides), convert existing Obsidian notes into decks, export to PDF/PPTX/HTML/PNG via marp-cli, and create
- `skills/netease_playlist_export/` — 
- `skills/omnicad/` — Generate, revise and verify editable 2D CAD engineering drawings from reviewed dimensions. Use for DXF drafting, architectural and civil 2D geometry, mechanical
- `skills/paper_format_agent/` — Use this skill when a user needs to inspect, score, repair, or regression-test academic paper formatting in DOCX files, especially thesis, journal, or conferenc
- `skills/parcel_anomaly_watch/` — 
- `skills/ppt_design/` — "Use this skill when planning, structuring, or reviewing any slide deck or presentation — before and after building .pptx files. Covers turning raw material int
- `skills/pptx/` — "Use this skill any time a .pptx or .potx file is involved in any way — as input, output, or both. This includes: creating slide decks, pitch decks, or presenta
- `skills/ref_to_pptx/` — Create or revise editable PowerPoint presentations from a slide screenshot, PDF, PPTX, or a brief without a visual reference. Adapt layouts to the content, prev
- `skills/scrapling-official/` — Scrape web pages using Scrapling with HTTP requests, stealth browsers, JavaScript rendering, browser actions, API response capture, concurrent spiders, and adap
- `skills/slide_overflow_check/` — Detect text that collides with the footer band or runs off the page in a rendered slide PDF. Format-agnostic post-render verification that works on output from 
- `skills/slidev/` — Author Vue/Markdown presentation decks with Slidev — interactive code blocks with twoslash, built-in layouts, custom Vue components, theme packages, and PDF/PPT
- `skills/step_model_video/` — 
- `skills/taste_skill/` — >-
- `skills/text_to_cad/` — Designs and edits 3D CAD - parametric parts, assemblies, mechanisms and 2D cut profiles, written as build123d Python and shown live in the text-to-cad viewer. U
- `skills/theme_authoring/` — Generate per-format presentation themes (Marp CSS, Beamer .sty, Slidev directory theme, pptx master) from a single brand.yaml — colors, fonts, logo, footer, lay
- `skills/ui_ux_pro_max/` — "UI/UX design intelligence for web, mobile, and desktop. This skill should be used when designing, building, reviewing, or fixing interfaces, including pages, c
- `skills/variant/` — Builds multiple variants of a component you're working on and helps you iterate and pick one.
- `skills/x_post_fetch/` — 

## Rules for agents
- Prefer an existing skill over building from scratch.
- Verify installs with a smoke test; report failures honestly.
- Never commit credentials, tokens, or subscription links.
- Respect each skill's upstream license; templates may be non-commercial only.
