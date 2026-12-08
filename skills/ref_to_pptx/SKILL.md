---
name: ref-to-pptx
description: Create or revise editable PowerPoint presentations from a slide screenshot, PDF, PPTX, or a brief without a visual reference. Adapt layouts to the content, preview in HTML, export editable PPTX with PPT Master, and verify the exported slides.
license: MIT
---

# Ref to PPTX

Build each page around the actual content in a coherent visual language. A supplied reference governs the visual choices the user selected. For first-time setup or dependency errors, run `python scripts/setup.py --check` from the Skill directory and follow the [installation guide](README.md#安装). Use the Python interpreter reported by setup for subsequent Python commands.

## 用户偏好：视觉效果优先

- 海报、展示型 PPT 和视觉参考改编，以实际渲染效果为首要目标。可编辑性居次。只有能达到所需效果时，才用普通活字或原生形状承接关键字样和叠放。
- 定制字形、跨行笔画或纹理入字对参考效果有影响时，试做独立艺术字层。用户明确指定生图时采用图像生成，逐字对照标准字形，检查关键笔画、边缘、透明度和与实图的叠放，再看整页实渲。用户明确要求逐项可编辑的对象仍按其要求处理。

## Start here

- Use the user's requested work directory. Otherwise [create one work subfolder](references/runtime.md#默认工作目录) under the active project root or current working directory. Keep sources and versioned reviews together and resume from that folder.
- For a **new deck or substantial visual repair**, follow the stage table below. Use the agreed brief, actual references and full delivery scope. Read the current stage and its applicable references, then hand off the saved decisions and exact local evidence.
- For a **local edit**, reuse current SVGs, assets, notes and accepted decisions. Follow [revision and review](references/revision-and-review.md), reopen affected checks, and verify the full-deck overview.
- To **fill a designated editable template** or continue a file changed in presentation software, use the [native template workflow](references/local-template.md). Use the [page prototype library](references/page-prototypes.md) when the brief supplies no reference or a specific missing layout needs a supplement.

## Production stages

| Stage | Required work and handoff |
| --- | --- |
| [Reference and content](references/stage-handoff.md#一原图与调研) | Inspect the actual selected pages and establish content evidence. For a required visual reference, the independent subagent first sees the brief and original, locates defining visual relationships, and records pass and return conditions. Approve the original study and applicable research before outline or layout decisions. |
| [Page plan](references/stage-handoff.md#二逐页设计) | Pass the outline preflight. Save the visual specification, exact page roles, copy, assets, density and reference links in the full plan. Map each distinct reference treatment to a representative page and obtain independent plan approval. |
| [Single-page trials](references/stage-handoff.md#三单页试排) | Preflight each representative page before creating its artwork, font samples, SVG or preview. Use actual content and inspect both the HTML and the exported slide. The independent reviewer gives a result for each applicable reference criterion. |
| [Expansion and delivery](references/stage-handoff.md#四扩稿与交付) | Obtain the current independent expansion approval where required. Carry tested treatments to their applicable pages. Compare each page at full size and the sequence together, then deliver the actual verified PPTX. |

Run [the stage preflight](references/runtime.md#动手前检查制作阶段) before writing the outline, starting a pilot, or building the remaining pages. Start local generators through `authoring_gate.py run`. Run the applicable check immediately before direct image tool calls. A returned or pending review stays in that stage. Keep [the subagent's complete original report for every round](references/runtime.md#逐轮评审存档和扩稿放行) together with the current source and render evidence.

## Delivery rules

- Protect supplied evidence and retain asset permissions. For [AI treatment of a real subject](references/image-selection.md#现实对象的-ai-处理从实拍底图开始), supply a permitted actual photo of that subject to the editing tool.
- Keep ordinary text and required data, charts and diagrams editable. Preserve custom display lettering as a separate replaceable layer where needed for the requested visual result. Export with official PPT Master 6.9.0 or later and inspect the actual output. Add a lower-right slide number only on explicit user request.
- Deliver the PPTX, outline and readable source record, with the relevant [font-saving reminder](references/runtime.md#font-saving-reminder-at-delivery). For research, citations go in that source record by default. Keep process, evidence provenance and unrequested defensive copy off the slide. [Delivery details](references/stage-handoff.md#四扩稿与交付)
- Keep private references and extracted materials in the local project. For reusable publication, follow [privacy and attribution](references/privacy-and-attribution.md) and audit pixels, metadata and text.
