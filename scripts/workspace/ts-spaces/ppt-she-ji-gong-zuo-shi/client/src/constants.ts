// Studio charter constants, taken from the user's own studio brief.

export const STAGES = [
  { n: 0, name: "需求立项", desc: "简报归档，明确主题、观众、页数与交付格式" },
  { n: 1, name: "内容策划", desc: "按 ppt_design 的故事线方法做内容研究 + 完整大纲：断言式标题、核心观点、证据、素材、页面类型" },
  { n: 2, name: "视觉方案", desc: "设计风格、主辅色、字体、网格、图标与图片规范、视觉节奏" },
  { n: 3, name: "正式制作", desc: "生成真正可编辑的 PPTX，文字、形状、图表尽量保持可编辑" },
  { n: 4, name: "逐页审查", desc: "每页渲染成图逐页检查，10 项清单全过才算数；另必跑 slide_overflow_check 溢出检测，无 error 才过关" },
  { n: 5, name: "交付", desc: "PPTX + PDF 预览 + 缩略图总览 + 资料来源说明" },
] as const;

export const SCENARIOS = [
  { value: "course", label: "课程答辩 / 教学" },
  { value: "competition", label: "竞赛路演" },
  { value: "business", label: "商业汇报" },
  { value: "academic", label: "学术报告" },
  { value: "training", label: "培训分享" },
  { value: "other", label: "其他" },
] as const;

export const MODES = [
  {
    value: "A",
    label: "模式 A · 全自动",
    desc: "输入主题后自动完成研究、大纲、设计、制作与审查，一次交付整套。",
  },
  {
    value: "B",
    label: "模式 B · 分阶段（默认）",
    desc: "先出大纲 + 视觉方案等你确认，再做 3–5 页样稿，样稿通过后完成整套。",
  },
  {
    value: "C",
    label: "模式 C · 已有 PPT 美化",
    desc: "上传原稿，分析内容与设计缺陷，保留关键信息重新设计，不擅自删内容。",
  },
] as const;

export const PAGE_TYPES = [
  "电影感封面页",
  "章节过渡页",
  "大图叙事页",
  "数据可视化页",
  "时间线与流程页",
  "案例分析页",
  "对比分析页",
  "图文混排页",
  "互动讨论页",
  "总结与行动建议页",
] as const;

export const REVIEW_ITEMS = [
  "内容完整、准确",
  "没有明显的 AI 模板感",
  "排版整齐",
  "字体大小合理",
  "图标风格统一",
  "图片质量足够",
  "无文字溢出、遮挡或错位",
  "页面之间具有视觉节奏",
  "没有内容空洞的页面",
  "符合实际使用场景",
] as const;

export const SCORE_DIMS = [
  { key: "content", label: "内容深度与准确性", weight: 30 },
  { key: "visual", label: "视觉设计与专业质感", weight: 25 },
  { key: "structure", label: "信息结构与叙事逻辑", weight: 20 },
  { key: "readability", label: "排版、图表与可读性", weight: 15 },
  { key: "fit", label: "场景适配与互动体验", weight: 10 },
] as const;

export const DESIGN_RULES = [
  "清晰的信息层级",
  "精准的网格布局",
  "合理的字体比例",
  "克制且统一的配色",
  "专业的图标与插图",
  "真实、高质量的图片素材",
  "充分但不过度的留白",
];

export const DESIGN_BANS = [
  "每页都使用相同的卡片布局",
  "随意使用渐变背景",
  "堆砌圆角矩形",
  "使用风格不统一的图标",
  "为了装饰而添加无意义图形",
  "正文过小、文字溢出或元素错位",
  "用大面积空白掩盖内容不足",
  "直接套用缺乏主题适配性的廉价模板",
];

export const SKILL_PIPELINE = [
  {
    name: "ppt_design · 内容策划",
    role: "每次开工第一步：SCQA / 金字塔原理组织故事线，断言式标题、页数预算、按信息选图表、CJK 排版规范——先定故事，再定版式",
  },
  {
    name: "frontend_design + ui_ux_pro_max · 视觉方案",
    role: "定视觉方向与主题母题，查字体配对、配色与布局体系；配色过对比度检查（正文 ≥4.5:1）才算定稿",
  },
  {
    name: "impeccable + taste_skill · 审美把关",
    role: "逐页打磨与反模板关：每页同版式、装饰横杠、整条色带、堆圆角卡片、假大空标题，命中即返工，不许靠换颜色蒙混",
  },
  {
    name: "theme_authoring · 主题规范",
    role: "视觉方案定稿后沉淀为品牌规范（色板、字体分工、页脚、版式要点），全篇与后续修订不漂移",
  },
  {
    name: "PPTX Skill（官方）+ PptxGenJS · 工程制作",
    role: "生成真正可编辑的 PPTX 并做结构校验；改稿用 python-pptx，图标用 Lucide，图片处理用 Sharp（工具箱 web-ppt-toolkit，均已实测可用）",
  },
  {
    name: "Slidev / Marp / asciinema · 备选路线",
    role: "交互网页演示走 Slidev，Markdown 快速成稿走 Marp，含终端演示的页面用 asciinema；故事阶段与 PPTX 路线完全相同",
  },
  {
    name: "slide_overflow_check · 交付前必跑",
    role: "对渲染出的 PDF 做文字溢出与页脚碰撞检测，有 error 先修页再重跑，无 error 才允许交付",
  },
];

export function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatTime(iso: string): string {
  const d = new Date(iso);
  const pad = (x: number) => String(x).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
