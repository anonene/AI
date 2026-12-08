<a name="runtime-and-commands"></a>

# 运行指南与命令

以当前环境实际可用的工具和路径为准。需要 Python 3.12+、Node.js 20+、Playwright 和 Chromium 浏览器，以及参考稿所用的字体。检查图片和 PDF 时还会用到 Pillow 和 PyMuPDF。命令中的 `python` 和 `node` 可换成本机对应的可执行文件。

## 默认工作目录

先确定本次演示文稿的工作目录。用户指定的路径优先。未指定时，有当前项目就在项目根目录下建一个子文件夹，例如 `<项目根>/<主题>-PPT/`。没有当前项目就在当前工作目录下建同样的子文件夹。参考稿或附件的位置用于读取原件。续做同一份稿时复用已经选定的工作文件夹。

新稿的调研底稿、原图拆解、逐页设计、素材、试排、评审存档、HTML 和 PPTX 都归入这个子文件夹。可把计划和底稿放在 `authoring/`，冻结的原图和评审原件放在 `authoring/private/`，试排和正式构建放在 `work/`。下面示例中的项目数据路径以所选工作文件夹为基准。从该文件夹运行命令时，示例中的 `scripts/...` 使用 Skill 安装目录下的绝对路径，并使用[自检报告显示的 Python](#official-conversion-dependency)。

修订已有演示项目时，优先复用其制作工作文件夹。若已有构建直接位于项目根目录且暂无制作工作文件夹，将新增的补丁、对照稿、临时素材和另存的成稿归入 `<项目根>/制作过程/`，在既定位置更新 SVG、备注、构建清单和版本关联的评审存档。导出时 `--out` 指向现有构建目录，`--pptx` 指向制作工作文件夹里的新版文件。

## 动手前检查制作阶段

先在[分阶段交接](stage-handoff.md)找到当前阶段和相关文件，再查看这一节的命令。每次动作开始前从同一个当前 Skill 目录调用检查和工具。用 `python scripts/workflow_version.py` 查看正文、引用和脚本的版本指纹。计划文件用全稿工作副本。参考清单阶段 `slides` 可只有临时 ID 和 `reference_use`，先配齐用户要求覆盖的原页。待审或已退回时，继续补充本关原图观察、事实或整改证据，归档该轮结论并交子代理复审。阶段通过后开始本关允许的动作。

| 阶段 | 动手前核对 | 本次放行范围 |
| --- | --- | --- |
| `outline` | 当前调研底稿的独立结论（适用时），完整参考拆解的独立结论与原图覆盖（有参考时），以及按项目需要从原图独立确定的关键判据。 | 定新稿页序、写逐页大纲。可以先写拟用素材和字体的规格、用途、出处计划及预期落位。 |
| `pilot` | 独立通过的全稿大纲和前置存档。全稿 `brief.pilot_pages` 列经过大纲审核的代表页 ID，涵盖各实质不同的页型和需要试出的原图关系。 | 一次只制作一个已指定的代表页。选取实际素材、调用生图、试字、写排版源文件和渲染试排均按该页 ID 执行。 |
| `full` | 当前已通过的全稿大纲。多页海报与采用独立原图判定的多页项目先获独立扩稿放行。采用独立原图判定时，当前代表页须覆盖全部已审难点，并有 HTML 与实际 PPTX 的独立判定。 | 制作其余页面的素材、SVG、排版文件、批量渲染和联系表。把多页图稿称为概念稿、小样或几何检查仍属于本阶段。 |

自编脚本用 `authoring_gate.py run` 启动。校验未通过时，子进程不会启动。生成器从环境变量 `REF_TO_PPTX_APPROVED_PAGES` 读取本次可制作的页面 ID 数组，在生成素材、SVG 及渲染前按该数组筛选。大纲阶段数组为空，只写规划。直接使用生图工具时，先运行对应阶段的 `check`，每个请求的页面范围与通过记录一致。已经生成的提前产物可作为待审草稿保留，后续使用前按当前阶段复核。没有参考时从简报和已提供的内容起步。

```bash
python scripts/authoring_gate.py check outline --plan authoring/reference-plan.json
python scripts/authoring_gate.py run outline --plan authoring/reference-plan.json -- python authoring/write_outline.py
python scripts/authoring_gate.py check pilot --plan authoring/plan.json --page p03
python scripts/authoring_gate.py run pilot --plan authoring/plan.json --page p03 -- python authoring/compose.py
python scripts/authoring_gate.py run full --plan authoring/plan.json -- python authoring/render_deck.py
```

使用 `plan_project.py write` 写新大纲也会先核对当前参考和调研。色调、字体试样或实际素材的选择使设计决定发生实质变化时，先同步大纲并归档受影响部分的复审，再继续。源素材文件尚未产出时可以先写预计路径和用途，实际制作后补绑定。

<a name="initialize-a-new-project"></a>

## 初始化新项目

有视觉参考时，先检查参考文件。只有简报时，从全稿视觉规范和逐页方案开始。

```sh
python scripts/inspect_reference.py reference.pptx --out authoring/private/reference-evidence.json
# Save and check authoring/style-profile.json before drafting the page plan.
python scripts/plan_project.py check-style --profile authoring/style-profile.json
python scripts/plan_project.py write --plan authoring/plan.json
python scripts/delivery_scope.py create --plan authoring/plan.json --file authoring/delivery-scope.json --basis "The user's requested full deliverable, reconciled against the outline"
# Build an isolated pilot with only the chosen canonical SVG and notes.
python scripts/build_html.py --spec authoring/pilot/deck.json --out work/pilot
```

先写逐页方案，再制作 SVG。命令会生成可读的 Markdown 大纲及素材与制作决定记录。制作配置需指向 `plan.json`、`style-profile.json`、SVG 源文件、演讲备注与布局约定。参考稿是图片时，应实际查看图像。检查脚本负责采集参考特征。脚本会拒绝对已有项目目录重复初始化。 [简报与逐页大纲](brief-and-outline.md) · [视觉规范与制作配置格式](style-schema.md)

在制作配置中加入 `"scope":"delivery-scope.json"`。这份文件列出**完整交付的页序**和确定该范围的依据，应在制作前保存。初始化会将这份范围与可更新的方案分开记录，刷新、审查和交付时均会核对。省略 `scope` 时，兼容流程会锁定首次初始化时的页序，因此应先确认当时的输入完整。旧项目可直接进行局部编辑。变更页数或页序前应先绑定交付范围。明确调整范围时，先更新预期页序，再执行 `delivery_scope.py bind --out <build> --file <new-scope.json> --basis "actual change decision"`，保留以往的范围记录。发现意外漏页时，应补齐缺页。

新项目需要逐页方案，用户明确要求省略时可跳过。刷新会核对页序、当前规划文档和图片文件内容，也支持已有旧项目。必要的素材使用事项必须先解决，才能导出。科研结论的准确性仍需依据原始材料核实。

生成大纲时，脚本默认从同目录读取 `style-profile.json`。视觉规范存放在其他位置时，使用 `--profile <file>`。包含 `visual_system` 的配置会检查全稿共用的文字与色彩定义，以及各页所选的页面类型和文字用途。共用规范变更后，应更新受影响页面的配置和 SVG，重新生成大纲、刷新项目并查看最新渲染。 [全稿视觉规范](visual-system.md)

<a name="complete-the-one-page-pilot"></a>

### 完成单页试排

保留完整大纲和全稿清单。选一页单独试排，沿用其固定页面 ID，为它另存逐页方案、制作配置和交付范围。将试排方案的页数和时长设为这一页，将适用要求、素材权限、出处和参考映射一并保留。独立原图判定的单页计划与全稿计划放同级，例如 `authoring/plan-dalian.json` 与 `authoring/plan.json`，共用 `authoring/private/` 中冻结的原图和报告。`authoring/pilot/deck.json` 可用 `"plan": "../plan-dalian.json"` 指向该计划。试排使用的视觉规范沿用全稿设置，只保留适用于该页的 `style_targets`，并把其页码映射为 `1`。全稿视觉规范和输出目录供后续制作使用。

以下预览命令可用 `--out work/pilot` 运行。检查 HTML，在源文件修正问题并重新渲染。登记当前 HTML 的检查结果后，用 PPT Master 导出这页，查看实际 PPTX 的渲染。两种格式均通过检查后，执行 `review_gate.py finalize --out work/pilot`。只交付 HTML 时，最终构建执行 `finalize-preview`。将观察和修改记回全稿大纲和视觉规范。多页海报与采用独立原图判定的多页项目，先由独立子代理[放行扩稿](#逐轮评审存档和扩稿放行)，再开始制作其余页。全稿采用已验收的试排源。其余页面源文件准备好后，执行 `build_html.py --spec authoring/deck.json --out work/my-deck`，再检查全稿。采用独立原图判定的项目按当前扩稿审批核验代表页。沿用旧格式的 `reference-detail-v2` 构建可参照[旧试排登记流程](pilot-scoring.md#最终交付核对试排)。

<a name="逐轮评审存档和海报扩稿放行"></a>

### 逐轮评审存档和扩稿放行

1. 调研、原图拆解和逐页设计每轮都保存子代理的完整原报告。返回后立即用 `review_archive.py content` 登记，通过和退回都登记。退回要求逐条写到当轮 `issues`。适用时先归档独立评审从原图确定的关键判据。修稿后送同一项独立复审，新一轮的 `--response` 说明每项怎么改、改在哪。文件默认放在计划文件旁的 `review-history/`。已构建项目修订用 `--archive <项目目录>/review-history` 接续原记录。完整拆解预检先于新稿大纲和生图。大纲预检通过后开始试排素材和制作。
2. HTML 和 PPTX 每轮由子代理亲自填写当轮审查表，保存其独立判定的完整原件，再用 `review_gate.py record --file` 登记。制作代理可按原样登记评审文件。原报告没有给结论的项目保持待审。有上一轮失败时，在新提交的该页对象中用 `response` 说明针对性修改。登记时保留当轮报告、版本与截图。试排原始评分同样逐轮保存，给 `check_pilot_scores.py check` 传入 `--archive work/pilot/review-history`。被退回后在新一轮用 `--response` 指向修改说明。
3. **扩稿由独立子代理放行。** 在剩余页开始制作前，将最新调研（如适用）、拆解和大纲的存档，连同测试各个难点的单页试排交给未参与撰写或制作的子代理。让它核对顺序，并亲自对照参考、当前 HTML 和实际 PPTX。适用时核对关键小字块的对应位置、字体特点、行款、疏密和图文关系。指出原图判据逐项是否已有证据，以及首轮遗留要求怎么复核。只验过标题、整体画面或可读性时给出退回要求。历史中保留实际放行或退回报告。只有放行通过并核对当前版本后，才开始画剩余页。拿不到独立结论时停在当前阶段。
4. 扩稿检查会核对当前全稿计划和已经通过的 HTML/PPTX 代表页。当独立原图判定适用时，按从原图确定的难点核对覆盖。同一版式页族可选多张各有实质难点的代表页。全稿初始化时再次校验，单页试排可以独立开始。全稿 `review-history/` 保留前置记录和各试排历史。交付预检自动生成 `review-history.md`，把该链接一起交给用户。制作过程中也可查看当前历史。

```bash
python scripts/review_archive.py content --plan authoring/plan.json --stage reference-study
python scripts/content_gate.py check-reference-study --plan authoring/plan.json
python scripts/content_gate.py check --plan authoring/plan.json --new-build
python scripts/review_archive.py expansion-form --plan authoring/plan.json --pilot work/pilot --output authoring/expansion-evidence.json
python scripts/review_archive.py expansion --plan authoring/plan.json --pilot work/pilot --reviewer REVIEWER_ID --verdict passed --report authoring/expansion-review.json --reviewer-sha256 REPORT_SHA256
python scripts/review_archive.py check-expansion --plan authoring/plan.json
python scripts/review_archive.py show --archive work/my-deck/review-history --output work/my-deck/review-history.md
```

另两类前置存档用 `--stage research` 或 `--stage page-plan`。扩稿通过报告使用子代理自己的 JSON。填写 `reviewer`、`verdict: "passed"` 和 `sequence`。`sequence` 按适用环节 `research`、`reference-study`、`page-plan`、`html`、`ppt` 分别写具体核验依据。海报试排用 `small_type` 按页面 ID 记录 `reference`、`html`、`ppt` 三处对应的小字观察。若原图确实无构图性小字，子代理写清查过的区域以及当轮决定。

采用独立原图判定时，先用 `expansion-form` 生成当前全稿计划、前置批准和实际样片的指纹，再交子代理亲自检查。通过报告保留表中的 `evidence_sha256`。子代理给出原报告路径与实际文件的 SHA-256，登记时传入 `--reviewer-sha256`。扩稿退回时用 `--verdict returned`，`--report` 可用原始 Markdown，并为每条要求重复传 `--requirement`。多个试排在两个命令中都重复传 `--pilot`。

### 原图判据与当前画面

使用原图的新 `reference-detail-v2` 项目、有原参考的海报，以及启用 `brief.reference_fidelity_protocol: "independent-relations-v1"` 的其他参考项目，采用独立原图判定。首先给独立子代理简报、原图 ID 与真实原参考的本地单页图片。参考如果是 PPTX 或 PDF，使用对应原页实际渲染的图片。归档评审前先请其独立收集关键关系、可否决条件和需要试出的难点。等这些原图判据形成后，再交设计或候选画面。

由评审自己保存完整 JSON，原文件在项目中保留。下面是一条记录的示例。图片用计划文件所在文件夹下的相对路径，可用 PNG、JPEG 或 WebP。记录图片文件的小写 SHA-256。原图和候选页裁区均使用从左上角起算的归一化 `[x, y, width, height]`，坐标为 0 至 1。

```json
{
  "reviewer": "<独立评审子代理 ID>",
  "workflow_sha256": "<workflow_version.py 输出的 sha256>",
  "references": {
    "r1": {
      "image": "private/reference-01.png",
      "sha256": "<原参考图片 SHA-256>",
      "relations": {
        "rock-type-overlap": {
          "region": [0.42, 0.19, 0.26, 0.41],
          "observation": "岩尖从英文第三层的中段穿出，盖住下段笔画，两侧露出的字母仍可辨认。",
          "failure": "山岩与整组标题上下完全分离，或遮住两侧用于辨识的字母。",
          "challenge": "peak-overlap"
        }
      }
    }
  }
}
```

将原始 JSON 路径和原文件 SHA-256 分别登记到 `content_intake.reference_study.fidelity_receipt` 和 `fidelity_receipt_sha256`，随参考拆解通过并归档。相应页面在 `design.reference_fidelity` 中将 `r1:rock-type-overlap` 映射到新画面的实际局部坐标。不同参考可使用相同的难点 ID，前提是确实能用同一个代表页证明这种处理。适用于正式逐页验收、无须独立试出的关系用 `"challenge": null`。大纲审核时同时检查 `brief.pilot_pages` 是否覆盖全部需要试出的难点。`authoring_gate.py check pilot` 的通过结果可按页面 ID 核对所覆盖的难点。完成单页试排时保留该页适用的关系和判据，评审后来若修正了原图依据或裁区，重新核对受影响的计划与画面。

逐页设计的独立原报告也用 JSON。保留 `reviewer`、`workflow_sha256`、`draft_sha256`（`content_gate.py fingerprint --plan <计划文件>`）、`items` 与 `issues`。`items` 和 `issues` 原样写入 `plan_review`，每个页面和原图关系需要一个 `reference-relation:<页面 ID>:<原图 ID>:<关系 ID>` 关键检查。由子代理给出原文件路径与 SHA-256，再按[内容审核](content-intake.md)的 `receipt` 和 `receipt_sha256` 字段登记。方案变更后重新获取本轮原报告。

正式验收 HTML 和实际 PPTX 时，用 `review_gate.py checklist` 生成当轮评审表。它包含冻结的逐条判据和本地整页、裁图对照路径。最终 PPTX 审查可核对原图、HTML 和实际 PPTX 的相应位置。整页检查构图和疏密，再放大当前判据的局部。独立评审用原表填写每个适用判据的实际观察及结论，保留当前截图和清单指纹。评审将原件留在项目目录，并交回实际路径与自己计算的原文件 SHA-256。正式登记使用同一个未改写的文件。

```sh
python scripts/review_gate.py checklist --out work/my-deck --stage html --output work/my-deck/html-checklist.json
python scripts/review_gate.py record --out work/my-deck --stage html --file work/my-deck/html-reviewer-raw.json --reviewer-sha256 REPORT_SHA256
```

PPTX 各用一份表和原始报告，两个命令都换为 `--stage ppt`。多页终审表包含相邻页的 `deck-variation` 检查。只有原报告中已有明确判断的项目才登记通过。一个阶段的顺利导出、清晰文字或技术质检只支持对应检查。缺少关系、关键条件失败或版本过期时，根据原报告修源并复核真实渲染。最后按实际页序看整套，发现不同页面被套成同一布局就回到其对应的原稿关系复核。

在现有项目采用这套流程时，保留旧稿、素材和原有报告。用当前安装版脚本、原参考和当前计划重建受影响的审批链与输出。新格式下通过的判断以本轮独立原件和实际截图为依据。

<a name="preview-and-inspect"></a>

## 预览与检查

采用独立原图判定时，HTML 和 PPTX 登记使用[当前逐项表与评审原文件](#原图判据与当前画面)里的 `--reviewer-sha256` 命令。下方简化记录示例用于普通页与旧构建。

```sh
node scripts/render_check.cjs --out work/my-deck
python scripts/review_gate.py pending --out work/my-deck --stage html
```

预览优先使用本机可启动的 Edge 或 Chrome，也可使用 Playwright Chromium。需要指定浏览器时加 `--channel msedge`、`--channel chrome` 或 `--channel chromium`。外部 Playwright 安装可以用 `--playwright-module /path/to/node_modules/playwright` 指定。查看 `pending` 列出的页面，为每页记录一项具体的视觉检查结果。单页示例为 `review_gate.py record --out work/my-deck --stage html --pages 1 --observation "The two plot areas start on the same visible edge and both legends are fully visible."`。批量登记时，在逐页检查后写成以页码为键的 UTF-8 JSON 对象。

```json
{
  "1": "The two plot areas start on the same visible edge; both legends are fully visible.",
  "2": "The three stage labels sit above their corresponding arrows and leave a clear gap."
}
```

执行 `python scripts/review_gate.py record --out work/my-deck --stage html --file html-observations.json`。各阶段都会核对页数、页序、逐页源文件或导出结果的指纹，以及截图文件内容。记录缺失、过期，或把同一段观察用于不同截图时，页面仍会标为待检，旧记录也适用这项检查。仅更换页码的通用观察也算复用。应重新检查这些页面，可沿用与当前证据一致的逐页记录。若接受替代字体，须明确登记，报告会记录这项替换。

用户只要求 HTML 预览时，以 `review_gate.py finalize-preview --out work/my-deck` 收尾，报告会标记 `ppt_verified: false`。交付完整 PPTX 则需完成 HTML 和 PPTX 两轮检查。预览语言随视觉规范设置，中文规范会生成中文导航。

采用视觉参考的项目还要对照实际参考稿与代表页，逐项检查视觉规范中的 `style_targets`，然后执行 `python scripts/style_review.py record --out work/my-deck --file style-assessment.json`。指定的对照记录须齐备、通过且对应当前版本，之后才可确认预览或导出 PPTX。 [风格保真检查及记录格式](style-fidelity.md)

新项目采用 `reference-pair-v1`。先执行 `python scripts/style_review.py compare --out work/my-deck --reference private/reference.png --page 1`。参考是缩略图拼版时，可用 `--crop X Y W H` 指定裁切区域。查看生成的对照图和实际页面，记录参考稿特征、调整理由和仍存在的差异。差异有待解决或对照图已过期时，审查暂不通过。对照图供项目审查使用，应作为私有证据保存。

淡雾、投影、图窗边缘等关系需要近看时，用 `compare --regions regions.json` 生成[局部对照](style-fidelity.md#局部对照关键区域)，随后在实际 PPTX 渲染的相应区域复查。

### 记录海报整页局部和字组

#### 生成并填写海报逐项审查表

新海报的 HTML 和实际 PPTX 渲染各生成一份表。用已审的原图和当前大纲自动列出所有小字组、原稿裁区、原稿行列数、拟用实际文案与位置。子代理拿原图和这一轮实渲逐项填 `reviewer`、`observation` 及各条的 `status`。保留表里当前截图和清单指纹。每个字组分别核对文案与行列、字形、间距与疏密、落位和图文关系。整页还核对小字覆盖、小字总体分布、标题与层级、图像叠层和实渲完整性。省略项也留在表中复核其影响。采用独立原图判定的其他页也用此命令生成对应判据表，两阶段各查看当轮原始证据。

```sh
python scripts/review_gate.py checklist --out work/my-deck --stage html --output work/my-deck/html-poster-checklist.json
python scripts/review_gate.py record --out work/my-deck --stage html --file work/my-deck/html-poster-checklist.json
```

PPTX 验收使用 `--stage ppt` 并重新生成对应的表。每条文案行列项里的 `observed_lines` 填实际看到的行或列数，整组消失填 0，待核对可留空。标 `passed` 时，必须与表中的 `expected_lines` 一致。漏项或旧版表会被拒绝。任何 `failed` 或 `pending` 都不会放行，已提交的失败随评审归档并登记待修问题。修复后按新截图重审涉及的项目。

各类页面如用了实景 AI 改图，这条命令也会在 `photo_edit_checks` 中生成逐图核对项。以原制作计划目录为基准定位保留的实拍原片，对照当前渲染核对主体身份、结构、位置关系，以及实际改动是否在允许范围。任一项未通过就退回。制作时 `authoring_gate.py` 报告列出 `photo_inputs`，自编处理脚本可从 `REF_TO_PPTX_PHOTO_INPUTS` 取得实际底图路径。调用 AI 编辑时把对应底图文件实际传给工具。

明确要求整套以独立艺术海报呈现时，在计划 `brief.presentation_intent` 写 `"poster-series"`。混合类型稿在采用海报设计的页面写 `design.editorial_poster: true`。有实际视觉参考时逐页写 `reference_use`，选主参考或说明无直接对应原页的延伸，并给该页设置可观察的样式目标。这一模式用于文旅、艺术和杂志式海报。科研页沿用原有验收。既有工程继续使用所建版本的记录格式。

用 `review_gate.py record --file` 分别给 HTML 和实际 PPTX 保存整页、局部和字组三条摘要。已有密度协议的页继续加 `density` 字段。每项都须有不同的当前页实际观察及 `passed`、`failed` 或 `pending`。下例是旧版记录格式，也可用于理解新版完整审查表中的 `poster` 摘要字段。新版海报用上面生成的整张表审核。

采用新海报逐项设计的页面在每轮记录实际子代理的 `reviewer` ID，它应与 `content_intake.author` 不同。子代理按当前像素和设计提供验收意见，记录随同截图和页面计划版本核对。

```json
{
  "1": {
    "observation": "大字和照片在边界处交错，人物与完整题名都能辨认。",
    "reviewer": "<实际评审子代理 ID>",
    "poster": {
      "composition": {"status": "passed", "observation": "参考中的人物横跨明暗交界，在横屏里改成头肩跨界，同时维持相邻空区。"},
      "detail": {"status": "passed", "observation": "图窗外的短签定位对象，旁边两行观察解释反光，另外一侧的留白保住轮廓。"},
      "roles": {"status": "passed", "observation": "两个并列题签同级，日期与材质说明可凭不同字形与疏密读成两种信息。"}
    }
  }
}
```

### 记录逐页密度与细节

计划采用 `page-density-v1` 时，HTML 和实际 PPTX 都要逐页看完后再登记。常规观察仍写实际位置或图文关系。`density.observation` 写出看到的主次信息、图文和背景细节，并说明它们如何完成计划。留白例外要回看用户的实际要求或指定参考。失败写 `failed`，尚未确认写 `pending`。改稿后查看当前渲染，只有达到该页要求时才标 `passed`。

```json
{
  "1": {
    "observation": "三个实拍窗口的编号与右侧路线的三个节点一一对应。",
    "density": {
      "status": "passed",
      "observation": "入口全景、展区局部和出口三张图承担不同讲述任务。右侧地图把三个节点连成一条路，图注与路线都可读。"
    }
  }
}
```

这份 JSON 继续用 `review_gate.py record --file` 登记。单页也可同时传入 `--observation` 和 `--density-observation`，用 `--density-status` 记录结论。检查会将结论与当页计划和截图版本绑定。HTML 的密度记录缺失、过期或未通过时先修复再导出。实际 PPTX 也通过后才交付。

<a name="known-failures-survive-a-replacement-assessment"></a>

### 记录问题并复核修复结果

未达成的视觉目标和已登记的差异会自动写入 `review-findings.json`。用户或制作过程中发现的具体视觉问题也要记录。

```sh
python scripts/review_findings.py open --out work/my-deck --stage html --page 2 --origin user --issue "Caption crosses the visible picture edge"
python scripts/review_findings.py resolve --out work/my-deck --id F0001 --observation "Moved the caption below the picture; inspected its clear gap and local alignment in the new render."
```

修改后刷新项目、重新渲染并查看实际页面，确认问题解决后再关闭记录。已被判定不合格的相同截图仍不能通过。截图文件发生变化后，也要查看对应问题是否真正修复。用户明确接受某项有意保留的差异或变更要求时，可在 `resolve` 中使用 `--accepted-basis "actual user decision"` 记录实际决定。HTML 阶段仍有未解决的问题时，导出会被阻止。PPTX 阶段发现问题时，可重新导出验证修复，待问题关闭后再交付。用 `check --out <build>` 核对两个阶段的问题是否全部关闭。问题和修复记录应随项目保留。

<a name="official-conversion-dependency"></a>

## 安装运行环境与官方转换工具

从 Skill 安装目录运行一键安装。需要 Python 3.12+ 和 Node.js 20+（含 npm）。仅检查现有环境时加 `--check`。如果下载中断，重新运行安装命令即可重试。后续运行 Python 脚本时，用报告显示的解释器。

```sh
python scripts/setup.py
python scripts/setup.py --check
```

完整的官方 PPT Master 从 6.9.0 起均可使用。安装脚本会复用找到的兼容版本，缺少时安装官方 6.9.0。可以给安装检查和导出传 `--ppt-master "PPT Master 安装目录"`，或设置 `PPT_MASTER_SKILL_DIR` 供后续命令使用。 [安装步骤](../README.md#安装)

阅读 PPT Master 的 `SKILL.md`，运行署名检查，再查看它规定的流程选择方式。此项目的导出脚本通过官方快速转换接口，处理已经制作完成的 SVG 源文件。用户要求直接编辑原生 PPTX 时，使用 PPT Master 官方的原生编辑流程。保留上游声明和检查，并依据当前任务的授权判断是否需要请用户确认。

```sh
python scripts/export_pptx.py --out work/my-deck --pptx work/my-deck/result-v1.pptx
```

导出脚本会拒绝过期的源文件和审查记录，核对转换器版本，运行上游署名与质量检查，并保留中间目录。导出和最终检查都会验证实际 PPTX 文件、逐页制作的文字内容及备注数量。回读文件可发现文字丢失和异常狭小的原生文本框。查看渲染结果时，应与原材料对照，确认标签、单位和结论清楚无误。

### 保留图表数据和表格单元格的编辑性

当用户需要在 PowerPoint 中直接改数据或单元格时，先用真实数据完成包含这类对象的单页试排。按当前使用的 PPT Master 中的 `references/native-data-interface.md` 编写与可见 SVG 一致的 JSON 和相应的 `data-pptx-replace-with="chart"` 或 `"table"`。在需要确保原生化的具名分组上添加 `data-ref-to-pptx-native-data="required"`，由此把要求绑定到项目源稿中。新画的 SVG 先同步图形和数据，再运行上游的 `stamp_native_fallbacks.py <svg-file-or-directory> --write`，随后初始化或刷新预览。

标记会在导出时启用 PPT Master 的原生图表与表格转换，并回读此工程内的有效图表和表格标记。已有有效标记需要一次启用时，也可给 `export_pptx.py` 加 `--native-charts-and-tables`。当前数据回读覆盖标准柱形、条形、折线、面积、饼、圆环和雷达图。表格按上游 `ppt-master.semantic-table.v2` 格式填写。用 `pptx-report.json` 和最终交付报告查看通过核验的对象。对图表核对类型、类别、系列及嵌入数据，对表格核对实际单元格。

在目标软件打开试排，检查改一项数据或一个单元格后是否出现预期变化，再对照 HTML 核对布局和单位。只有图片形式的科学原图时，保留来源和内容，按用户授权处理。在交付里说明图表、形状和照片各自可执行的编辑。

<a name="font-saving-reminder-at-delivery"></a>

### 交付时提醒嵌入字体

交付已验证的可编辑 PPTX，并列出实际使用的特殊字体。每次交付时附一条简短的嵌入提醒。收件人可在桌面版 PowerPoint 中嵌入已安装且授权允许嵌入的字体。这一步可由收件人在收到文件后完成。在 Windows 版 PowerPoint 中打开 **文件 → 选项 → 保存 → 在文件中嵌入字体**（**File → Options → Save → Embed fonts in the file**）。如果后续还要编辑，选择 **嵌入所有字符**（**Embed all characters**），再保存 PPTX。 [Microsoft 字体嵌入说明](https://support.microsoft.com/zh-cn/office/fonts/benefits-of-embedding-custom-fonts)

<a name="score-a-reference-pilot-on-the-delivered-render"></a>

### 用实际导出结果给参考试排评分

试排需要按参考稿评估风格保真度时，将已确定的评分表和独立审查记录随构建产物保存。HTML 通过检查后，导出单页 PPTX，用实际 PPTX 渲染器生成截图，然后执行以下命令。

```sh
python scripts/check_pilot_scores.py check --rubric pilot-rubric.json --review pilot-review.json
```

命令返回非零退出码时，回到造成试排失败的源文件修正。评分通过后，还要完成当前 HTML、PPTX 和问题记录的各项检查。扩展到全稿前，将通过审查的观察记入完整大纲和视觉规范。 [审查交接与评分格式](pilot-scoring.md)

<a name="verify-the-actual-pptx"></a>

## 检查实际导出的 PPTX

当前环境提供 Artifact Tool 模块时，可执行以下命令。

```sh
node scripts/render_pptx.mjs --out work/my-deck --artifact-module /path/to/@oai/artifact-tool/dist/artifact_tool.mjs
python scripts/review_gate.py pending --out work/my-deck --stage ppt
python scripts/review_gate.py record --out work/my-deck --stage ppt --file ppt-observations.json
python scripts/review_gate.py finalize --out work/my-deck
```

Artifact Tool 模块由当前环境提供，可用时传入它的实际路径。否则，可从 PowerPoint 或其他可用的 PPTX 渲染器导出每页 PNG，再用 `record_external_render.py` 登记。脚本会对实际 PPTX 和各页截图计算哈希，将它们与审查记录对应起来。检查 PPTX 时应使用它的实际截图，并在交付前确认所用渲染器可用。

可用环境变量 `PPT_FONT_DIRS` 指定额外的字体目录，多个目录使用当前系统的路径分隔符。检查会记录稳定的系统或用户字体目录，供后续复现。

HTML 和 PPTX 都可以用 `--pages 3 --observation "…"` 登记单页，或用 `--file` 传入逐页观察。各制作深度均使用同样的渲染和源文件检查。源文件的固定画布决定构图和宽高比，预览的缩放倍数决定显示大小。查看实际 PPTX 时，检查字体映射、换行和裁切，尤其留意同一个 SVG 在原生渲染中的表现。

<a name="native-editable-picture-crops"></a>

## 保留可编辑的原生图片裁切

制作嵌套图片裁切时，使用归一化的 `viewBox`，其中仅包含一个内层图片，设为 `x=0 y=0 width=1 height=1`，并指定 `preserveAspectRatio=none`。登记素材出处后，内层图片保持匿名。外层容器只用规范支持的裁切属性。在其外侧的表现分组上标记明确的背景角色和单图透明度。已有像素坐标裁切可通过 `python scripts/normalize_picture_crops.py <build>/project/svg_output` 转换，同时保留可见的图框。随后刷新 HTML 并检查。超出原图范围的裁切会被拒绝。应在批准视觉效果前完成这项检查。

初始化时，匿名内层图片使用最近的具名外层容器登记素材出处。遇到像素坐标的裁切路径，脚本会拒绝转换该文件。先把裁切路径和图片改用同一套归一化坐标，再继续处理。已经归一化的裁切路径会保留。

对于不规则的带形照片裁切，使用当前 PPT Master 中仅作用于图像的 `clipPath` 规范。一个局部路径或多边形即可生成原生自定义图片形状。注意半透明的盖层可能露出原图的矩形接缝。按上游文档 `references/shared-standards-core.md` 第 1.2 节制作，并检查实际导出的 PPTX。

<a name="irregular-picture-geometry-in-office-renderers"></a>

### 在 Office 渲染器中检查不规则图片形状

自定义图片形状在浏览器中的裁切和在 Office 中的图片填充可能有差异，即使轮廓吻合也要查看照片内容。一次 WPS 12.0 检查中，铺满全页的原图裁为较窄的带状区域后，轮廓得以保留，但照片被压缩到这段轮廓的范围内。对照实际 PPTX 渲染才发现这个问题。

当裁切区域只占原图的一部分时，让图片外框贴合可见范围。

1. 计算曲线的**真实极值**。对于贝塞尔曲线，需同时考虑曲线内部的极值点。
2. 用极值确定的矩形作为外层嵌套 SVG 的 `x`、`y`、`width` 和 `height`，在归一化 `viewBox` 中保留它对应的原图区域。
3. 在外层容器上加 `data-pptx-crop="1"` 和 `overflow="hidden"`。将裁切路径用在唯一的匿名内层图片上，并设置 `x=0 y=0 width=1 height=1` 及 `preserveAspectRatio=none`。
4. 让裁切路径与原图使用同一套归一化坐标。避免按裁切后的图框再次归一化路径。具有语义的背景角色写在外侧的表现分组上。
5. 在 HTML 和实际 PPTX 中找同一个容易识别的对象，比较其宽、高和相对于图框的位置。轮廓相同后，还要核实照片内容有无被拉伸或移位。

按当前转换器的文档使用裁切功能，可保留可编辑的原生图片形状、裁切范围和原图比例。沿用已通过完整性校验的转换器实现，并保留幻灯片的可编辑文本。换用其他渲染器版本时，应重新核对效果。
