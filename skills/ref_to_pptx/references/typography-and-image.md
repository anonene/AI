# Typography in relation to images

Use this when letters, pictures or their background affect what an audience can read or do. This includes quiet graphs, projected lessons, editorial photography and product reveals.

## Extract the reference's decisions

Use the actual slide at reading size and a crop of the critical letters when necessary. On each studied page record an identifiable phrase or label for each active text role. Shared roles may point to an earlier thorough observation; record exceptions and what changes between the title, body and evidence pages.

| Question | What to record from the reference |
|---|---|
| **Which face is it, and how do you know?** | In editable PPTX, trace the actual text runs and any paragraph, placeholder, layout, master or theme style they depend on. Use `inspect_reference.py` to locate explicit per-run Latin, East Asian, complex-script and symbol fonts, defaults and the associated master's theme fonts. Check the rendered glyphs for fallback or artificial bold. In a text-based PDF, check the reported font name against the rendered spans. With only pixels or outlines, describe visible letterforms and confidence. Use stroke contrast, serif or brush endings, proportions, width, counters and numeral shapes to explain any match. Record custom lettering or text embedded in an image when identifiable. |
| **How many families and styles are visible, and where?** | Map actual text to roles such as main title, subtitle, chapter number, leading sentence, body, unit, graph label, footnote, caption and marginal note. Count distinct confirmed families, styles or weights within each family, and visual text levels separately. For a mixed line, mark the actual Chinese, Latin, numeral, symbol or accented segment and how its height, weight and baseline relate to the rest. Unconfirmed faces remain described by their visible traits. |
| **How is each group set?** | Record size or visible size ratio, face or width class, weight, italic or rotation, ink color or gradient, contrast on the local ground, tracking, leading, line count, wraps, alignment and paragraph spacing. In a screenshot, estimate relative sizes from the glyphs. Locate shadow, outline or gradient inside the lettering separately from any treatment behind it. |
| **Where does it sit?** | Give approximate x/y and span, then anchor the visible ink to a margin, baseline, image edge, architectural line, blank area or nearby label. Separate the frame from the visible strokes. Record intentional off-axis placement, overlap or crossing, what can occlude what, where a line breaks against a picture, and which boundary must stay clear. |
| **Why do the pairing and placement work?** | Trace which words the viewer reads first, what quieter type does, and how contrast in width, stroke and ink mass balances the picture and negative space. Identify the function of a recurring baseline, a broken alignment, or a deliberate overlap. Locate the least legible word and say what changes if the secondary face or placement is removed or swapped. Make the explanation specific enough that another person can inspect it, for example “a narrow, warm cursive line brushes the top of the heavy pale title, preserving its lower letterforms and leading the eye toward the subject.” |

Use the evidence to distinguish deck-wide decisions from one-page display treatments. The same weight and visual edge can connect chapters whose headings are in different positions. An extra face may establish a distinct reading or compositional role. Record the role and useful contrast when deciding whether the new page should keep it, adapt it or omit it. Typeface choice alone does not establish fidelity; reproduce the intended relationship using available, permitted fonts and the new text.

Editable sources expose declarations and inheritance clues. Inspect the source and target renders to confirm effective faces, spacing and breaks. PDF names may describe embedded subsets and an outlined title may have no text metadata. Record what was verified, estimated, or left unresolved. Compose the new words and lettering for the actual content.

## Decide what the letters do

Choose the jobs present on this page. Use the actual string, including its longest label or smallest meaningful sign, to make the decision.

| What the audience needs | Type and placement decision | Check in the rendered page |
|---|---|---|
| Find a claim, then its evidence | Reserve a repeatable weight or ink color for emphasis. Place the condition or unit next to the value or panel it qualifies. | Point to the evidence, then read its condition and unit without searching another column. |
| Compare values or distinguish symbols | For a numeric table, align decimals or use tabular digits where useful. For a standalone figure, optically pair the numeral and its unit. Check mixed-script baselines, minus signs, degree marks and subscripts in the chosen face. | Change the shortest value to the longest supplied one. Compare the same quantity down the column and check that a missing glyph or line break cannot change its meaning. |
| Locate an object or guide attention | Give the caption an unambiguous visual anchor such as the joint in a photograph. A repeated label can signal a sequence or a speaker change. | Read one caption, then point to its exact subject. If a neighboring part is equally plausible, move the label or add a short leader. |
| Set a voice, balance a silhouette or create depth | Choose letterforms for their visible width, stroke contrast and ink mass. Anchor a compact text block to a quiet shadow, or place recognizable strokes of a title behind a contour. | Look at the real text with the new crop. Both title and silhouette should read, and the small copy should have a purpose at its intended viewing distance. |
| Pace a demonstration or ask the viewer to act | Give the prompt a distinct position and a readable action verb. Carry the same variable labels into the worked example. Reveal the answer at the planned teaching beat. | View the prompt alone, then the explanation. A learner can tell what to do before seeing the answer and can find the same variable afterward. |

Choose a family for the relevant distinction. Compare Chinese headings at their actual weight, mixed Chinese/Latin strings at their rendered baseline and length, and projection text against the least legible part of the picture. Treat scale, ink weight and contrast as separate controls. A very large pale chapter number can support the composition while a smaller high-contrast name gives the actual chapter. Where a color carries a required meaning, reinforce it with wording, position or shape.

## Choose a repertoire, not a fixed font count

There is no universal one-font or two-font limit. The reference and page job determine the number. A scientific evidence page may need a restrained set; an editorial or cultural page may need several contrasting families. Conversely, do not add fonts just because an expressive reference exists. Each additional family needs a distinct communicative or compositional role.

Define the deck's available type roles and allow each page to select the subset it needs. Consistency means that recurring roles and contrasts remain recognizable, not that every page uses the same number of families or identical title placement. Record deliberate page-specific variations in the style profile. For synthesis from multiple references, choose a coherent new repertoire rather than collecting every source's font treatment.

Small text can establish rhythm and reward close reading. Give it real content and set its size and contrast for the intended viewing mode. Core claims and essential evidence remain legible in presentation view. Use the checks below when the reference or the design uses small type as a visible layer.

For expressive pages, plan **text blocks**, not isolated font sizes. Give each block a reading job, a visual anchor, approximate width/line count, and its weight relative to the subject and neighboring blocks. Check compact versus dispersed text, short versus long lines, the area occupied by the block, and how much quiet space it leaves. A title made enormous while every other block has similar weight is not automatically a hierarchy. Conversely, a reference using only a large title and a compact paragraph does not require extra size tiers. Avoid spreading optional metadata down a full-height sidebar merely because space is available; a close-reading caption may belong in one quiet cluster.

Analyze what the reference's small copy does as writing: scene-setting, a sequence of observations, explanation, evidence or identification. Write new content with that function and concrete ties to visible material. A lyrical paragraph and a museum label are different reading jobs. Do not substitute generic mood phrases for the reference's narrative, or borrow its wording or factual setting to manufacture a similar look.

For a poster study, use the actual written lines as part of the composition. Test a short brush phrase against a longer serif line, vary the inset against a real curtain edge or shoulder, and use a quieter face or weight for a credit. Match the ink shapes and widths to the available space. A short line can sit farther from the edge when it balances a dense image. A change in type family must change the rhythm, voice or legibility. Record the main groups and the measured effect in `type_system` and `failure_checks`.

For an information spread, write the claim and identify its main figure before setting type. Separate the reading tiers through scale, weight, spacing, or grouping. If a title, finding, figure label and explanation all look like body text from presentation distance, revise the hierarchy. Keep directly comparable evidence at comparable scale and keep the units and conditions possible to read.

## Compose with the photograph

Use the visible subject, light, direction and negative space to place type. Choose a crop that supports both the photograph and the words. Horizontal/vertical contrast, large/small contrast and serif/sans contrast are separate tools; do not apply all of them mechanically to every page. Chinese vertical writing needs intentional punctuation and column order; stacking characters is suitable for short display labels, not a substitute for proper long-form vertical typesetting.

Shared-edge alignment is a default for comparable peer modules, not a ban on editorial composition. Declare intentional offsets, inset labels or image/type overlaps with a local reason and appropriate bounds. Maintain ordinary alignment checks elsewhere. Never increase a global tolerance or waive all overlaps to excuse a poorly placed element.

## Select usable, licensed fonts

### 科研稿统一，文旅艺术稿逐页变化

**科研稿统一。** 在最难读的结果页试用真实图表、单位、长标签和中英混排，定好全稿字级。同级标题、正文、图注、图例、轴标签、数字与单位分别统一字体、字重、字号、行距和对齐。逐页核对可读性与一致性。共同字级出现问题时，先调整规范并同步同类页。构图可以随证据变化。

**文旅、艺术和编辑型稿逐页变化。** 每页从各自的题材、真实文案和参考构图出发，主动重新设计标题和小字，包括展签、日期、边注和数字的字形、比例、方向、组合与落位。画面或参考关系变化时，选取能体现差异的字体或编排。合适的部分可以保留，其余重找、重排。路线图、活动日程和同口径数据的可比标签可按阅读需要统一。用项目色、图像处理或标识串起整套。

**有衬线与无衬线的试排建议。** 科研页的标题和小字可以优先试无衬线体，用真实图表、长标签、数字和单位确认阅读速度。文旅、艺术和编辑型的展示页按[有衬线优先规则](#展示页的有衬线优先试排)试排主标题、副题和释文。各角色根据题材、参考、实际文字和观看距离定稿。需要快速定位的地点、时间或路线，可把实际阅读效果作为选字依据。

每页用实际版面复核。科研页的记录核对同类角色是否一致且读得清。文旅艺术页的记录写清哪些部分为它做了变化，哪些沿用、为何合适。用户指定字体、品牌规范或固定版式时，按实际要求试排并记录依据。

### 同级成组，按阅读职责变化

排版前先找出并列小题、同类图签、同级建议等可比较组。作用相同的字组用能让人识别为同级的字体、字重和其他关键规格。位置、行长或墨色可随字数、底色和画面调整。说明、索引、日期、边注等承担不同职责的组，在艺术页主动试不同字形和编排。若整页看起来只有同一种字体声调，回到参考和真实文案，比较有无衬线、字面、间距及墨色在当页的效果。若变化把并列项排出高低级、造型与画面气质脱节，收回对应变化。选择具体字体与变化幅度以画面为准。科研页延续全稿的共用分工和规格。

需要机械复核同级格式时，在 `slides[].type_peers` 记录可比较的原生文字组。每组写 `role`、至少两个源 SVG 文字元素的稳定 `ids`，以及本组实际需要对齐的 `match` 属性（从 `family`、`size`、`weight`、`tracking`、`style` 选用）。构图、墨色、对齐边和内容不同时仍可成组。程序校验所声明的格式关系，人工查看组内节奏和组间区别在画面中是否成立。

1. **为可以用字体实现的角色找字。** 依据需要的笔画、宽窄、字面、重心和辨识度查找。开放的角色至少对照两种有实际差异的候选，其中至少一种来自 [100font](https://www.100font.com/) 或作者、铸字厂等许可来源。在本机已有候选时也完成这一步。科研稿集中试好共用角色。文旅艺术页先判断本页要变的部分，再为这些角色重新找字。标题可能要比较细高反差的衬线和连笔手写。正文可能要比较同一行宽下不同字面的字密度。数字可能要比较投影尺寸下的小数点和中英对齐。明显依赖定制笔形的海报标题直接走下节的艺术字路线。
2. **拿实际字句上版。** 用同一张图、文字、版面位置和显示尺度保存对照。记录哪种字形符合当前角色，哪种挤压画面、改坏换行或削弱信息层级。检查生僻字、繁简、标点、英文、数字、单位和图例。可以先下载经过核实的候选 `.otf` 或 `.ttf`，用本地 `@font-face` 对照；私有稿件在本地试排。已通过对照的方案在其他页仍逐页检查，发现任何角色不适配时为该角色重找、重试。
3. **取得选中的字体。** 从作者或官方发布页核对使用、嵌入、改作及分发条件，保存实际文件与许可。Office 优先试匹配的静态字体，按授权使用正常的用户级安装方式并重开应用。记录实际字体族、字重或样式、版本、来源、许可及影响的对象。发生缺字时换候选，装不了字体时先比可用的交付路径；每一种保留的方案都达到本页视觉或阅读要求。

### 何时直接制作标题艺术字

海报封面和章节标题可以承担主视觉。若关键效果来自特定字的长回锋、刷痕缺口、逐字拉伸或倾斜、两行相互穿插，或某一笔恰好压住图像边缘，而常规字体加字重、字距和整行旋转显然做不出来，直接把真实新文案独立绘制或生成成艺术字。按适用的素材权限选择生成或绘制。直接制作无需先挑两款明显不合的字体凑试字。能用字体做出相同关键关系的标题照常试字体。已经拿实际文案比过仍丢失关键笔形的组，改做艺术字再试排。

在原图拆解和逐页大纲里先给每个标题标出预计实现方式。普通活字照常选字，关键效果可由字体搭配与局部编排解决时，试真实文案和具体交接。如果决定构图的笔形、字内替换或多个字的咬合估计找不到合适字体，在现有 `requires_artwork` 和 `artwork_basis` 说明哪字哪笔及原因，并安排生成或绘制独立艺术字。如果生成，单独提交标题文案、关键笔势和需留出的开口，再放回原定画面。源图为独特字形但无法确认工艺时，描述可见效果和适合新文案的做法。

只做承担造型的标题或局部字组，保存为足够分辨率、真实透明的 PNG。把同一句文案、原参考局部、艺术字及合到实际画面后的效果放在一张试样里核对。逐字确认字形与文案正确，再检查行间咬合、所需笔锋、透明边缘、遮挡和远近阅读。照片和周边活字各用自己的图层。正文、数字、公式和必要说明按其职责保留编辑性。

评审以原稿的关键笔形和构图关系为准。例如原稿两行字沿不同方向倾斜、首尾回锋交叠、浪头切入字间，试样分别检查这三处。用单行行楷代替这种两行定制字形应退回。用户明确要求该标题可编辑文字时，独立评审核对可编辑方案的实际效果。无法兼顾时，先落实用户确认的调整再通过。

### 在现有大纲记录试排与逐页结论

采用 `visual_system` 的新稿在计划顶层写 `font_trials`，以候选方案 ID 为键。用不同 ID 保存同一角色在不同页面的不同选择。每个方案有 `sample`（真实试排字串）、`effect`（文字任务及目标效果）、`decision`（选择理由）和 `mode`。

| 模式 | 补充记录 |
| --- | --- |
| `compared` | `family` 为实际选定的字体族。至少两个不同家族的 `candidates` 分别含 `family`、`source`、`observation`，至少一个 `source` 为可核对的公开发布来源。 |
| `specified` | `family` 及 `basis` 指明用户要求、品牌规范或需保持的原版依据。仍检查真实文字。 |
| `limited` | `family`、实际试过的 `candidates`，以及 `basis`（具体限制）和 `search`（已经尝试的路径及结果）。 |
| `lettering` | 直接制作的方案用 `artwork_basis` 指出实际字形或图文关系为什么需要独立艺术字。试过常规字体可保留 `candidates` 作比较。沿用旧式先搜字再切换的记录时，保留相应候选和搜索结果。 |

除 `specified` 外，`board` 指向计划目录内的本地 PNG/JPEG 对照图，`board_sha256` 对应该次试排。可以在一张有清楚分组的对照图展示多个方案。逐页在 `slides[].font_review` 以实际采用的方案 ID 记录 `sample`（当前页文字）、`decision`（`choose` 或 `retain`）和 `observation`（本页具体理由）。`retain` 也要核对当前图文后的真实结果。

在实际 SVG 的 `<text>` 或语义分组上写 `data-ref-font-trial="方案ID"`，字体声明的首选族使用相应的选定族。单独设置字体的混排 `<tspan>` 使用对应的方案 ID。同一行用到多个东亚字体时，按字体分为独立的 `<text>`，分别标注 [PowerPoint 东亚字体](style-schema.md#custom-east-asian-display-fonts)。艺术字独立用 `<image>`，写同一属性与逐字准确的 `aria-label`，并在页面素材记录里保留原文及来源。普通照片沿用现有素材流程。文件检查用实际 SVG 匹配方案、每页文字和角色。字形是否逐字生效、图文效果及原生图表中的字体在渲染页复核。

Keep text editable where the converter supports it. Inspect the real PPT render for fallback, synthetic weights, line reflow, vertical placement and lost tracking. If the export cannot express a key treatment, revise that treatment or use a supported representation and document the consequence; do not silently deliver flattened body text.

Check the exported text runs' actual Latin and East Asian typefaces as well as the rendered page. For a selected custom CJK face, [declare the East Asian face on the SVG title](style-schema.md#custom-east-asian-display-fonts) to preserve it through the editable export. Verify the HTML font report, `pptx-report.json` and the actual PPTX render. Check each important display phrase for partial fallback even when the browser names the expected family on that line.

For a newly introduced family/weight or uncertain conversion, settle this in the pilot: use the actual title and a short mixed Chinese/Latin/numeral/punctuation sample, inspect the browser's resolved face where available, then render the exported sample in the target application. A CSS weight number and a font menu label may resolve to different physical faces. Theme aliases in PPTX also require resolving the effective East Asian font. Record the chosen mapping once and keep the active outline consistent with it. Reuse a verified mapping in unchanged conditions; do not repeat this investigation for every routine edit.

Identify special faces that the recipient may lack and keep their text editable. At PPTX handoff, name the special faces actually used and include the [PowerPoint font-saving reminder](runtime.md#font-saving-reminder-at-delivery). Where a font's license allows editable embedding, the desktop application's all-characters option supports inserting new text in that font later.

## 小字的字体编排和近读验收

### 把原稿字组落实到试排

文旅艺术海报先按[海报的逐组文字拆解](reference-analysis.md#海报的逐组文字拆解)核对从主标题到小字的全部关键字组。在当页大纲把实际新文案与原稿字组 ID、对应裁区和退回判据对上。分别写每组打算保留的字体组合、字重、字宽、笔画、字距、行距、组间净距和图文关系。原稿两行缩进、首尾装饰字或局部缺口影响辨识或读序时，明确变化落在新稿的哪行、哪个词或哪一笔。无法从原图确认字体名称或制作方法时，以可见特征作为选字与试排依据。

**用实际字形试排负空间。** 当原图用长笔、回锋或相邻词的外轮廓给另一组字预留位置时，先把新大字和实际小字一起试。根据开口方向、可用宽度和最窄处的可见净距，比较字宽、大小写、断行、错位或局部笔形。小字进入后要能读成一组，也要留出大字辨认所需的笔画和承担停顿的空隙。比如上行英文的尾笔和下行首字的上挑在中间让出两个不同高度的空隙，可用来容纳错开的中文短语。若候选字的轮廓改变了空隙，就重新排字或修关键笔形，再把整组放回实际版心检查。

**用同一句真文案对照关键变化。** 参考把同一词分给不同字形时，先定每段的职责与交接，用实际新词检查首字、接笔、大小写、中西文和数字的可见高度与净距。版面重组先按信息职责摆主块、对齐轴和重复单元，再上真实文案检验长短与读序。已从原图确认且新页决定承接的关系，可在同一构图上单独试排其中仍有疑问的变化，例如先看日期与展名的基础混排，再加入背后的浅色字。看整页读序，也看变动所在的字形和图像边缘。按新画幅、实际字句和观看距离重定字级、字距与落位。

需要复现精细字面关系时，用辅助线或半透明轮廓对照同一局部，分别试字宽、相对字号、行间净空、字距和基线。让真实内容按原来各组职责入版，换语言或文字长度后按实际字面重定。日期一类的复合字组要一起试年、月日、大数字、范围符与小星期，看小字是否紧跟所属日期且整组一眼能读。底部小字可以分别核对缩进、行首、括注行与共享边，让同规格的字也呈现正确分组。

用真实新文案做字体试排或独立艺术字试样。各组的制作方式写入当页大纲，明显依赖定制笔形时在试排前选定艺术字路线。评审先看整页字重、读序和密度，再用同一局部对照原图、当前 HTML 和实际 PPTX。逐组判断例如刷痕是否落到指定笔画、两行缩进是否保留节奏、首尾回锋是否仍和主体或邻组相接。标题整体成立且关键字组或笔画失守时，仍给该局部退回结论。

### 展示页的有衬线优先试排

文旅、艺术和编辑型的海报、封面、章节开场等展示页，在主标题、副题、释文及说明性小字的候选中优先比较有衬线字形。中文可先看宋体、明朝体一类的实际横竖反差和收笔，西文按职责比较适合展示或连续阅读的衬线字形。参考的明确字形、品牌规范、手写主形、快读标签和题面指定字体按各自作用判断。信息页继续按证据读序与投影可读性选字。

按页用真实词句和底色把标题、次级文字、日期或数字、短签、连续释文一起试。参考靠多种字形分工时，在 `font_review.observation` 或排版方案说明哪一处依靠独立字族、字重或字面变化，以及它怎样带出下一组。记录实际采用的家族和规格，即使多个角色共享同一家族也分别写明理由。原图需要不同字体承担不同角色时，先用实际文案比较真实的笔形、字幅、字重和衬线。另行判断倾斜、旋转、拉伸或基线改变是否有原图证据或具体阅读作用，按原图的直立字与局部例外分别处理。参考一页有数种家族时，按它们实际承担的职责核对新稿的对比与节奏。遇到单一字族的参考，核对用同族字面、字重或排法取得的层级。

选无衬线或手写方案时，用真实字句和原位置说明该字形解决的问题，例如明确原图的粗圆主形、极窄图注的笔画清晰度、需迅速看到的路线标签或已指定的字体。按新稿的字宽、字重、字距、底色对比与实际观看距离核对。

**先根据原页决定要不要加。** [逐页拆解原参考的小字](reference-analysis.md#拆解原稿的多行小字块)。原页有小字，就用本页的真实文案承接相应小字的阅读职责、长短疏密和画面锚点。原页没有小字或用户未提供参考时，如果真文案能帮助辨认图中细节、建立读图顺序或交代必要背景，且有合适的落点，优先试有字和留白两版。文字带来的信息和画面节奏都成立时再保留。原有留白承担停顿或显出主体轮廓时，按当页构图保留安静区。

需要另找排版案例时，优先看真实中文海报或演示页。中文案例不足时，可参考日文原作中与汉字有关的竖排、字面与组内疏密。用完整页面和相关局部判断它是否适合本页的阅读方式与构图。

### 先在大纲写出小字文案

文旅、艺术和杂志式页面优先准备多组内容各异的小字，并在逐页大纲写出**实际要上屏的字句**。每组记录它写什么、提供什么新信息、贴哪处画面、预计排几行及读者先看哪一组。先按实际内容写成有长有短的字组，再试字宽、起线和留白。长短与疏密由原参考、本页任务和图文关系决定。需要更多细节时，从底稿找场景、材料、观察或局部说明来补足。

**多给成段小字留一些位置。** 当海报有可展开的内容和合适的空间时，优先提高多行字块在近读层里所占的分量。可安排一段紧凑的材质观察、几行场景说明或一组连续的看图提示，与极短物件名和一行索引错开。较长块写成完整、可近读的内容，用不同的行宽、行数、起线或落位形成错落。比如在主图左下放一块四行的地点介绍，右侧图窗旁放窄一些的材质观察。比例和高度按实际信息、画面和参考确定，预留需要保持安静的空间。

**把多行字块的内部也当作排版来做。** 在大纲中给字块内可区分的短签、引句、连续释文和收尾补注写好各自的字句与职责。按功能试字形、字号、字重和行距，再用行宽、缩进、起线或留空组织长短和疏密。例如在较紧的释文上方用一行醒目的短引，下方用较轻、向内收的补注，整块仍能一眼读成一组。可在一块内搭配字体，也可用一家字体的不同规格做出层次。连续正文沿用适合通读的规格，同级、同职责的行保持能识别为同类。组与组的边界不清时，固定内容和主要构图，单独试组内行距或组间留白，再看日期和地点是否仍读成一组、活动说明是否能单独读入。以实际字面之间的可见净距与阅读结果来定。艺术类非信息页的非标题小字仍优先试有衬线体。

各组真实字句分开写进 `content`，在 `type_system` 或当页排版方案记录预期行列数、断行、方向、对齐、宽度和画面锚点。对长块指出哪一行读入、哪几行连读、哪里收束。个别字或数字有造型任务时，把变化写到实际字词上。试排前检查长组是否确有值得近读的内容，短组是否便于快速定位。决定做近读层后，若大纲的小字几乎都是一两行且本页有空间，就补一段真实细节并重新分组。科研页的可比图签、数值和单位沿用统一写法与排法。

**再按位置与用途选字。** 用这一页的实际文案试排每组小字。科研图注、单位和标签沿用全稿统一规范，让读者跨页定位和比较。文旅艺术页逐页重审原有选择。并列展签可以统一，同页的日期、边注和图签可以各有字形与排法。同一段连续释文保持连读节奏，组内职责切换时按需改变字形、字重、字号、字距、墨色或段间距。变化也可以只落在一句中的年份、数字或个别字上。

从[每组可见的字体特点](reference-analysis.md#拆解原稿的多行小字块)挑出本页最需要保住的特征，写进 `type_system` 或当页排版方案，再按它搜字和试字。同一位置用相同的新文案、字号、字距和底图比较候选字的实际笔画和字面，再调间距或墨色。比如原稿一组窄重挺直，另一组字面较宽、收笔圆润，就对照这两组的相对宽窄、墨量和气质。保留或调整以原参考和本页阅读任务为依据。

| 检查项 | 用实样决定什么 |
| --- | --- |
| 字体与字形 | 比较有衬线与无衬线的语气、笔画粗细对比、字面宽窄和字腔开合。边栏可试窄体，短注可试轻衬线，数据可试等宽数字。比较中西文字高、基线和数字形状。细字放进浅底和深底实际试读。 |
| 字重、字号与墨量 | 比较实际字面与墨量。个别小字组可用很重、很窄或高反差的字形来压住轮廓或形成读入点。检查最粗的细密笔画和反白字腔，保住必要的辨识度。 |
| 间距、行款与方向 | 长段以横排为主，窄边、色界或纵向图形旁可试少量竖排短签。核对汉字的列序、数字和标点方向，以及整组旋转后的阅读关系。字距、行距和组间距分别判断。有意紧排时保住最紧的局部与相邻留白之间的反差。 |
| 颜色与底图 | 按位置试墨色、强调色、反白和局部对比。小字可呼应主图取色或拉开阅读层次。重要日期、数据和解释在预定观看距离应能读清。 |
| 与图形的关系 | 图签贴住或指向对象，边注借色界落位，日期可用独立行块。细线、括号、底色、图窗和索引可以增添层次，每项都对应实际文字或信息。 |

**优先试可编辑的竖短签和行内强调。** 用显式分行排出逐字直立的短签，整组旋转用于本来就侧着读的字。PPT Master 6.9.0 的文本转换不支持 `writing-mode`。同一行放大的数字或变重的字可用 SVG 内联文字样式。两种处理都需核对导出的字序、标点、间距和基线。

**短字组需要独立造型时，按局部制作。** 当字体试排保不住重要的逐字变宽、倾斜、跨行回锋、咬合或特殊笔画时，在允许作图且该字组可图像化的前提下，把新文案中需要造型的部分单独生成或绘制为[透明 PNG 字层](#select-usable-licensed-fonts)。试样保留参考中承重的字面大小、粗细、角度和笔画关系，逐字核对，并与图像和周边活字一起验收。段落、数字和必要说明继续可编辑。

构图靠[透视字形的收放](reference-analysis.md#拆解原稿的多行小字块)时，试排用已经定下的真实字句，对照该组上沿、下沿和近远端的比例，并用实际图像核对贴面和遮挡。各组独立试排。可编辑方案如果只能做到整组旋转，就继续用可用的局部变形或独立字层试出原稿的关系。需要物件遮住部分笔画时，排好字层与物件的前后顺序再判断读字效果。

**用小字平衡画面。** 先找主体的视觉重量和有意留白的位置。判断哪个空区适合用真实信息承接视线、平衡一侧的重图或建立近读层，哪个空区承担停顿或保持主体轮廓。例如主图在右侧很重时，可以把简短地点说明压在左下的浅底，用较深但克制的墨色稳住下缘；窄图边用贴边展签串起图窗，顶部留出足够空间让大字呼吸。用同一构图比较有无该字组的效果，确认它的位置、范围、密度和颜色确实改善了节奏。文案来自真实物件、地点、材料或观察。

**在整页和局部分别判定。** 整页远看核对次级字组的方向、密度和轻重，近看确认能读出文案并辨认它归属的对象。参考有多组错落小字时，在相近显示尺度裁出对应区域，核对新页如何承接各组的阅读关系。连续几页使用相同小字方案时，逐页确认该方案仍服务于本页内容。统一排法适合有意成组或需要比较的文字。若套用的排法抹掉参考中影响阅读的层次、字体与本页文字不合、或图注失去图像锚点，就重做相应部分。用可上屏的真实内容补足说明，并保留参考有意留下的空白和读字净区。

沿用 `type_system` 或当页排版方案记录小字的角色、实际文案、选中的字体与排法、所贴的图像或边界，以及它平衡哪块空区或衔接哪组图文。用 HTML 和 PPTX 的整页看视觉重量与留白，用同一区域近看变细、换行、裁切、对比和字图衔接。独立记录小字结论。若主要小字组没有层级，落位打破有意留白，或几个不同位置全套同样处理造成阅读和画面失衡，退回相应部分，即使大标题与整体画面已达标。

When a poster reference relies on visible material in a quiet area, note where the texture, broad light falloff and contact shadow are visible. Choose clear areas without text and the subject edge as comparison points. View equal-sized reference, HTML and actual PPTX crops or thumbnails without zooming in, then inspect the weakest letter contrast at viewing size. This checks whether the material actually contributes to the composition. Match the reference's degree of detail and the page's reading job.

## Display numerals and gradient lettering

Align large numerals, units and the line beneath them by their visible strokes. A leading 1, a degree sign and a small currency symbol have different side bearings. Look at the real headline on its photograph at presentation size. If a text frame reports overlap while the glyphs are clearly separated, record the two affected objects and the observed clearance for that pair. Recheck the affected pair after a font or wording change, including the actual PPT render.

When the reference uses a gradient **inside the letters**, note its direction, where the highlight falls across the word and whether the weakest-contrast stop stays legible on the final background. Try the actual word in the pilot. If editability matters, verify both that the text can be selected and that the editable text itself carries the fill. When inspecting a PPT Master export, look for the effective DrawingML text fill (`a:gradFill` on the run or its inherited text properties). A gradient on the surrounding shape or a flattened picture can look identical in a thumbnail. Confirm the result in the target presentation app.

## Background and lighting carry style too

Consider tinted glass when the reference calls for that material, or when the layout needs a clear reading area. First compare the whole page with text on the actual crop, using [image selection and treatment](image-selection.md). If the effect earns its place, choose its position from the line it supports or the image edge it connects. Plan the background showing through it, the direction and width of a highlight, and the layers behind and in front. A native transparent or gradient overlay can give a smoked-glass appearance. Frosted glass also needs real visual softening behind it. Inspect the result in context and at the weakest text contrast. If a panel breaks the composition when viewed as a whole, adjust its boundary, intensity or position. Preserve protected scientific images.

Identify the surface carrying the effect before adjusting it:

- A scientific color ramp can encode a measured value. Preserve the source mapping, legend and units. A decorative ramp on an adjacent header can compete with that scale. Set the header in solid ink if it makes the legend easier to read.
- A backdrop behind projected words can separate strokes from a busy photograph. Check the weakest part of the actual phrase. Try a quieter crop or move the phrase before darkening the image. Any local tonal adjustment needs the relevant image-edit permission. Keep protected figures intact and place text outside them when needed.
- Paper, stone and other artistic grounds can carry depth. Establish the large light and dark areas at thumbnail size, then inspect texture, quiet text regions and the foreground's contact or occlusion at presentation size. A darker silhouette and a finer grain solve different problems.
- A stage render may use one edge highlight to describe a dark product. If the reference echoes a metal reflection in a word, check the direction and hue against the product and test the faintest letter. Keep a technical table or a small caption legible in solid type when it serves a different role.
- A shadow can join an object to its surface, separate two overlapping paper layers, or belong to a photographed scene. Check the contact edge, direction and softness against other objects in the same scene. A cutout or flat diagram may call for no cast shadow at all.

When the reference relies on material or atmospheric depth, analyze its background as a composition: texture scale and contrast, pigment/tonal layers, light direction, soft shadows, edge transitions and quiet reading areas. Separate effects inside the slide from the border or drop shadow used only to display the portfolio image. A flat color plus a generic paper texture may lose the reference's defining depth.

Within the user's creative-image permission, independently generated textures, lighting environments or separate light/shadow assets may support the page. Choose them in the page design outline, harmonize their direction and color with the foreground photograph, and keep typography and necessary foreground objects separately editable. Inspect the whole composition for pasted-on subjects, implausible shadows, busy grain and lost contrast. This is optional art direction, not a requirement to add dramatic lighting to every deck. Do not relight or invent features in protected evidence; a creative environment for a real object must not be represented as its photographed setting. Record the actual treatment outside the slide.

## Inspect the result

Review the cover and the hardest mixed-type/image page at presentation scale and close-up. Check font role continuity, subject clearance, small-text contrast, crop/caption correspondence and optical spacing. Judge a poster's overall balance by looking at its type, image, light and negative space together. On an information page, verify the intended reading order by locating the main claim, evidence and details. A geometric pass establishes only the measurable layout.

Suggested optional profile fields: `type_relationships` (role, page family, placement, image anchor, purpose), `page_type_variations` (page, roles used, reason), `font_sources` (actual family/style, official source, license, local file), and `substitutions` (reference observation, chosen match, visual consequence). These are design records, not slide copy.
