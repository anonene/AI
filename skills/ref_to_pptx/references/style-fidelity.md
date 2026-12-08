# Preserve the reference's design relationships

Use this for reference-led design, before the pilot and again while inspecting it. The default task is one coherent reference-led deck. A multi-style capability showcase is a separate user request, not the default behavior.

## Identify the decisions that carry the style

Find the few concrete relationships that make the reference recognizable. Color and font names alone are insufficient. Look for subject scale and silhouette, where image boundaries meet whitespace, crop and focal direction, how type attaches to or avoids a subject, contrast between display and marginal text, material treatment, layering, and the sequence of dense and quiet pages. Select what is actually present; do not impose this whole list on every reference.

Apparently simple pages may depend on precise crop, optical spacing, controlled asymmetry, weight contrast and one carefully chosen image. Preserve that precision. Complexity is not a quota of objects, effects, textures, fonts or photographs. Adding decoration does not repair a lost relationship.

Write project-specific `style_targets` in the profile. Each target needs a stable `id`, a reference region, an observable relationship and the page numbers where it must be tested. Use specific language: “the building silhouette enters the title's whitespace, while the small vertical note follows its edge” is assessable; “premium and sophisticated” is not.

Distinguish the recognizable design rule from the source's particular expression. Compose new words and use authorized new subjects. Changing the topic does not itself justify changing every proportion. When new content changes the number or orientation of pictures, preserve hierarchy and image/type logic while adapting the composition. Keep private reference pixels out of public outputs unless separately authorized.

For a close reference-led remake, write a measured relationship sketch **before selecting assets**: approximate dominant-image bounds and silhouette, dividing edges, title center and relative scale, body-block bounds and line density, foreground/background depth, and major light/dark areas. Measure in fractions of the reference canvas, stating estimates. Identify which relationships must survive and which may change for the new content. In a freely inspired synthesis, record the smaller set of relationships actually requested instead; do not impose pixel matching on every task.

Material selection must fit this sketch. A round product jar cannot preserve the angular human silhouette and bottom bleed of a figure-led composition merely because both can be cut out. Three disconnected photos do not preserve a single continuous photographic ribbon. A pale wall with leaf shadows does not reproduce a medium-toned fibrous paper field. Replace a structurally unsuitable asset before refining typography around it.

## Resolve the intended relationship to the reference

Record `reference_mode` as `single` (one governing visual language), `synthesis` (a coherent original language informed by several references), or `showcase` (distinct series explicitly requested by the user). Several reference files do not imply a showcase. A synthesis must retain selected expressive decisions rather than reducing all references to their least distinctive common denominator.

## Extend a sparse reference into a page family

One supplied layout is a sample of the visual language, not a compulsory master for every page. Separate invariants (type relationships, image treatment, edge language, color roles and characteristic whitespace) from variables (figure count, orientation, hierarchy, reading direction, text amount and page job). Record measured observations separately from inferred extension rules in the working profile.

Inventory the new content before selecting layouts. For each page, identify its actual relationship: one subject with explanation, equal comparison, whole/detail, sequence, evidence, or closing. Choose a composition that expresses that relationship while retaining the invariants. One landscape photo becoming four figures may require unequal tracks for whole/detail or a shared-scale grid for comparison; preserve the reference's visual language instead of copying its original column count.

With few references, test an adapted content page that meaningfully differs from the supplied layout when the material calls for it. Inspect the reference and the family overview: do they share a recognizable character, and does each composition fit its content? Avoid both repetitive A-layout reskins and unrelated-looking pages. Repeated page jobs may legitimately reuse a layout; do not impose a minimum number of layout types or prohibit adjacent repeats.

With a diverse reference deck, inspect its existing families first and reuse/adapt them before inventing new ones. When an exact-layout instruction is explicit, follow it. With a single screenshot, derive additional compositions honestly; do not claim that inferred pages were present in the source. Optional per-page working fields: `page_job`, `content_relationship`, `layout_family`, `preserved_anchors`, and `adaptation_reason`.

## Test the hardest representative page

Make this a **loss review**, not an inventory of features already present. A pilot can contain a serif, a cutout and a texture while losing the reference's compact annotation block, subject-bound title and generous quiet field. First describe those relationships in the reference; then inspect the result at the same apparent page size. List what became weaker or disappeared. A valid package and a fluent paragraph praising the result are not reasons to clear a missing defining relationship.

Before scaling, inspect a representative content page and any cover whose visual logic is materially different. Compare against the reference at matching apparent size. Ask: Where does the eye enter? What carries the visual weight? Which edges, crops and text/image relationships make the composition work? Did the new page retain these in an appropriate form? Is meaningful small text positioned with the same care as the large subject?

If a reference-defining relationship has disappeared, repair it before producing the rest. Retaining the palette while replacing all image integration with plain rectangular photo rows is a failed interpretation when integration was a core target. A plain photo row is appropriate when that is the reference's grammar or the content needs it and the adaptation preserves the intended character.

Record each target as `retained`, `adapted` or `failed`, with the inspected page and a concrete observation. An `adapted` result explains what changed for the new content and how the core relationship survives. Generic praise, a geometric pass, or a higher element count is not style evidence. Required targets marked failed block export.

### Calibrate the judgment, not the wording

A content-based reason establishes why a change may be necessary; it does not establish that the new design works. Compare the same property in both images and test the proposed adaptation against the target written before authoring. These are diagnostic examples, not mandatory slide designs:

| Insufficient reason for passing | What remains to be judged |
|---|---|
| “Both use a black field, a large product and a short title.” | Does the new silhouette, crop, material contrast and title weight produce the intended focal hierarchy? A bulky, strongly patterned subject can defeat a restrained composition despite matching those three ingredients. |
| “The new product has depth, so this angle is an adaptation.” | Is that angle required to communicate a feature, and does the resulting visual mass still support the text/space relationship? The subject change is a constraint, not an automatic exemption. |
| “The summary has seven rounded panels with varied sizes.” | Do those panels express distinct, substantive messages through appropriate image, number, diagram or text treatment? Resized photographs with repeated captions may lose the source's hierarchy. Do not fabricate metrics merely to imitate it. |
| “The family name matches and every word fits.” | Compare actual rendered glyph weight, width, punctuation, line density and placement, including the exported CJK face. Font metadata alone cannot establish the same typographic character. |
| “The four research panels form a neat grid.” | Are the intended comparisons, scales, labels and explanation-to-figure relationships preserved? Extra texture or dramatic lighting would not repair a loss of evidence. |

Record the largest remaining mismatch before deciding a verdict. An acceptable difference must preserve the selected relationship or meet an explicit changed requirement. If the discrepancy defeats that relationship, retain it as a failure even if the new composition has other strengths. Do not soften the target after seeing the result. If the target itself was wrongly chosen, reopen the design decision and retest; do not present that as successful fidelity to the original target.

Use the relationship sketch in that assessment: compare the reference and output at the same apparent size, including the **distribution** of quiet and dense areas. Do not approve a page just because it contains a wave, a cutout, a serif or textured paper. If the user rejects its fidelity, record the concrete loss and revise the matching source; do not preserve an earlier pass by relabeling the result as an adaptation. Any change to the requested fidelity is a user decision.

## Version-bound review

New reference-led projects use `review_protocol: "reference-pair-v1"` (set by initialization). After the HTML passes, create a private comparison board with `python scripts/style_review.py compare --out <build> --reference <image> --page 1`. For a portfolio contact sheet, add `--crop X Y W H` to select the actual slide, excluding the surrounding mockup. The tool pairs that reference with the current rendered page at equal apparent canvas size. Inspect the pair for composition and the full-size originals for small type. These review images may contain private references; they are not public slide assets. Existing projects can opt into this protocol when their reference interpretation needs revision.

Record each target only after comparison. A result observation must say how it relates to the reference, an adaptation needs a content-based reason, and `remaining_gaps` lists missing defining relationships. An empty list means an actual loss review found none; it must not be prefilled as an approval shortcut. Unresolved gaps block export even when `status` says `adapted`. Record ordinary differences that preserve the design's purpose in the adaptation reason, not as invented defects.

Example review input:

```json
{"targets":[{"id":"subject-type-space","page":1,"status":"adapted","reference_observation":"The reference gathers its short reading text beside the subject and leaves the opposite field quiet.","observation":"The wider new subject meets a compact annotation block at its left edge; the opposite field remains open.","adaptation_reason":"The new subject is wider, so the annotation becomes horizontal while retaining its proximity and secondary visual weight.","remaining_gaps":[]}]}
```

Run `python scripts/style_review.py record --out <build> --file <review.json>`. The exporter requires this assessment alongside ordinary visual review. It binds the review to the profile, target page's visual digest and exact screenshot bytes; changed targets or page pixels require renewed inspection. Unchanged representative pages can retain evidence when other pages change.

The script checks comparison evidence, explicit gap disposition and freshness; it cannot certify aesthetic quality. Failed targets and open gaps now also enter the durable findings ledger. Replacing this assessment with `adapted` and an empty gap list does not erase an earlier rejection; repair and explicitly resolve it against a fresh render using [runtime commands](runtime.md). The agent must actually compare and judge the images. Do not present this gate as an automated beauty score or a promise that every subjective preference has been anticipated. Preserve these working records outside the slides.

## 局部对照关键区域

整页查看构图和层级。对仅靠近看才能判断的目标，再截取对应局部，比如雾怎样碰到纸底、影子在哪段边缘托住照片、细标签跟哪条线对齐。在实际源图和试稿截图上分别量取范围，保持周围有足够上下文。每个目标在一张对照图里保留一个成对区域。

```json
{
  "regions": [
    {
      "target_id": "mist-to-paper",
      "relationship": "看浅雾在图窗上缘融入纸底的位置，以及树梢保留的范围。",
      "reference": [90, 130, 620, 160],
      "candidate": [115, 145, 630, 165]
    }
  ]
}
```

```sh
python scripts/style_review.py compare --out work/deck --reference private/reference.png --page 1 --regions regions.json
```

坐标为实际像素，顺序是左、上、宽、高。提供 `--crop` 时，`reference` 坐标从裁出的整页左上角算起。`candidate` 从当前 `screenshots/NN.png` 左上角算起。工具生成整页对照及 `region-NN-01.png` 等局部图，两边以各自整页宽度为基准等比例放大。审查回执会绑定这些图的哈希。用它判断相同的视觉关系在实际素材上是否成立，在 PPTX 渲染时复看对应区域。内容改编可以改变位置和轮廓，以预先约定的可见关系为准。

复杂海报字组的 `relationship` 写出具体的通过或失败判据，例如两列长短应分明，回锋应从图中缝隙穿过，或贴边说明仍须完整可读。用 `compare --regions` 做参考与当前 HTML 的成对图，再从当前 PPTX 实际渲染补同位第三幅。按画布比例和图像锚点取对应范围，保留周围的字与图，在相近显示尺度下并排看。把同一目标 ID、页和字组写进当轮的 `poster.detail` 或相关观察。有意遮挡应复核实际露出的笔画、图层顺序和必要文字的可读性。修稿后用当前版本裁图，局部仍有偏差时按实际现象登记及复核。
