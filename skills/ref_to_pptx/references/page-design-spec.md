# Executable page design for demanding references

Read this when a reference-led task depends on expressive typography, cutouts, layered backgrounds, dense pictures, or close composition fidelity. A vague theme paragraph is not an executable page design. Detail should resolve the page's real decisions, not meet a word quota. Ordinary simple pages can be concise; a complex artistic page usually needs several blocks and a measured relationship map.

## Select detail by the page’s job

A scientific evidence page usually needs `claim_and_evidence` (which result supports which statement, with figure/page locator), `figure_integrity` (axes, units, scale, conditions, legends, errors, crop exclusions and image protection), and `reading_hierarchy` (comparison order, panel labels, explanatory emphasis and readable figure size). It does not need decorative background or lighting sections. Keep user-provided data and figure meaning unchanged. A normal business page may need only the common reference/spatial/failure fields plus relevant type and evidence details.

An artistic cover may need `type_system`, `background_and_light`, `asset_decisions` and `adaptation` in addition to the common fields. A mixed deck selects differently for each page. Choose based on the visual/material role, not the user’s discipline: a scientific talk can have a restrained artistic cover, and a promotional deck can contain protected evidence. Do not add “not applicable” sections just to satisfy an artistic checklist. Simple edits retain the existing source and need no full study rewrite.

## Reference study before making assets

Select the exact reference slide or contact-sheet crop, excluding the mockup frame. At thumbnail size identify visual weight and dense/quiet regions. At full size inspect small writing, image boundaries, texture scale and layering. Save those source observations in the [reference catalogue](reference-analysis.md#build-a-reference-catalogue-that-planning-can-actually-use) by reference ID. Record measured values separately from estimates. In the new page's outline, cite the relevant source observation and then specify the new composition. Coordinates for the new page answer a different question from measured proportions of the reference. For an expressive artistic page, select the applicable sections below under `design.study`. These are not a universal seven-part form:

1. `reference_breakdown`: identify the specific reference and explain how it works. Record the dominant forms, position, crop, division lines and approximate occupied areas. Describe how text, light and imagery distribute weight across a poster. On an information page, describe how the audience finds the theme, evidence and secondary details. Name the two or three relationships whose loss would make the remake fail.
2. `spatial_map`: a table or precise prose for each meaningful block: actual content/asset, approximate x/y/width/height as canvas percentages, visible edges, alignment partners, breathing room and intentional overlap. Set minimum separations where they matter. Keep estimates revisable after the pilot.
3. `type_system`: turn the [observed typography](typography-and-image.md#extract-the-references-decisions) into an executable plan using the actual new words. Map each relevant role to the permitted face or chosen substitute, weight, style, size, ink, line count and width, tracking and leading where they matter, and its baseline or visual anchor. Specify script-level choices where Chinese, Latin and numerals need separate treatment. Name the shared role where applicable and record [this page's actual font review](typography-and-image.md#在现有大纲记录试排与逐页结论). Explain which typographic relationship the page preserves or adjusts. Test the longest or most delicate strings, the line breaks and the image edge or quiet zone.
4. `background_and_light`: translate the consequential parts of the [observed background](reference-analysis.md#recover-a-layered-background-when-it-carries-the-composition) into a buildable plan. Name the fill or actual authorized asset for the base, the planned crop or anchors, and each consequential layer above it in paint order. Specify its coverage, material or motif scale, fade direction and endpoints, tonal range, and protected reading area near text or evidence. Mark observed values separately from new settings. Explain which relationships carry over, which change for the material, and what test will decide. One short line can describe a verified flat ground. Keep separate layers for effects that need independent editing.
5. `asset_decisions`: identify the candidate assets and why their silhouette, view, lighting and negative space fit. State reuse/crop/edit/generate separately, the user instruction permitting treatment, protected details, original/derivative relationship, and fallback if the fit fails. A product jar is not an interchangeable substitute for an upright figure.
6. `adaptation`: say what must remain, what can move or change with the new content or aspect ratio, and why. If the canvas widens, trace how the eye enters the original, which group it finds next, and where it pauses or goes for detail. Point to the actual horizontal arrangement and the cues that preserve each transition, such as an image edge, a shared axis, a shift in scale or contrast, or a gap between information groups. The quiet area can change shape or location when it still serves its reading purpose, and grouped items can move together when their association stays clear. A close recreation should not be excused as loose inspiration after failure.
7. `failure_checks`: concrete visual failure conditions and how to inspect them in the pilot and actual PPT: title detached from subject, text block too dispersed, light inconsistent, background too flat, image proportion altered, loss of crop, or key figure hidden. Include only risks actually present.

For a new deck with a demanding reference, set `brief.design_protocol` to `reference-detail-v2`. Record the actual source observations in `reference_selection.observations`, keyed by the IDs in `reference_selection.pages`. Write which part of the original you saw and how the visible elements relate. A locator gives the file and slide or crop; the observation gives the relationship. For example, an observation for `A4` can specify that a caption starts at the left edge of a recessed doorway and occupies three short lines across its shaded half. Reference the relevant ID from `reference_use.pages`. A page extending the deck's established style can inherit it with `mode: extend` and an empty list. At least one actual reference anchors the deck.

Declare only the applicable `design.study_required` fields. Every detailed page has `reference_breakdown`, `spatial_map` and `failure_checks`. Use `reference_breakdown` to explain the source relationship selected for this page and `adaptation` to explain how that decision changes with the new content. `plan_project.py write` includes the original-page observations and new page designs in separate sections of the outline. It rejects missing observations for cited pages and identical text in different required study fields, disregarding whitespace changes. Judge specificity by opening the reference and checking the described crops and relationships.

Keep the existing protocol on local repairs unless the reference and design really need a new study. `reference-detail-v1` and older plans remain readable. Label a study reconstructed from an existing deck with its real timing.

## Carry selected image treatments into the outline

Start from the actual treatment recorded in the [reference study](reference-analysis.md#inspect-image-treatments-before-deciding-what-to-reuse). For each treatment relevant to the page decision, name whether the new page uses it, adapts it or leaves it out, and give the reason in `asset_decisions` or `background_and_light`. An observed technique is a design option. Choose it when the new material and reading task can support its purpose.

- **Shared source with several windows:** identify the one authorized source image and the part shown in each window. Specify frame sizes and positions, their spacing or stagger, and which features must stay continuous or separately visible. If independent images or a full image work better for the evidence, document the change in the reading relationship.
- **Overlay:** identify the area it covers, its order relative to image and text, color, direction or fade range, and relative strength. Specify proposed settings when helpful, keeping them distinct from observed source values. State the check for what must remain legible or visible, including the lightest section under the text and any subject contours the overlay could obscure.
- **Scientific evidence:** use the authorized original figure or a safe, traceable crop. Keep essential labels, axes, legends, scale, and encoded values free of overlays or tonal treatment. If a technique would obscure or misrepresent the evidence, adapt the text area or leave the treatment out.

Carry the decisive visual test into the existing `failure_checks` or `composition_check`. The reference study retains the observed treatment even when the new design omits it.

For each relationship needed for fidelity, carry the original reference region, the interaction of layers or image features, the relevant area of the new slide, and a visible reason to reject it into that test. Keep the reference observation distinct from the proposed settings. Use the same target ID for the corresponding similarity item in the pilot. If two areas can fail independently, such as an edge blending into the ground and a separate contact shadow, give each its own test. The reviewer checks the original against each critical criterion before the trial is scored.

## 为复杂画面记录关键图层

当海报感来自几个部件一起作用时，在可选的 `design.layers` 按从底到顶的顺序记关键图层。辨认这一片实际看见的形状、边缘、光影或材质，指出它和哪一层相接或遮叠。把实现方式写在新页面的计划里。只有成品截图时，看不见的底层可以标作推测。

例如封面由纸底、下缘影子、裁过的林景、上缘淡雾和文字组成。下缘影子托住图窗，需要跟着图窗轮廓。雾沿上缘融进纸底，需要核对渐隐时仍留下哪些树冠。标题落在深林时，检查明暗交界与字组的距离。三种关系可对应三个独立的验收目标。局部位置用实际参考量，制作设置由新稿的材料和字数决定。

```json
"layers": [
  {
    "id": "forest-fade",
    "reference_region": "封面图窗上缘与米色纸底交界",
    "observed": "浅雾融进纸底，上缘只在右侧低处露出树梢。",
    "build": "林景沿同一图窗裁切。上方叠局部渐隐，渐隐停在标题背后的深色树冠之上。",
    "carrier": "native",
    "targets": ["mist-to-paper"]
  }
]
```

每层说明本次怎么做，并用 `carrier` 写明交付方式。 `text` 是可改字的文本，`native` 是可编辑形状或对象，`picture` 是可独立移动或换图的图片。真实照片和复杂纹理留独立图片层时，在 `build` 写清需要单独更换的部件。涉及原参考时同时记录 `reference_region` 与 `observed`。用现有样式目标 ID 把单层或层间关系连到[局部对照](style-fidelity.md#局部对照关键区域)。把同一位置带到实际 PPTX 渲染验收。图层数量随画面变化，以能解释和检查这页为准。

## One current decision, not several versions of it

Keep each design decision in one authoritative place and refer to it from other sections. The outline is not ready if its type specification names one family/size while its finish notes or spatial map prescribe another. Before building, cross-read the actual copy, reference ID, selected asset, type roles and visible bounds for contradictions. After an intentional design revision, replace the affected obsolete decisions; append-only corrections leave the author with competing instructions. Preserve history in the revision record, not in the active page specification.

Repeated prose does not add detail. If a purpose, reading order, adaptation and finish plan all repeat “large product below a title”, the unresolved questions remain: which product property is the picture proving, why this viewing angle, what defines the title's optical weight, and what would make this page fail? Resolve only the questions relevant to that page. Do not expand a simple scientific page with artistic fields to imitate the length of a complex cover study.

## Asset fit before visual polish

When supplied content must be used, inventory it first: subject bounds, crop room, resolution, angle, embedded writing, light and evidence role. Keep its identity and protected information. Prefer unchanged placement or native cropping when adequate. If an authorized local edit is needed, name the edit and protected region; preserve the original, inspect the derivative side by side and record the change. Generative edits can alter fine details; use an unchanged foreground with a separate new background when those details must stay exact. If that cannot meet the requested effect, ask about the concrete tradeoff before replacing the user's subject.

Choose generation only for an authorized missing asset, background or concept. A request to improve the supplied photograph does not authorize replacing it with an unrelated newly generated subject. Permission to create a background does not authorize repainting an experiment, product feature, face, inscription or architectural structure. The applicable host image tool governs the editing method.

## Pilot review that can fail

For a sparse or asymmetric page whose balance depends on a subtle background, use the [visual balance check](visual-priorities.md#判断安静的一侧有没有失重). Put its clearest failure condition in the existing `design.study.failure_checks` or `design.finish_plan.composition_check`. Compare the reference and the actual rendered slide at thumbnail and presentation size. Test the quiet reading zone, the important edge and the fade at their actual positions. If export flattens a defining texture, shows a hard boundary where the reference fades, or makes the background compete with a primary element, repair the responsible layer and re-render.

Before scaling, compare the hardest relevant page with the selected reference at the same apparent size and inspect its small copy at full size. Describe losses before strengths. Check the measured map, actual words, silhouette, text/image relation, background density and edit boundaries. If a core relationship fails, repair the asset or composition that caused it. Do not add decorative objects to compensate, waive the target, or clear the review because every expected object exists.

Keep each page's decisions in its own study when scaling. Reuse style rules and tools, not copied descriptions or the whole layout. Record an unresolved loss as failed and stop propagating it. Use the final PPT render to check shape fill, crop, text metrics and editable layers; HTML success does not prove export fidelity.
