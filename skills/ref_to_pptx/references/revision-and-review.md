# Revisions without redesign

## One source of truth

For an authored project, `project/svg_output`, `project/images`, `project/notes`, `style-profile.json` and `layout-contracts.json` are the source. HTML is a preview and PPTX is an exported result. For a presentation edited manually after export, the latest PPTX becomes the source and must enter official native editing. The wrapper detects an altered last-exported PPTX and refuses to overwrite it from stale SVGs.

Keep patches, visual comparisons and separately saved revisions in the project's [working subfolder](runtime.md#默认工作目录) by default. Use the existing build directory for refresh, validation and review records tied to that build.

Change only the necessary objects and their layout relationships. A text change may need a different wrap; a moved caption may require its group or text frame to move. It does not justify reinitializing all pages. Use a new filename for the revised PPTX and preserve the original.

```sh
python scripts/build_html.py --out work/my-deck --refresh
```

This refresh preserves SVG bytes, ordering, notes and assets. It repackages HTML and updates version hashes. It does not regenerate a layout from the preset.

## Version-bound patches

```json
{
  "base_digest":"Copy from the current build.json",
  "reason":"Update the title while retaining the reference style",
  "edits":[{
    "page":1,"id":"p1-main-title",
    "expect":{"text":"Current title"},"text":"Revised title"
  }]
}
```

```sh
python scripts/revise_project.py --out work/my-deck --patch patch.json --dry-run
python scripts/revise_project.py --out work/my-deck --patch patch.json
```

All old-value checks run before writes. Changes are backed up, and only listed pages are written. Plain text patches cannot silently replace rich color spans. Use explicit `runs`, or `lines` with `leading`. Keep data-pptx-frame and related converter metadata coherent with object geometry.

## 局部换图和试稿对比

用现有画布中的稳定对象 ID 指定要换的照片。可指定图片本身，或只包着一张匿名图片的裁切容器。核对原图 SHA-256 和新图 SHA-256，保留新图来源。路径相对于补丁文件。裁切需要调整时，把对应容器或图片的裁切属性列为同一补丁里的编辑。以下是完整补丁中的一条 `edits` 记录。

```json
{
  "page": 1,
  "id": "p1-cover-photo",
  "expect": {
    "image_href": "../images/old-asset.jpg",
    "image_sha256": "旧图的 SHA-256"
  },
  "image": {
    "path": "photos/forest-b.jpg",
    "sha256": "新图的 SHA-256",
    "source": "原图链接或本地来源，以及适用的许可"
  }
}
```

补丁验证通过后会写入项目内的图片和来源记录。已有详细大纲且新图改变了登记的素材或设计时，在补丁顶层以 `plan` 指明已经复核的新版计划 JSON，路径相对于补丁文件。该版计划必须和用途、素材许可及当前内容审核一致。保留旧资产，可能还有其他页引用它。

有明确参考时，用 `reference` 比较决定保真度的局部，如同一蒙版内的实图裁幅、上缘渐隐或下缘阴影。有多个设计方向时，用 `direction` 从同一封面和最难的一页起步。每个候选使用同样的页、文案和事实，实际取景或视觉处理可以不同。补丁只写准备比较或替换的对象。对比说明写出用户可以在图上判断的差异。候选用同一个 `base_digest`。

```json
{
  "mode": "reference",
  "title": "封面图窗试稿",
  "focus": "比较实际裁切中上缘雾与纸底的融合",
  "variants": [
    {"id": "forest-a", "label": "高处树冠", "reason": "标题下方保留连续深色树冠", "patch": "a.json"},
    {"id": "forest-b", "label": "雾中坡面", "reason": "图窗上缘渐淡，下缘保留深色", "patch": "b.json"}
  ]
}
```

```sh
python scripts/compare_trials.py create --out work/my-deck --spec trials.json --board work/cover-trial
python scripts/compare_trials.py apply --out work/my-deck --board work/cover-trial --selection choice.json
```

打开 `work/cover-trial/preview.html` 并排看实际页面。点「选择并保存」下载供第二条命令使用的 JSON。已知选择的 ID 时可用 `--choice forest-b`。生成预览时源稿保持原样。应用时会核对工程与候选版本，只把选定补丁写回源稿。工程或候选变更后，指定新的 `--board` 目录重新生成对比。应用后检查受影响页的 HTML 和实际 PPTX。

## Three checks owned by the agent

1. Geometry and fonts: run on every page after every refresh, including transformed bounds, containment, alignment cohorts, spacing, collisions and text-crossing lines.
2. HTML: inspect all pages initially. On a revision, inspect pending pages and the overall deck rhythm. Judge optical alignment, figure whitespace and density.
3. Actual PPTX: verify the exported package and compare each pending PPT render with its corresponding HTML page. Check what the audience can read and do in the final file. Review the exact items most likely to change on export, such as line wrapping, note references, crop, or symbol placement.

During both visual checks, use the authored page plan for the reading task and consult the original brief or evidence for key content. On a result page, find the claim, figure, condition and unit. On a classroom prompt, try the student response before viewing the explanation. On an image-led page, locate the subject and check how the real title and crop work together. Record the observation after viewing. When the user needs a particular edit to remain possible, try that operation on a copy in the available target app and describe the result accurately.

The gate binds the ordered render reports, current page evidence and review findings. A revision reuses existing observations only where they still match and are specific to the inspected page. Run finalization on the actual delivery file before handoff. The agent owns layout QA.

For a request such as “polish the other pages”, identify the settled pages by stable ID and save their last actual PPT renders before refreshing. If a retained page must look identical, compare decoded pixels before and after export at the same resolution, with the same app, fonts and render settings. Different PNG encodings can contain the same pixels. Inspect any difference, including changes inherited from a shared font or theme. With different render environments, report a visual comparison and its limits. For editable masters, check the affected text or picture objects separately when object behavior is part of the request.

Record the user's feedback at the level they gave it. “The remaining pages feel repetitive” establishes a sequence-level concern. Attribute a diagnosis such as “three pages reuse the same front view” to the agent after inspecting the sequence. Keep only identifiable defects in the findings ledger and decide each page's review outcome from its own render.

## Safe optimization

Retain the saved outline with the project. For changed facts, visuals, narrative or page order, update only the affected `project/plan.json` entries, regenerate the two readable documents with `plan_project.py write`, then refresh. Formatting changes do not require an outline rewrite. Plan changes are part of the build manifest but do not invalidate unchanged page pixels; material permissions are checked again at export. Older decks can receive a local fix without inventing a retrospective full outline.

HTML screenshots are reused only when page inputs, contracts, profile, browser/font measurements, checker versions and screenshot bytes match. PPT screenshots depend on the actual native slide, media, master/theme dependencies, renderer/fonts and screenshot bytes. Notes do not invalidate unchanged pictures, but exported notes and file hashes are still checked.

PPTX is still packaged completely by the official converter. That is not a redesign. Avoid fragile manual ZIP splicing merely to save packaging time. Speed gains come from retaining authored sources, editing a small set of objects and reusing proven unchanged renders.

## Common failures and their owning layer

| Symptom | Fix at the owning layer |
|---|---|
| Figure and prose look uneven despite equal y values | Inspect image whitespace and glyph bounds; align visible edges |
| Text is inside the slide but outside its module | Add the intended container contract; rewrite or restructure content |
| White text disappears at a gradient endpoint | Preserve a sufficiently dark endpoint; inspect actual contrast |
| Line crosses a navigation label | Separate line and label rows, or add an actual opaque plate |
| HTML is fine but PPT has corner text or collapsed frames | Inspect native extents and converter text metadata, then fix the source |
| A cutout is correct in HTML but its photograph shifts inside the PPT silhouette | Compare picture frame, source crop and visible geometry bounds. Use the converter's supported native crop representation to keep them consistent; zero-area registration points are not a verified fix. Re-render the actual target app. |
| A licensed display font works in HTML but becomes another CJK face in PPT | Inspect exported East Asian font mapping, not only installed fonts. Correct the specific mapping and verify the actual app render. |
| A small edit recreates the entire deck | Keep the project and refresh it; do not reinitialize |
| A “passed” record survives changed content | Bind reviews to source and screenshot hashes |
| Cache misses on every new process | Exclude transient environment paths; use stable font inventories |

New failures should produce a focused regression case, not an ever-growing universal restriction on design.

For native image silhouettes, a project may need an explicit source crop whose picture frame matches the visible silhouette bounds. Follow the installed PPT Master version's crop-wrapper contract rather than inventing unsupported SVG attributes. Nested crop SVGs remain part of the same slide; browser checks must select the outer slide SVG, not mistake every nested SVG for another canvas. Keep a rendered example that exercises the exact failed case.


## Preserve the full delivery scope

Before a revision, reconcile the latest request with the existing deck using stable page IDs. Record retained pages, replacements and additions in the working plan, and the expected final page count. A three-page repair plus one new cover is a four-page work subset, not automatically a replacement for the full six-page deliverable: the complete deck in that case has seven pages. Use the actual request to decide the arithmetic; do not hard-code these counts.

Render and deliver the full requested scope unless the user explicitly asks for a subset. State what each linked file contains. Validate the final page inventory against the user's request, not just against a newly shortened plan that has silently lost retained pages.

For planned new projects, bind the independent `delivery-scope.json` described in [runtime commands](runtime.md). For older projects, adopt it before changing the deck structure; a local spacing correction does not force migration. Preserve known rejected pages in the findings ledger until repaired or explicitly accepted, including when a replacement style assessment is recorded.
