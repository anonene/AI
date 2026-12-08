# Style profile and authoring spec

`style-profile.json` is project-specific. Size values are SVG units; PowerPoint points are obtained through conversion, not by relabeling the same number.

## Shared visual specification for new decks

New deck design starts with the [shared visual specification](visual-system.md). Add `visual_system` to the project profile before laying out individual pages. The example declares recurring roles. [Try the actual text and recheck every role on its page](typography-and-image.md#select-usable-licensed-fonts), then record any local choices and their comparison evidence in the plan.

```json
{
  "schema": 1,
  "name": "Wetland exhibition",
  "canvas": [1600, 900],
  "language": "zh-CN",
  "palette": {
    "paper": "#F5F2E8",
    "ink": "#263530",
    "green": "#32604F",
    "secondary": "#536660"
  },
  "typography": {
    "title": {"family":"Microsoft YaHei", "size":46, "weight":700, "line_height":60, "ink":"green", "use":"信息页首要标题"},
    "module": {"family":"Microsoft YaHei", "size":33, "weight":700, "line_height":45, "ink":"ink", "use":"同页的并列信息区标题"},
    "body": {"family":"Microsoft YaHei", "latin_family":"Arial", "size":28, "weight":400, "line_height":43, "ink":"ink", "use":"展品说明、路线与时段"},
    "caption": {"family":"Microsoft YaHei", "size":20, "weight":400, "line_height":29, "ink":"secondary", "use":"图注、地图来源与摄影署名"}
  },
  "margins": {"left":90,"right":90,"top":70,"bottom":62},
  "fixed_anchors": ["信息页标题与正文共享左侧内容线"],
  "flexible_compositions": ["海报的展示标题随主图空白调整"],
  "identity_assets": [],
  "visual_system": {
    "basis": "沿用户提供的展览主照提取芦苇绿和纸白，保留简报指定的低饱和调性。",
    "viewing": "前半为现场投影；路线页还供观众近读并记录停留点。",
    "spacing": "信息页以左侧内容线组织标题、正文和图区。图注从图件可见边开始，反复出现的图注间距为 16 源单位。",
    "imagery": "展览图选择低饱和的自然光照片。地图保留标尺、方向和路线图例。",
    "color_use": {
      "paper": "信息页底色",
      "ink": "主正文及需要优先辨认的标注",
      "green": "信息页标题及跨页的展览识别线索",
      "secondary": "纸白底上的图注、地图来源与次级内容"
    },
    "page_families": {
      "information": {
        "mode": "structured",
        "roles": ["title", "module", "body", "caption"],
        "treatment": "沿信息页版心对齐，文图分栏时图注贴合对应图件。按观看条件决定每页信息量。"
      },
      "poster": {
        "mode": "expressive",
        "roles": [],
        "treatment": "海报沿用低饱和湿地摄影。展示标题借天空留白安排，字号和字形由主图决定。"
      }
    }
  }
}
```

- Each palette key has a documented use in `visual_system.color_use`. Record shared solid swatches as six-digit hex values. Describe gradients and other treatments in the relevant layout or image decision.
- Each used type role names its actual family, size, weight, line height, palette ink and use. `latin_family` is optional for mixed text. Set the actual font for editable text when authoring. A wholly expressive deck can leave the shared type table empty when it has no recurring text roles.
- Define the page families this deck needs. For each slide in `plan.json`, set `"page_style":{"family":"information","roles":["title","module","body"]}` or use the applicable family and its named roles. The list is the subset actually used on the page.
- A `structured` family uses the project's recurring reading roles. Both `structured` and `expressive` pages can retain a tested face or record a local choice in their page design and `font_review`. A poster with a shared caption can list `caption` in both its family and that page.
- Run `plan_project.py check-style --profile authoring/style-profile.json` before developing detailed page plans. The readable outline lists the shared design before individual pages when the profile supplies this specification. Old profiles remain readable under their existing schema. The checks validate the recorded roles and their scope. Verify the actual sizing, fonts, weights and contrast in the render.

All authored SVG viewBoxes match the profile canvas. Use the selected reference’s aspect ratio where the task calls for it.

New reference-led profiles with `evidence` also declare `reference_mode` (`single`, `synthesis`, or explicitly requested `showcase`) and `style_targets`, for example `[{"id":"image-type-space","reference":"Reference cover, roof and marginal note","observable":"The silhouette and nearby typography share an intentional edge without obscuring essential detail","pages":[1]}]`. Choose targets from the actual reference, not a universal effects checklist. See [style fidelity](style-fidelity.md) for the required version-bound assessment.

## Authoring spec

An authoring spec supplies the profile, actual SVGs and intended relationships:

```json
{
  "title":"A reference-based presentation",
  "plan":"plan.json",
  "profile":"style-profile.json",
  "slides":[{
    "id":"evidence",
    "name":"Evidence and interpretation",
    "svg":"pages/evidence.svg",
    "notes":"Explain the measurement conditions and how to read the comparison.",
    "image_sources":{"figure":"Original source URL or user-provided file"},
    "contract":{
      "rules":[
        {"kind":"align","items":["figure","body-heading"],"edge":"top","tolerance":2},
        {"kind":"align","items":["body-heading","body-text"],"edge":"anchorX","tolerance":1},
        {"kind":"gap","items":["figure","caption"],"axis":"y","min":12,"max":24},
        {"kind":"inside","items":["body-text"],"box":[740,210,470,360]}
      ],
      "allow_overlap":[],
      "review_focus":["Visible figure top edge, not just the image box"]
    }
  }]
}
```

SVG nodes used in contracts need stable IDs. Initialization prefixes them per page to prevent duplicate IDs in a multi-page HTML document; the build manifest identifies final sources. If optical top alignment needs compensation, `align.offsets` may contain measured per-element offsets. Explain the cause. Do not enlarge tolerances until a bad page passes.

Supported rules are `align`, `inside`, `gap`, `equal-gap`, and `avoid`. Alignment edges include left/right/top/bottom/centerX/centerY/anchorX/baseline/width/height. `allow_overlap` requires an exact pair of IDs and a reason (e.g. an intentional image annotation). Empty contracts fail the checker. Contracts are authored design intent, never automatically learned from an unchecked draft.

## Custom East Asian display fonts

For a native display text element with a verified CJK font, use the actual installed family as the first explicit `font-family` and as `data-east-asian-font`. Use a stable text ID to bind that element to its editable PowerPoint shape. If you set `data-pptx-shape-name`, give that text shape a unique name on its slide. The marker applies one East Asian face to the text element. Use separate elements when the title includes several East Asian families.

```svg
<text id="night-tour-title" x="90" y="210" font-size="74"
      font-family="Smiley Sans" data-east-asian-font="Smiley Sans">旧巷新声</text>
```

The export wrapper writes the chosen East Asian name to the corresponding DrawingML shape before generating the final verification report. Use the marked title's HTML and actual PowerPoint renders to check the installed face and glyphs. The marker assigns the native font name. Availability on a recipient's device depends on installation or [permitted embedding](runtime.md#font-saving-reminder-at-delivery).

## Native group bounds

For the PPT Master final-page export, every visible top-level SVG group declares `data-pptx-bounds="x y width height"` in root-canvas coordinates. Keep the declared area synchronized when changing a figure group. A group around an editable placeholder needs this declaration too. HTML can look correct without it, but the official final export gate will reject the page. Metadata-only fixes still require a refreshed manifest and current review evidence; matching screenshot hashes can prove an already inspected image is unchanged.
