// Actions for the PPT 设计工作室 space.
//
// The space is the studio's front desk and workshop board: briefs are filed
// here, production is dispatched to a background studio task
// (ctx.agent.spawnTask) that follows the charter in the playbook, and the
// task reports back through `jobUpdate`. Deliverable files are stored as
// blobs via `attachDeliverable`; nothing is ever shown as delivered unless
// a real file was attached.

import { defineAction, z, type ActionsModule, type Ctx } from "@hatch/space-sdk";
import { asc, desc, eq } from "drizzle-orm";
import * as schema from "./schema";

type ProjectRow = typeof schema.projects.$inferSelect;

const STAGE_NAMES = ["需求立项", "内容策划", "视觉方案", "正式制作", "逐页审查", "交付"];
const SCENARIO_NAMES: Record<string, string> = {
course: "课程答辩 / 教学",
competition: "竞赛路演",
business: "商业汇报",
academic: "学术报告",
training: "培训分享",
other: "其他",
};

function parseFormats(json: string): string[] {
try {
const v: unknown = JSON.parse(json);
if (Array.isArray(v)) return v.filter((x): x is string => typeof x === "string");
} catch {
/* fall through */
}
return ["PPTX"];
}

function parseReview(json: string): boolean[] {
const fallback = Array.from({ length: 10}, () => false);
try {
const v: unknown = JSON.parse(json);
if (Array.isArray(v) && v.length === 10) {
return v.map((x) => x === true);
}
} catch {
/* fall through */
}
return fallback;
}

function weightedScore(p: ProjectRow): number | null {
const parts: Array<[number | null, number]> = [
[p.scoreContent, 30],
[p.scoreVisual, 25],
[p.scoreStructure, 20],
[p.scoreReadability, 15],
[p.scoreFit, 10],
];
if (parts.some(([s]) => s == null)) return null;
const total = parts.reduce((acc, [s, w]) => acc + ((s?? 0) * w) / 100, 0);
return Math.round(total * 10) / 10;
}

// Overall project progress (0–100), computed from real signals only:
// pipeline stage 60 + outline completeness 15 + review checklist 15 +
// deliverables 10. A delivered project is always 100; anything else is
// capped at 99 so 100% unambiguously means "delivered".
function progressOf(
p: ProjectRow,
outlineCount: number,
deliverableKinds: string[],
): { percent: number; reviewPassed: number } {
const reviewPassed = parseReview(p.reviewJson).filter(Boolean).length;
if (p.status === "delivered") return { percent: 100, reviewPassed };
const stagePart = (Math.min(Math.max(p.stage, 0), 5) / 5) * 60;
let outlinePart = 0;
if (p.pageCount && p.pageCount > 0) {
outlinePart = Math.min(outlineCount / p.pageCount, 1) * 15;
} else if (outlineCount > 0) {
outlinePart = 15;
}
const reviewPart = (reviewPassed / 10) * 15;
const deliverablePart = deliverableKinds.includes("pptx")
? 10
: deliverableKinds.length > 0
? 5
: 0;
const percent = Math.round(
stagePart + outlinePart + reviewPart + deliverablePart,
);
return { percent: Math.min(percent, 99), reviewPassed };
}

function projectSummary(p: ProjectRow, progress: number) {
return {
id: p.id,
topic: p.topic,
scenario: p.scenario,
audience: p.audience,
mode: p.mode,
stage: p.stage,
stageName: STAGE_NAMES[p.stage]?? "",
status: p.status,
gate: p.gate,
pageCount: p.pageCount,
durationMin: p.durationMin,
totalScore: weightedScore(p),
progress,
taskStatus: p.taskStatus,
createdAt: p.createdAt.toISOString(),
updatedAt: p.updatedAt.toISOString(),
};
}

async function addEvent(
ctx: Ctx,
projectId: number,
kind: "note" | "stage" | "review" | "score" | "deliverable" | "task" | "gate",
text: string,
) {
const db = ctx.db<typeof schema>();
await db.insert(schema.projectEvents).values({ projectId, kind, text});
}

async function touchProject(ctx: Ctx, id: number, patch: Partial<ProjectRow>) {
const db = ctx.db<typeof schema>();
await db
.update(schema.projects)
.set({...patch, updatedAt: new Date()})
.where(eq(schema.projects.id, id));
}

function briefText(p: ProjectRow): string {
const needs: string[] = [];
if (p.needsCases) needs.push("真实案例");
if (p.needsData) needs.push("数据与图表");
if (p.needsImages) needs.push("高质量图片素材");
if (p.needsInteraction) needs.push("互动环节");
const lines = [
`主题：${p.topic}`,
`使用场景：${SCENARIO_NAMES[p.scenario]?? p.scenario}`,
`目标观众：${p.audience || "（未指定，按场景推断并在回报考中说明）"}`,
p.purpose? `演示目标：${p.purpose}`: "",
`预计页数：${p.pageCount?? "由你按内容深度决定"}`,
`演讲时长：${p.durationMin? `${p.durationMin} 分钟`: "未指定"}`,
`内容需求：${needs.length? needs.join("、"): "按场景常规配置"}`,
`输出格式：${parseFormats(p.formatsJson).join("、")}`,
`运行模式：${p.mode}`,
p.sourceFileName? `用户已上传原稿文件：${p.sourceFileName}（在本空间的交付物中，kind=source_upload）`: "",
];
return lines.filter(Boolean).join("\n");
}

function buildTaskMessage(p: ProjectRow, phase: "start" | "after_outline" | "after_sample" | "resume"): string {
const header = [
"你现在是「PPT 设计工作室」的制作团队（内容策划 + 视觉设计 + PPT 工程 + 质量审查），按本空间章程工作。",
"技能流水线（2026-12-03 新装技能已全部接入，以下为必执行项；每项都要真正读技能文件、跑对应工具，并在回报的 note 里留下「技能执行记录」逐项交代用了什么、产出什么；确实与本项目无关的项写明跳过原因，不许默默跳过，更不许假装用过）：",
"1) 内容策划用 ppt_design（~/workspace/custom-skills/ppt_design/SKILL.md）：开工前先读 references/storytelling.md、playbooks.md、design-system.md，中文稿再读 cjk-decks.md，有数据页读 chart-choices.md。先写清一句话核心信息（断言句，不是主题词）、每页断言式标题与页数预算、每页需要的证据；标题只是主题词的页直接砍掉或重写。一页只讲一个信息，证据先于文案。",
"2) 视觉方案用设计四件套：frontend_design（~/workspace/custom-skills/frontend_design/SKILL.md）定视觉方向与主题母题；ui_ux_pro_max（~/workspace/custom-skills/ui_ux_pro_max/SKILL.md）查字体配对、配色与布局数据；impeccable（~/workspace/custom-skills/impeccable/SKILL.md）做逐页打磨标准；taste_skill（~/workspace/custom-skills/taste_skill/SKILL.md）做反模板关——命中模板化俗套（每页同版式、装饰横杠、整条色带、堆圆角卡片、假大空标题）即返工，不许靠换颜色蒙混。配色必须过对比度检查（ppt_design 自带 scripts/contrast.py：正文 ≥4.5:1，大字 ≥3:1）。",
"3) 视觉方案定稿后用 theme_authoring（~/workspace/custom-skills/theme_authoring/SKILL.md）把主辅色、字体分工、页脚与版式要点沉淀为一份品牌规范（brand.yaml 或等价的规范记录，写进视觉方案的 gridNotes/iconNotes 回报），保证全篇与后续修订不漂移；项目已定的字体分工表与配色规范以项目记录为准，技能不得擅自推翻。",
"4) 工程底座用官方 PPTX Skill（~/workspace/custom-skills/pptx/SKILL.md）的设计规范与 QA 流程 + 工具箱 ~/workspace/tools/web-ppt-toolkit/（已实测可用的真实包）：生成新稿优先 PptxGenJS 4.0.1，改已有稿用 python-pptx；图标用 Lucide，图表优先 PPTX 原生可编辑图表、复杂关系图可用 Mermaid/ECharts 出图，图片处理用 Sharp。需要交互网页演示时改走 slidev（~/workspace/custom-skills/slidev/SKILL.md），Markdown 快速成稿走 marp（~/workspace/custom-skills/marp/SKILL.md），含终端演示的页用 asciinema（~/workspace/custom-skills/asciinema/SKILL.md）——选哪条路线在技能执行记录里写明。",
"5) 交付前必跑 slide_overflow_check（~/workspace/custom-skills/slide_overflow_check/SKILL.md）：把成稿渲染成 PDF 后执行 python3 ~/workspace/custom-skills/slide_overflow_check/scripts/check_overflow.py <PDF路径> --json，有 error 先修页再重跑，直到无 error；检查结论（页数、问题数）写进技能执行记录。再叠加 ppt_design 的 references/qa-checklist.md 做审查者视角复核。",
"铁律：内容质量优先，拒绝模板化和 AI 味；涉及事实、数据、政策、历史时核实来源并在交付说明中列出；不得虚构文件、工具调用或审查结果——环境做不到的事就在回报里如实说明。",
"",
"",
briefText(p),
"",
];
const reportHow = [
"",
"在每个阶段完成时调用本空间的 jobUpdate 动作（artifact 动作，slug=ppt-she-ji-gong-zuo-shi）回报：阶段推进（stage）、大纲页（outlinePages，含每页标题/核心观点/具体内容/素材需求/页面类型/讲稿备注）、视觉方案（design）、审查勾选（reviewChecks，10 项布尔数组）、五维评分（scores）、以及 note 说明。note 里必须包含「技能执行记录」：逐项写明 ppt_design、设计四件套（frontend_design / ui_ux_pro_max / impeccable / taste_skill）、theme_authoring、所选制作引擎（PptxGenJS / python-pptx / Slidev / Marp）、slide_overflow_check 的实际使用情况与结论，跳过的写明原因。",
"生成的文件（PPTX、PDF 预览、缩略图总览）用 attachDeliverable 动作以 {\"$file\": \"<文件路径>\"} 方式附加，kind 分别为 pptx / pdf / thumbnails。只有真实生成成功的文件才附加。",
];
let phaseText: string[] = [];
if (phase === "start") {
if (p.mode === "A") {
phaseText = [
"依次完成：内容研究 → 完整大纲 → 视觉方案 → 全套制作 → 逐页渲染审查（10 项）→ 五维自评（目标 ≥90）→ 交付。每完成一个阶段就回报一次 jobUpdate，最后 stage=5、status=delivered。",
];
} else if (p.mode === "C") {
phaseText = [
"先读取用户上传的原稿（source_upload），逐页分析内容与设计缺陷，在保留全部关键信息的前提下重新设计。先回报诊断 + 新大纲 + 视觉方案（stage=2），再完成整套制作、逐页审查、自评与交付。",
];
} else {
phaseText = [
"只做前两步：1) 内容研究并产出完整大纲（每页：标题、核心观点、具体内容、所需图片/图表、页面类型、讲稿备注）；2) 视觉方案（设计风格、主色、辅助色、标题字体、正文字体、网格与页边距、图标与图片规范）。回报 jobUpdate 时设 stage=2、gate=\"outline\"、status=\"awaiting_confirm\"，然后停下等用户在空间里确认，不要继续制作。",
];
}
} else if (phase === "after_outline") {
phaseText = [
"用户已确认大纲与视觉方案。按已定大纲和视觉方案制作 3–5 页样稿（封面 + 2–3 页典型内容页 + 1 页图表/对比页），渲染成图逐页自查，把样稿 PPTX 以 kind=pptx 附加（文件名注明“样稿”），回报 jobUpdate 设 gate=\"sample\"、status=\"awaiting_confirm\"，然后停下等确认。",
];
} else if (phase === "after_sample") {
phaseText = [
"用户已确认样稿。完成整套 PPT：全页制作 → 逐页渲染审查（10 项全过或在 note 中说明未过项）→ 五维自评（目标 ≥90，不达标就返工问题页）→ 交付 PPTX + PDF + 缩略图总览，并回报 stage=5、status=delivered。",
];
} else {
phaseText = [
`该项目当前处于阶段「${STAGE_NAMES[p.stage]?? ""}」，请从当前状态继续未完成的工作，并按阶段回报 jobUpdate；模式 B 注意在 gate 处停下等确认。`,
];
}
return [...header,...phaseText, "",...reportHow].join("\n");
}

async function dispatch(
ctx: Ctx,
p: ProjectRow,
phase: "start" | "after_outline" | "after_sample" | "resume",
): Promise<{ dispatched: boolean; taskError: string | null}> {
const nextCount = p.dispatchCount + 1;
try {
const res = await ctx.agent.spawnTask(buildTaskMessage(p, phase), {
expectsAction: "jobUpdate",
dedupeKey: `ppt-project-${p.id}-${phase}-${nextCount}`,
});
if (res.ok) {
await touchProject(ctx, p.id, {
taskId: res.taskId,
taskStatus: "running",
taskError: null,
dispatchCount: nextCount,
});
await addEvent(ctx, p.id, "task", "已派工给制作团队，任务开始执行。");
return { dispatched: true, taskError: null};
}
await touchProject(ctx, p.id, {
taskStatus: "failed",
taskError: res.error,
dispatchCount: nextCount,
});
await addEvent(ctx, p.id, "task", `派工失败：${res.error}。可在项目页手动重新派工。`);
return { dispatched: false, taskError: res.error};
} catch (e) {
const msg = e instanceof Error? e.message: String(e);
await touchProject(ctx, p.id, {
taskStatus: "failed",
taskError: msg,
dispatchCount: nextCount,
});
await addEvent(ctx, p.id, "task", `派工异常：${msg}。可在项目页手动重新派工。`);
return { dispatched: false, taskError: msg};
}
}

const okResponse = z.object({ ok: z.literal(true)});

const briefFields = {
topic: z.string().trim().min(1).max(120),
scenario: z.enum(["course", "competition", "business", "academic", "training", "other"]).default("course"),
audience: z.string().trim().max(200).default(""),
purpose: z.string().trim().max(500).default(""),
pageCount: z.number().int().min(1).max(200).nullable().default(null),
durationMin: z.number().int().min(1).max(600).nullable().default(null),
needsCases: z.boolean().default(false),
needsData: z.boolean().default(false),
needsImages: z.boolean().default(false),
needsInteraction: z.boolean().default(false),
formats: z.array(z.enum(["PPTX", "PDF", "预览图"])).min(1).max(3).default(["PPTX"]),
mode: z.enum(["A", "B", "C"]).default("B"),
};

const designFields = {
designStyle: z.string().trim().max(200).default(""),
primaryColor: z.string().trim().max(60).default(""),
secondaryColor: z.string().trim().max(60).default(""),
titleFont: z.string().trim().max(80).default(""),
bodyFont: z.string().trim().max(80).default(""),
gridNotes: z.string().trim().max(500).default(""),
iconNotes: z.string().trim().max(500).default(""),
};

const outlinePageShape = z.object({
title: z.string().trim().max(120).default(""),
corePoint: z.string().trim().max(300).default(""),
content: z.string().trim().max(2000).default(""),
mediaNeeds: z.string().trim().max(300).default(""),
layoutType: z.string().trim().max(60).default(""),
speakerNotes: z.string().trim().max(2000).default(""),
});

const scoresShape = z.object({
content: z.number().int().min(0).max(100),
visual: z.number().int().min(0).max(100),
structure: z.number().int().min(0).max(100),
readability: z.number().int().min(0).max(100),
fit: z.number().int().min(0).max(100),
});

export const Actions = {
listProjects: defineAction({
description: "Lists PPT studio projects, newest updated first, with stage, mode and quality score.",
request: z.object({
limit: z.number().int().positive().max(100).default(50),
}),
response: z.object({
projects: z.array(
z.object({
id: z.number(),
topic: z.string(),
scenario: z.string(),
audience: z.string(),
mode: z.string(),
stage: z.number(),
stageName: z.string(),
status: z.string(),
gate: z.string().nullable(),
pageCount: z.number().nullable(),
durationMin: z.number().nullable(),
totalScore: z.number().nullable(),
progress: z.number(),
taskStatus: z.string().nullable(),
createdAt: z.string(),
updatedAt: z.string(),
}),
),
}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const rows = await db
.select()
.from(schema.projects)
.orderBy(desc(schema.projects.updatedAt))
.limit(args.limit);
const outlineRows = await db
.select({ projectId: schema.outlinePages.projectId })
.from(schema.outlinePages);
const outlineCounts = new Map<number, number>();
for (const r of outlineRows) {
outlineCounts.set(r.projectId, (outlineCounts.get(r.projectId)?? 0) + 1);
}
const delivRows = await db
.select({
projectId: schema.deliverables.projectId,
kind: schema.deliverables.kind,
})
.from(schema.deliverables);
const delivKinds = new Map<number, string[]>();
for (const r of delivRows) {
const arr = delivKinds.get(r.projectId)?? [];
arr.push(r.kind);
delivKinds.set(r.projectId, arr);
}
return {
projects: rows.map((p) =>
projectSummary(
p,
progressOf(
p,
outlineCounts.get(p.id)?? 0,
delivKinds.get(p.id)?? [],
).percent,
),
),
};
},
}),

getProject: defineAction({
description: "Returns one project's full brief, design scheme, outline pages, review state, scores, deliverables and event log.",
request: z.object({ id: z.number().int().positive()}),
response: z.object({
project: z.object({
id: z.number(),
topic: z.string(),
scenario: z.string(),
audience: z.string(),
purpose: z.string(),
mode: z.string(),
stage: z.number(),
stageName: z.string(),
status: z.string(),
gate: z.string().nullable(),
pageCount: z.number().nullable(),
durationMin: z.number().nullable(),
needsCases: z.boolean(),
needsData: z.boolean(),
needsImages: z.boolean(),
needsInteraction: z.boolean(),
formats: z.array(z.string()),
designStyle: z.string(),
primaryColor: z.string(),
secondaryColor: z.string(),
titleFont: z.string(),
bodyFont: z.string(),
gridNotes: z.string(),
iconNotes: z.string(),
reviewChecks: z.array(z.boolean()),
scores: z
.object({
content: z.number(),
visual: z.number(),
structure: z.number(),
readability: z.number(),
fit: z.number(),
})
.nullable(),
totalScore: z.number().nullable(),
progress: z.number(),
sourceFileName: z.string().nullable(),
taskId: z.string().nullable(),
taskStatus: z.string().nullable(),
taskError: z.string().nullable(),
createdAt: z.string(),
updatedAt: z.string(),
}),
outline: z.array(
z.object({
id: z.number(),
position: z.number(),
title: z.string(),
corePoint: z.string(),
content: z.string(),
mediaNeeds: z.string(),
layoutType: z.string(),
speakerNotes: z.string(),
}),
),
deliverables: z.array(
z.object({
id: z.number(),
kind: z.string(),
filename: z.string(),
mimeType: z.string(),
sizeBytes: z.number(),
url: z.string(),
createdAt: z.string(),
}),
),
events: z.array(
z.object({
id: z.number(),
kind: z.string(),
text: z.string(),
createdAt: z.string(),
}),
),
}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const rows = await db
.select()
.from(schema.projects)
.where(eq(schema.projects.id, args.id))
.limit(1);
const p = rows[0];
if (!p) throw new Error("项目不存在");
const outline = await db
.select()
.from(schema.outlinePages)
.where(eq(schema.outlinePages.projectId, p.id))
.orderBy(asc(schema.outlinePages.position), asc(schema.outlinePages.id));
const dels = await db
.select()
.from(schema.deliverables)
.where(eq(schema.deliverables.projectId, p.id))
.orderBy(desc(schema.deliverables.id));
const evts = await db
.select()
.from(schema.projectEvents)
.where(eq(schema.projectEvents.projectId, p.id))
.orderBy(desc(schema.projectEvents.id))
.limit(100);
const deliverables = await Promise.all(
dels.map(async (d) => ({
id: d.id,
kind: d.kind,
filename: d.filename,
mimeType: d.mimeType,
sizeBytes: d.sizeBytes,
url: await ctx.blobs.getUrl(d.blobKey),
createdAt: d.createdAt.toISOString(),
})),
);
const scores =
p.scoreContent!= null &&
p.scoreVisual!= null &&
p.scoreStructure!= null &&
p.scoreReadability!= null &&
p.scoreFit!= null
? {
content: p.scoreContent,
visual: p.scoreVisual,
structure: p.scoreStructure,
readability: p.scoreReadability,
fit: p.scoreFit,
}
: null;
return {
project: {
id: p.id,
topic: p.topic,
scenario: p.scenario,
audience: p.audience,
purpose: p.purpose,
mode: p.mode,
stage: p.stage,
stageName: STAGE_NAMES[p.stage]?? "",
status: p.status,
gate: p.gate,
pageCount: p.pageCount,
durationMin: p.durationMin,
needsCases: p.needsCases === 1,
needsData: p.needsData === 1,
needsImages: p.needsImages === 1,
needsInteraction: p.needsInteraction === 1,
formats: parseFormats(p.formatsJson),
designStyle: p.designStyle,
primaryColor: p.primaryColor,
secondaryColor: p.secondaryColor,
titleFont: p.titleFont,
bodyFont: p.bodyFont,
gridNotes: p.gridNotes,
iconNotes: p.iconNotes,
reviewChecks: parseReview(p.reviewJson),
scores,
totalScore: weightedScore(p),
progress: progressOf(
p,
outline.length,
dels.map((d) => d.kind),
).percent,
sourceFileName: p.sourceFileName,
taskId: p.taskId,
taskStatus: p.taskStatus,
taskError: p.taskError,
createdAt: p.createdAt.toISOString(),
updatedAt: p.updatedAt.toISOString(),
},
outline: outline.map((o) => ({
id: o.id,
position: o.position,
title: o.title,
corePoint: o.corePoint,
content: o.content,
mediaNeeds: o.mediaNeeds,
layoutType: o.layoutType,
speakerNotes: o.speakerNotes,
})),
deliverables,
events: evts.map((e) => ({
id: e.id,
kind: e.kind,
text: e.text,
createdAt: e.createdAt.toISOString(),
})),
};
},
}),

createProject: defineAction({
description: "Files a new PPT brief as a project and dispatches the studio production task for it.",
request: z.object({
...briefFields,
sourceFile: z
.object({
filename: z.string().trim().min(1).max(200),
mimeType: z.string().trim().max(120).default("application/octet-stream"),
fileBase64: z.string().min(1),
})
.nullable()
.default(null),
}),
response: z.object({
id: z.number(),
dispatched: z.boolean(),
taskError: z.string().nullable(),
}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const inserted = await db
.insert(schema.projects)
.values({
topic: args.topic,
scenario: args.scenario,
audience: args.audience,
purpose: args.purpose,
pageCount: args.pageCount,
durationMin: args.durationMin,
needsCases: args.needsCases? 1: 0,
needsData: args.needsData? 1: 0,
needsImages: args.needsImages? 1: 0,
needsInteraction: args.needsInteraction? 1: 0,
formatsJson: JSON.stringify(args.formats),
mode: args.mode,
stage: 0,
status: "active",
sourceFileName: args.sourceFile? args.sourceFile.filename: null,
})
.returning({ id: schema.projects.id});
const row = inserted[0];
if (!row) throw new Error("创建项目失败");
const id = row.id;
await addEvent(ctx, id, "note", `项目立项（模式 ${args.mode}），需求简报已归档。`);
if (args.sourceFile) {
const bytes = Uint8Array.from(
atob(args.sourceFile.fileBase64.replace(/\s/g, "")),
(c) => c.charCodeAt(0),
);
const key = `projects/${id}/source-${Date.now()}`;
await ctx.blobs.put(key, bytes, { contentType: args.sourceFile.mimeType});
await db.insert(schema.deliverables).values({
projectId: id,
kind: "source_upload",
filename: args.sourceFile.filename,
blobKey: key,
mimeType: args.sourceFile.mimeType,
sizeBytes: bytes.byteLength,
});
await addEvent(ctx, id, "deliverable", `已收到原稿文件：${args.sourceFile.filename}`);
}
const fresh = await db
.select()
.from(schema.projects)
.where(eq(schema.projects.id, id))
.limit(1);
const p = fresh[0];
if (!p) throw new Error("创建项目失败");
const result = await dispatch(ctx, p, "start");
ctx.invalidateQueries();
return { id, dispatched: result.dispatched, taskError: result.taskError};
},
}),

updateBrief: defineAction({
description: "Edits a project's brief fields (topic, scenario, audience, targets, needs, formats, mode).",
request: z.object({ id: z.number().int().positive(),...briefFields}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
await touchProject(ctx, args.id, {
topic: args.topic,
scenario: args.scenario,
audience: args.audience,
purpose: args.purpose,
pageCount: args.pageCount,
durationMin: args.durationMin,
needsCases: args.needsCases? 1: 0,
needsData: args.needsData? 1: 0,
needsImages: args.needsImages? 1: 0,
needsInteraction: args.needsInteraction? 1: 0,
formatsJson: JSON.stringify(args.formats),
mode: args.mode,
});
await addEvent(ctx, args.id, "note", "需求简报已更新。");
ctx.invalidateQueries();
return { ok: true};
},
}),

updateDesign: defineAction({
description: "Saves a project's visual scheme: style, colors, fonts, grid and icon/image rules.",
request: z.object({ id: z.number().int().positive(),...designFields}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
await touchProject(ctx, args.id, {
designStyle: args.designStyle,
primaryColor: args.primaryColor,
secondaryColor: args.secondaryColor,
titleFont: args.titleFont,
bodyFont: args.bodyFont,
gridNotes: args.gridNotes,
iconNotes: args.iconNotes,
});
await addEvent(ctx, args.id, "stage", "视觉方案已更新。");
ctx.invalidateQueries();
return { ok: true};
},
}),

setStage: defineAction({
description: "Manually moves a project to a production stage (0-5) and logs the move.",
request: z.object({
id: z.number().int().positive(),
stage: z.number().int().min(0).max(5),
}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
const patch: Partial<ProjectRow> = { stage: args.stage};
if (args.stage === 5) patch.status = "delivered";
await touchProject(ctx, args.id, patch);
await addEvent(ctx, args.id, "stage", `阶段推进到「${STAGE_NAMES[args.stage]?? ""}」（手动）。`);
ctx.invalidateQueries();
return { ok: true};
},
}),

confirmGate: defineAction({
description: "Confirms a mode-B gate (outline or sample pages) and dispatches the next production step.",
request: z.object({ id: z.number().int().positive()}),
response: z.object({
ok: z.literal(true),
dispatched: z.boolean(),
taskError: z.string().nullable(),
}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const rows = await db
.select()
.from(schema.projects)
.where(eq(schema.projects.id, args.id))
.limit(1);
const p = rows[0];
if (!p) throw new Error("项目不存在");
if (!p.gate) throw new Error("当前没有待确认的关口");
const gate = p.gate;
await touchProject(ctx, args.id, {
gate: null,
status: "active",
stage: gate === "outline"? 3: p.stage,
});
await addEvent(
ctx,
args.id,
"gate",
gate === "outline"? "已确认大纲与视觉方案，开始制作样稿。": "已确认样稿，开始整套制作。",
);
const fresh = await db
.select()
.from(schema.projects)
.where(eq(schema.projects.id, args.id))
.limit(1);
const fp = fresh[0]?? p;
const result = await dispatch(ctx, fp, gate === "outline"? "after_outline": "after_sample");
ctx.invalidateQueries();
return { ok: true as const, dispatched: result.dispatched, taskError: result.taskError};
},
}),

dispatchJob: defineAction({
description: "Re-dispatches the studio production task for a project from its current state.",
request: z.object({ id: z.number().int().positive()}),
response: z.object({
ok: z.literal(true),
dispatched: z.boolean(),
taskError: z.string().nullable(),
}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const rows = await db
.select()
.from(schema.projects)
.where(eq(schema.projects.id, args.id))
.limit(1);
const p = rows[0];
if (!p) throw new Error("项目不存在");
const result = await dispatch(ctx, p, "resume");
ctx.invalidateQueries();
return { ok: true as const, dispatched: result.dispatched, taskError: result.taskError};
},
}),

addOutlinePage: defineAction({
description: "Adds one page to a project's stage-one outline.",
request: z.object({ projectId: z.number().int().positive(),...outlinePageShape.shape}),
response: z.object({ id: z.number()}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const existing = await db
.select({ id: schema.outlinePages.id})
.from(schema.outlinePages)
.where(eq(schema.outlinePages.projectId, args.projectId));
const inserted = await db
.insert(schema.outlinePages)
.values({
projectId: args.projectId,
position: existing.length,
title: args.title,
corePoint: args.corePoint,
content: args.content,
mediaNeeds: args.mediaNeeds,
layoutType: args.layoutType,
speakerNotes: args.speakerNotes,
})
.returning({ id: schema.outlinePages.id});
const row = inserted[0];
if (!row) throw new Error("添加大纲页失败");
await touchProject(ctx, args.projectId, {});
ctx.invalidateQueries();
return { id: row.id};
},
}),

updateOutlinePage: defineAction({
description: "Edits one outline page's title, core point, content, media needs, layout type or speaker notes.",
request: z.object({ id: z.number().int().positive(),...outlinePageShape.shape}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
const db = ctx.db<typeof schema>();
await db
.update(schema.outlinePages)
.set({
title: args.title,
corePoint: args.corePoint,
content: args.content,
mediaNeeds: args.mediaNeeds,
layoutType: args.layoutType,
speakerNotes: args.speakerNotes,
updatedAt: new Date(),
})
.where(eq(schema.outlinePages.id, args.id));
ctx.invalidateQueries();
return { ok: true};
},
}),

deleteOutlinePage: defineAction({
description: "Removes one page from a project's outline.",
request: z.object({ id: z.number().int().positive()}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
const db = ctx.db<typeof schema>();
await db.delete(schema.outlinePages).where(eq(schema.outlinePages.id, args.id));
ctx.invalidateQueries();
return { ok: true};
},
}),

moveOutlinePage: defineAction({
description: "Moves an outline page one step up or down within its project outline.",
request: z.object({
id: z.number().int().positive(),
direction: z.enum(["up", "down"]),
}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
const db = ctx.db<typeof schema>();
const self = await db
.select()
.from(schema.outlinePages)
.where(eq(schema.outlinePages.id, args.id))
.limit(1);
const me = self[0];
if (!me) return { ok: true};
const siblings = await db
.select()
.from(schema.outlinePages)
.where(eq(schema.outlinePages.projectId, me.projectId))
.orderBy(asc(schema.outlinePages.position), asc(schema.outlinePages.id));
const idx = siblings.findIndex((s) => s.id === me.id);
const swapIdx = args.direction === "up"? idx - 1: idx + 1;
const other = siblings[swapIdx];
if (idx < 0 ||!other) return { ok: true};
await db
.update(schema.outlinePages)
.set({ position: other.position})
.where(eq(schema.outlinePages.id, me.id));
await db
.update(schema.outlinePages)
.set({ position: me.position})
.where(eq(schema.outlinePages.id, other.id));
ctx.invalidateQueries();
return { ok: true};
},
}),

setReview: defineAction({
description: "Saves the 10-point per-slide review checklist state for a project.",
request: z.object({
id: z.number().int().positive(),
checks: z.array(z.boolean()).length(10),
}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
await touchProject(ctx, args.id, { reviewJson: JSON.stringify(args.checks)});
const passed = args.checks.filter(Boolean).length;
await addEvent(ctx, args.id, "review", `逐页审查清单更新：${passed}/10 项通过。`);
ctx.invalidateQueries();
return { ok: true};
},
}),

setScores: defineAction({
description: "Saves the five weighted quality scores for a project and returns the weighted total.",
request: z.object({ id: z.number().int().positive(), scores: scoresShape}),
response: z.object({ ok: z.literal(true), totalScore: z.number()}),
async handler(ctx, args) {
await touchProject(ctx, args.id, {
scoreContent: args.scores.content,
scoreVisual: args.scores.visual,
scoreStructure: args.scores.structure,
scoreReadability: args.scores.readability,
scoreFit: args.scores.fit,
});
const total =
Math.round(
((args.scores.content * 30 +
args.scores.visual * 25 +
args.scores.structure * 20 +
args.scores.readability * 15 +
args.scores.fit * 10) /
100) *
10,
) / 10;
await addEvent(
ctx,
args.id,
"score",
`审美质量自评：综合 ${total} 分${total >= 90? "（达到 ≥90 交付线）": "（未达到 90 分交付线）"}。`,
);
ctx.invalidateQueries();
return { ok: true as const, totalScore: total};
},
}),

attachDeliverable: defineAction({
description: "Stores a real deliverable file (PPTX, PDF, thumbnails, or a mode-C source upload) for a project and returns its download URL.",
request: z.object({
projectId: z.number().int().positive(),
kind: z.enum(["pptx", "pdf", "thumbnails", "source_upload", "other"]).default("other"),
filename: z.string().trim().min(1).max(200),
mimeType: z.string().trim().max(120).default("application/octet-stream"),
fileBase64: z.string().min(1),
}),
response: z.object({ id: z.number(), url: z.string()}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const bytes = Uint8Array.from(atob(args.fileBase64.replace(/\s/g, "")), (c) =>
c.charCodeAt(0),
);
const key = `projects/${args.projectId}/${args.kind}-${Date.now()}`;
await ctx.blobs.put(key, bytes, { contentType: args.mimeType});
const inserted = await db
.insert(schema.deliverables)
.values({
projectId: args.projectId,
kind: args.kind,
filename: args.filename,
blobKey: key,
mimeType: args.mimeType,
sizeBytes: bytes.byteLength,
})
.returning({ id: schema.deliverables.id});
const row = inserted[0];
if (!row) throw new Error("保存交付物失败");
if (args.kind === "source_upload") {
await touchProject(ctx, args.projectId, { sourceFileName: args.filename});
} else {
await touchProject(ctx, args.projectId, {});
}
await addEvent(ctx, args.projectId, "deliverable", `交付物已归档：${args.filename}`);
ctx.invalidateQueries();
return { id: row.id, url: await ctx.blobs.getUrl(key)};
},
}),

deleteDeliverable: defineAction({
description: "Deletes one deliverable file and its record from a project.",
request: z.object({ id: z.number().int().positive()}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
const db = ctx.db<typeof schema>();
const rows = await db
.select()
.from(schema.deliverables)
.where(eq(schema.deliverables.id, args.id))
.limit(1);
const d = rows[0];
if (d) {
await ctx.blobs.delete(d.blobKey);
await db.delete(schema.deliverables).where(eq(schema.deliverables.id, args.id));
await addEvent(ctx, d.projectId, "deliverable", `交付物已删除：${d.filename}`);
}
ctx.invalidateQueries();
return { ok: true};
},
}),

addNote: defineAction({
description: "Appends a free-text note to a project's activity log.",
request: z.object({
projectId: z.number().int().positive(),
text: z.string().trim().min(1).max(1000),
}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
await addEvent(ctx, args.projectId, "note", args.text);
await touchProject(ctx, args.projectId, {});
ctx.invalidateQueries();
return { ok: true};
},
}),

deleteProject: defineAction({
description: "Deletes a project together with its outline, deliverables, files and event log.",
request: z.object({ id: z.number().int().positive()}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
const db = ctx.db<typeof schema>();
const dels = await db
.select()
.from(schema.deliverables)
.where(eq(schema.deliverables.projectId, args.id));
for (const d of dels) {
await ctx.blobs.delete(d.blobKey);
}
await db.delete(schema.deliverables).where(eq(schema.deliverables.projectId, args.id));
await db.delete(schema.outlinePages).where(eq(schema.outlinePages.projectId, args.id));
await db.delete(schema.projectEvents).where(eq(schema.projectEvents.projectId, args.id));
await db.delete(schema.projects).where(eq(schema.projects.id, args.id));
ctx.invalidateQueries();
return { ok: true};
},
}),

jobUpdate: defineAction({
description:
"Called by the studio production task to report progress: stage moves, gates, outline pages, design scheme, review checks, scores and notes.",
request: z.object({
projectId: z.number().int().positive(),
stage: z.number().int().min(0).max(5).optional(),
status: z.enum(["active", "awaiting_confirm", "blocked", "delivered", "archived"]).optional(),
gate: z.enum(["outline", "sample"]).nullable().optional(),
design: z.object(designFields).optional(),
outlinePages: z.array(outlinePageShape).max(200).optional(),
reviewChecks: z.array(z.boolean()).length(10).optional(),
scores: scoresShape.optional(),
note: z.string().trim().max(2000).optional(),
taskDone: z.boolean().default(false),
}),
response: okResponse,
handler: async (ctx, args): Promise<z.infer<typeof okResponse>> => {
const db = ctx.db<typeof schema>();
const rows = await db
.select()
.from(schema.projects)
.where(eq(schema.projects.id, args.projectId))
.limit(1);
const p = rows[0];
if (!p) throw new Error("项目不存在");
const patch: Partial<ProjectRow> = {};
if (args.stage!= null) patch.stage = args.stage;
if (args.status!= null) patch.status = args.status;
if (args.gate!== undefined) patch.gate = args.gate;
if (args.design) {
patch.designStyle = args.design.designStyle;
patch.primaryColor = args.design.primaryColor;
patch.secondaryColor = args.design.secondaryColor;
patch.titleFont = args.design.titleFont;
patch.bodyFont = args.design.bodyFont;
patch.gridNotes = args.design.gridNotes;
patch.iconNotes = args.design.iconNotes;
}
if (args.reviewChecks) patch.reviewJson = JSON.stringify(args.reviewChecks);
if (args.scores) {
patch.scoreContent = args.scores.content;
patch.scoreVisual = args.scores.visual;
patch.scoreStructure = args.scores.structure;
patch.scoreReadability = args.scores.readability;
patch.scoreFit = args.scores.fit;
}
if (args.taskDone) patch.taskStatus = "completed";
await touchProject(ctx, args.projectId, patch);
if (args.outlinePages) {
await db
.delete(schema.outlinePages)
.where(eq(schema.outlinePages.projectId, args.projectId));
for (const [i, page] of args.outlinePages.entries()) {
await db.insert(schema.outlinePages).values({
projectId: args.projectId,
position: i,
title: page.title,
corePoint: page.corePoint,
content: page.content,
mediaNeeds: page.mediaNeeds,
layoutType: page.layoutType,
speakerNotes: page.speakerNotes,
});
}
await addEvent(
ctx,
args.projectId,
"stage",
`制作团队已提交大纲，共 ${args.outlinePages.length} 页。`,
);
}
if (args.stage!= null) {
await addEvent(ctx, args.projectId, "stage", `制作团队回报：阶段推进到「${STAGE_NAMES[args.stage]?? ""}」。`);
}
if (args.gate) {
await addEvent(
ctx,
args.projectId,
"gate",
args.gate === "outline"? "大纲与视觉方案待确认。": "样稿待确认。",
);
}
if (args.reviewChecks) {
const passed = args.reviewChecks.filter(Boolean).length;
await addEvent(ctx, args.projectId, "review", `制作团队回报逐页审查：${passed}/10 项通过。`);
}
if (args.scores) {
const total =
Math.round(
((args.scores.content * 30 +
args.scores.visual * 25 +
args.scores.structure * 20 +
args.scores.readability * 15 +
args.scores.fit * 10) /
100) *
10,
) / 10;
await addEvent(ctx, args.projectId, "score", `制作团队自评：综合 ${total} 分。`);
}
if (args.note) {
await addEvent(ctx, args.projectId, "task", args.note);
}
ctx.invalidateQueries();
return { ok: true};
},
}),
} satisfies ActionsModule;
