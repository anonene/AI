# Production depth without a lower quality floor

Use this when planning a new deck, scaling beyond a pilot, or responding to a request for exceptional polish. There are two production depths: `standard` (默认) and `refined` (精修). Neither is a license to lose the reference's defining relationships. Do not create a third low-quality or fast mode unless a user explicitly requests a rough draft; label such an output as a draft, not the standard deliverable.

## Choose the depth from the brief

Default to standard. Explicit requests for a showcase, a reusable visual master, unusually fine craft or publication-level finish select refined. A deadline changes scope or the amount of bespoke exploration, not factual accuracy, editability, reference fidelity or final inspection. Do not repeatedly ask the user to choose a mode when their brief already establishes it. Do not silently downgrade later pages because the deck is long. If hard constraints truly conflict, explain the concrete scope tradeoff before proceeding with a lower deliverable.

Both depths require a saved page design, appropriate assets, the reference's core hierarchy and image/type relationships, checks across every page and inspection of actual PPT renders. Standard normally uses the best suitable supplied/licensed assets and a resolved composition without speculative alternatives. Refined additionally invests in bespoke assets where useful, authorized image integration, material and light direction, optical typography and targeted revision of weak pages. Refined does not mean more effects, and standard does not mean a generic grid.

Record `brief.production` with `mode: standard|refined`, `basis` and `review_protocol: per-page-v1`. Every page's `design.finish_plan` records four concrete decisions: `detail_focus`, `composition_check`, `image_integration`, `reuse_and_variation`. This is part of the saved outline. `image_integration` means the actual visual/material relationship: a scientific page can describe shared figure scale and protected annotations; a text-only page can describe type hierarchy; an artistic page may describe common lighting. It does not require an irrelevant lighting disclaimer. Do not add production fields to the visible slides.

For new outlines, set the optional `finish_plan.integration_label` to the meaningful label for that page, such as “图表保真与比较关系” or “视觉关系与素材处理”. Existing outlines retain their previous label unless edited; a runtime update must not invalidate an unchanged project's readable documents merely to rename a heading.

## 逐页设计密度和细节

新做的自定义稿在 `brief.production` 中加入 `"density_protocol": "page-density-v1"`，逐页填写 `design.density`。默认把信息和画面做充分。参考稿的正文密度、高低对比、注释和配图数量都从实际页面判断。采用参考前看整页和关键局部，尤其检查远看空净的区域近看是否有材质、叠色、光影或边缘细节。

| 页面 | 逐页计划怎么定 |
| --- | --- |
| 信息页 `information` | 先确定一个清楚的结论或要回答的问题。安排支撑它的具体数据、对照、过程或实例。优先用真实图表、照片组、示意图或局部标注解释关系，再确定各图的角色、相对大小和阅读时的次序。一幅包含多个清晰子图或比较关系的证据图可以承载这些任务。 |
| 海报页 `poster` | 按题材和参考决定文字层次。原稿靠小字、展签或局部说明形成近读层时，在大纲写出真实分组及长短。用主体、材质、字号和明暗组织画面的疏密。安静区可有低对比的细节，保留文字净区。 |
| 有意简化 `quiet` | 用户明确要求简洁，或用户指定的原参考在对应页确实以极简为其设计。记录实际依据，以及留出的空间服务于哪个望向、停顿或阅读动作。以参考看得见的细节为保留目标。 |

信息页和海报页的 `focus` 写主角或主结论，`support` 列承担不同任务的次要部件，`visual_plan` 写实际素材与摆法，`balance` 写密集区、安静区和字图可读性。对应的图表、图件或视觉构成也列入本页 `visuals`。图数由需要表达的关系决定。重复配图、空洞的支持文案或装饰性脚注都会消耗容量。

有多件图像、数据列或局部需要近读时，在 `support` 和 `balance` 写出最容易串组的对象、对应的实际短注或释文，以及用哪处可见边缘、起线或净空把两者连起来。已有文案时先试移位、重分组或改善局部底色。确缺识别所需的内容时，用事实、图中可见的观察或已有素材补足。固定文案按现有内容调整层级和落位。

信息页借用留白节奏时，用空隙分出阅读阶段或隔开承担不同任务的证据，同时把每组必要的比较、图题、解释和条件安排在读者容易找到的位置。横版空间变宽时可以重排各组，给密集的图文足够的阅读面积。用实际图文试排后，读者仍应能沿主结论找到证据，并说清证据支持的内容。

```json
"density": {
  "mode": "information",
  "focus": "用并列实拍图说明入口、展区和出口的参观动线",
  "support": [
    "三张照片共享编号，分别标出现场入口、楼层节点和出口",
    "右侧小地图将三个编号串成一条步行路线"
  ],
  "visual_plan": "左侧三张真实场景图配局部箭头，右侧用可编辑路线图补空间关系",
  "balance": "主图占页面大半，地图给出连续动线。说明贴近对应图片，保留图间清晰缝隙"
}
```

大块浅色或深色背景先在正常尺寸看层次，再用局部对照看纹理、反光、淡边和次要景物。例如原图右侧从墙面光斑过渡到贴近边沿的暗纹时，保留这段变化和文字可读性。只有实际参考表现为纯净平面时，才沿用相应的平面处理。选配真实主题相关的资产和可编辑的解释图形。科学证据保留原始语义，图注和解释可补足关联。

背景与前景一起形成场景时，另看主体轮廓外沿及通向标题、图注或数字的这一段。试出哪段底图的明暗、纹理或同源轮廓要连续，哪处只需局部减弱以给文字净空。把底图、主体和实际字组放在同一页试。

选择 `quiet` 时，同时填写 `quiet_reason` 和 `quiet_basis`。用户明确要求时，`{"kind":"user","id":"r1"}` 指向已记录的用户需求，并适用于该页。原参考确实极简时，`{"kind":"reference","id":"A4"}` 指向本页 `reference_use.pages`，同时在 `reference_selection.user_references` 登记用户指定的参考 ID，并记录其实际页面观察。评审核对真实需求或原图。制作方自行选用的布局指南、原型和风格预设均无法提供简化依据。

在试排和完整交付各看实际 HTML 和 PPTX。核对计划中的主次信息、辅助图形和细节是否真的出现，读者能否顺着图文读明白。若画面只剩标题加一张通用图、现有图表退成装饰，或有层次的背景变成大片平色，把密度结论登记为失败，回到相应素材、构图或制作步骤修正。使用[逐页观察格式](runtime.md#记录逐页密度与细节)保存实际结果。现有项目可继续沿用已有计划。

## Scale the attention, not the same layout

Before producing the full set, inventory the content and identify representative risks: dense information, multiple images, expressive text, unusual crops, integrated subjects and a distinct cover. Start with the [one-page HTML and PPT pilot](first-pass-review.md#review-one-page-before-scaling). Run a targeted trial for another page only when it needs an unresolved, consequential visual or export check. Reuse type roles, color relationships, material/light settings and reliable authoring components. Recompose each page around its actual content. A reused asset or component still receives page-specific crop, hierarchy and spacing decisions.

Work in manageable batches chosen for the project's risks. Within each batch, test the first page that needs an unproven composition with its actual copy and image sizes. Fix that relationship before reusing it. Inspect the individual pages at full size and read the evolving overview for density, rhythm and repeated imagery. If a picture recurs, check that the new crop, annotation or comparison gives it a necessary second job. A high-quality pilot never licenses unchecked later pages. Do not manufacture layout variety with arbitrary alternating templates. Repeated jobs may share a layout, while different figure counts and narrative relationships need an appropriate adaptation.

Each page needs a concrete visual observation in HTML and PPT. Use the actual page's content and record the result of a planned check. For example, verify the table-to-caption clearance on one page and the placement of a turn angle against the product's axis on another. Record visible problems in the findings before approving the page. Once you have viewed each page in a batch, [submit separate observations in one command](runtime.md#preview-and-inspect). Shared checks may stay in the overview. The gate rejects reused notes for different current screenshots and keeps observations tied to the actual screenshots and, for `per-page-v1`, the HTML design intent.

### 文旅海报逐页变化

同一套文旅海报从大纲开始逐张设计。每页用 `design.finish_plan.reuse_and_variation` 写清它承接哪些系列线索，和相邻海报在哪个可见关系上有变化，以及本页的哪条内容或原参考支持这一变化。模板的图窗、遮挡、字组落点和留白节奏有页间差异时，用新图文承接这些差异。即使各页的大构图已经不同，也要逐页重审局部，例如小字块的方向、长短疏密、起线和它贴着的图像边缘。

变化由本页的阅读任务决定。要让读者看城门檐口，可以让窄签沿门框落位。下一页要看水岸展开，就可以用横向裁幅和两处顺着堤线分开的释文。同一系列仍可共用墨色、材质、地名层级和索引。观众应看得出构图、阅读入口或图文配合的实际变化。只换城市、照片或标题而保留同一构图和字组结构，按套版处理。用户明确锁定某个版式关系时，在允许变化的范围内按页设计。

试排通过后，把已验证的共用风格、实现方法和导出注意点传给全套。试排页的具体构图、裁幅、叠放和字组留在本页，其他页按自己的构图计划制作。先把第一张非试排页用真实图文做成 HTML，与试排页并看。发现套版就重排，再推进余页。有新增导出风险才补做局部 PPTX 试样。交付前按实际顺序独立核对每页，见[海报页的独立验收](first-pass-review.md#海报页的独立验收)。

## Background richness and unified light

For artistic pages, first decide whether the quiet region is true blank space or a low-contrast secondary composition. A large right-hand field may contain broad tonal masses, medium-scale relief/pattern, fine grain and directional light. A uniform color with tiny grain is not equivalent to a reference whose empty area has material depth. Analyze at thumbnail size (large light/dark balance) and at full size (pattern scale, edges and text contrast). Do not fill a weak background with unrelated ornaments or extra prose.

Where authorized, plan the foreground and background as one lighting environment: key-light direction, softness, color, falloff, reflected color, contact/cast shadow when physically appropriate, perspective and focus. A warm overlay alone does not unify an independently lit cutout. Use whole-scene composition or an AI lighting/compositing pass if native framing cannot achieve the intended relationship. Retain original assets and record the generated derivative. For conceptual art, a fused scene plate is acceptable when it materially improves integration; retain all live typography and needed editable diagrams and tell the user which image layers are fused. Do not flatten the entire slide.

Do not apply this process to evidence without specific permission. A specimen, product or heritage photograph may carry protected details; a creative reinterpretation is not a faithful extraction. Preserve factual assets or choose an explicitly conceptual scene. Avoid making every page a cutout or a cinematic background: choose the treatment in the page outline.

## Efficient revision

Modify the current canonical source and the smallest relevant asset region. Typography changes normally do not regenerate images. A lighting mismatch changes the relevant scene/asset, not the whole deck. Synchronize only the affected design entries, refresh HTML, check every page automatically, inspect changed pages plus overview, and reuse only still-valid unchanged review evidence. Export through the official route and inspect the actual changed PPT pages. Keep recoverable versions rather than restarting the design.

## Several references, one coherent deck

When the user asks for one page from each supplied reference, first map the exact source image and subpage to each output page. Reconsider the common topic and narrative, then harmonize color roles, font repertoire and recurring small details. Preserve different composition relationships: a text/image field, an editorial image group, a whole/detail spread, a layered subject, or an environment-led page only when actually present. A change of scene or palette alone is not a different page design. Inspect an overview before further polish: if source pages have distinct structures but the output repeats a full-page image plus large title, repair the compositions. Do not turn this user-specific showcase requirement into a rule forcing variety into ordinary presentations.


## Visible crop geometry

Judge image alignment against the cropped viewport, including images inside a group. A source picture extending beyond its viewport is not a visible collision. Conversely, a crop extending beyond its source image creates an empty strip: correct the crop and keep the automatic `crop_underfill` check. Anonymous inner images used by native PPT crop export still participate in collision checks. Inspect the real exported PPT, since browser clipping and native Office cropping are separate renderers.
