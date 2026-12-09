// Actions for AI 视频工作流.
// Five zones: 提示词库 / 策划台 / 节点画布 / 导演台（编译器） / 成片区.
// Production work (策划生成、逐镜出片、ffmpeg 拼接) is dispatched to the
// user's own Muse agent via ctx.agent.spawnTask — the Muse kernel —
// and results come back through the save* actions below.

import { defineAction, z, type ActionsModule, type Ctx } from "@hatch/space-sdk";
import { asc, desc, eq, like, or, sql } from "drizzle-orm";
import * as schema from "./schema";

const PROMPTS_URL =
  "https://raw.githubusercontent.com/apimodels/muse-video-prompts/main/data/prompts.json";

const okResponse = z.object({ ok: z.literal(true) });

type ProductionStatus =
  | "planning"
  | "draft"
  | "producing"
  | "ready"
  | "assembling"
  | "done"
  | "partial"
  | "failed";

// Derive the production status that matches the real shot progress, so a
// production can never sit in "producing" after its shots have finished.
// "planning"/"failed" are owned by the planning task and pass through.
function computeProductionStatus(
  stored: string,
  shotStatuses: string[],
  hasFinal: boolean,
): ProductionStatus {
  if (stored === "planning" || stored === "failed")
    return stored as ProductionStatus;
  if (shotStatuses.some((s) => s === "generating")) return "producing";
  if (stored === "assembling") return "assembling";
  if (shotStatuses.length > 0 && shotStatuses.every((s) => s === "done"))
    return hasFinal ? "done" : "ready";
  if (hasFinal) return "partial";
  return "draft";
}

// Recompute and persist a production's status from its shots. Called after
// every shot-level mutation so the stored status tracks real progress.
async function syncProductionStatus(
  ctx: Ctx,
  productionId: number,
): Promise<void> {
  const db = ctx.db<typeof schema>();
  const [prod] = await db
    .select()
    .from(schema.productions)
    .where(eq(schema.productions.id, productionId));
  if (!prod) return;
  const shots = await db
    .select({ status: schema.productionShots.status })
    .from(schema.productionShots)
    .where(eq(schema.productionShots.productionId, productionId));
  const next = computeProductionStatus(
    prod.status,
    shots.map((s) => s.status),
    prod.finalBlobKey != null,
  );
  if (next !== prod.status) {
    await db
      .update(schema.productions)
      .set({ status: next })
      .where(eq(schema.productions.id, productionId));
  }
}

function b64ToBytes(b64: string): Uint8Array {
  const g = globalThis as unknown as {
    Buffer?: { from(data: string, enc: string): Uint8Array };
  };
  if (g.Buffer) return new Uint8Array(g.Buffer.from(b64, "base64"));
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}

// Blob URL for display / task download; null when the key is unset or the
// blob is gone, so a stale key never breaks a whole response.
async function blobUrlOrNull(ctx: Ctx, key: string | null): Promise<string | null> {
  if (!key) return null;
  try {
    return await ctx.blobs.getUrl(key);
  } catch {
    return null;
  }
}

// Video URL for anything a <video> element, the OS media stack or an
// external viewer will fetch (in-page preview, 「打开」, share/download).
// The plain blob route is bound to the viewer's session: page-side fetch
// carries it, but iOS hands media loading to AVFoundation and the system
// viewer, which fetch without the page's credentials and get an error
// page back — the user sees 无法打开这个文件 even though the stored MP4
// itself is valid. A short-lived signed URL (1 hour) lets those stacks
// fetch the file without a session while the blob itself stays private
// and the link expires; every read mints a fresh one, so stored videos
// of any age are covered. Fall back to the plain URL when signing is
// unavailable.
async function videoUrlOrNull(ctx: Ctx, key: string | null): Promise<string | null> {
  if (!key) return null;
  try {
    return await ctx.blobs.getUrl(key, { expiresInSeconds: 3600 });
  } catch {
    return blobUrlOrNull(ctx, key);
  }
}

// Reference-image uploads (图生视频): only still-image types the kernel can
// consume, capped so a phone photo gone wrong can't bloat storage.
const REF_IMAGE_TYPES: Record<string, string> = {
  "image/jpeg": "jpg",
  "image/png": "png",
  "image/webp": "webp",
};
const REF_IMAGE_MAX_BYTES = 8_000_000;

function decodeRefImage(imageData: string, contentType: string): { bytes: Uint8Array; ext: string } {
  const ext = REF_IMAGE_TYPES[contentType];
  if (!ext) throw new Error("只支持 JPG / PNG / WebP 图片");
  const bytes = b64ToBytes(imageData);
  if (bytes.length === 0) throw new Error("图片数据为空");
  if (bytes.length > REF_IMAGE_MAX_BYTES) throw new Error("图片太大，请压缩到 8MB 以内再传");
  return { bytes, ext };
}

// Reference-video uploads (视频生视频 = 参考视频重生成）: common phone /
// desktop video types, capped so one upload can't bloat storage.
const REF_VIDEO_TYPES: Record<string, string> = {
  "video/mp4": "mp4",
  "video/quicktime": "mov",
  "video/webm": "webm",
};
const REF_VIDEO_MAX_BYTES = 60_000_000;

function decodeRefVideo(videoData: string, contentType: string): { bytes: Uint8Array; ext: string } {
  const ext = REF_VIDEO_TYPES[contentType];
  if (!ext) throw new Error("只支持 MP4 / MOV / WebM 视频");
  const bytes = b64ToBytes(videoData);
  if (bytes.length === 0) throw new Error("视频数据为空");
  if (bytes.length > REF_VIDEO_MAX_BYTES) throw new Error("视频太大，请压缩到 60MB 以内再传");
  return { bytes, ext };
}

const promptShape = z.object({
  id: z.number(),
  ext_id: z.string().nullable(),
  source: z.string(),
  title_zh: z.string(),
  title_en: z.string().nullable(),
  category: z.string(),
  category_zh: z.string(),
  author: z.string().nullable(),
  author_url: z.string().nullable(),
  url: z.string().nullable(),
  text: z.string(),
  seconds: z.number().nullable(),
  aspect: z.string().nullable(),
  needs_reference: z.boolean(),
  structure: z.string().nullable(),
  created_at: z.string(),
});

type PromptRow = typeof schema.prompts.$inferSelect;

function toPrompt(row: PromptRow): z.infer<typeof promptShape> {
  return {
    id: row.id,
    ext_id: row.extId,
    source: row.source,
    title_zh: row.titleZh,
    title_en: row.titleEn,
    category: row.category,
    category_zh: row.categoryZh,
    author: row.author,
    author_url: row.authorUrl,
    url: row.url,
    text: row.text,
    seconds: row.seconds,
    aspect: row.aspect,
    needs_reference: row.needsReference === 1,
    structure: row.structure,
    created_at: row.createdAt.toISOString(),
  };
}

const shotInput = z.object({
  visual: z.string().max(2000).default(""),
  camera: z.string().max(500).default(""),
  duration: z.number().min(1).max(60).default(10),
  prompt: z.string().max(8000).default(""),
  voiceover: z.string().max(2000).default(""),
  subtitle: z.string().max(500).default(""),
});

const shotShape = shotInput.extend({
  id: z.number(),
  seq: z.number(),
});

const prodShotShape = shotShape.extend({
  keyframe_desc: z.string(),
  status: z.string(),
  // 逐镜生成方式：inherit 跟随全片（图生/视频生），text 本镜文生（只用文字）。
  gen_mode: z.string(),
  // 逐镜验收标记（用户点「满意」后为 true；重新生成会清回 false）。
  accepted: z.boolean(),
  video_url: z.string().nullable(),
  error: z.string().nullable(),
  // This shot's own reference image, the effective one (own ?? production's),
  // and the one actually used at the latest generation dispatch.
  ref_image_url: z.string().nullable(),
  effective_image_url: z.string().nullable(),
  used_image_url: z.string().nullable(),
});

// ---------------------------------------------------------------------------
// Zone 1: prompt library sync + CRUD
// ---------------------------------------------------------------------------

interface UpstreamPrompt {
  id?: unknown;
  title_zh?: unknown;
  title_en?: unknown;
  category?: unknown;
  category_zh?: unknown;
  author?: unknown;
  author_url?: unknown;
  url?: unknown;
  text?: unknown;
  seconds?: unknown;
  aspect?: unknown;
  needs_reference?: unknown;
  structure?: unknown;
}

function str(v: unknown): string | null {
  return typeof v === "string" && v.length > 0 ? v : null;
}

async function runSync(ctx: Ctx): Promise<{ added: number; total: number }> {
  const res = await fetch(PROMPTS_URL);
  if (!res.ok) throw new Error(`同步失败：上游仓库返回 ${res.status}`);
  const data = (await res.json()) as UpstreamPrompt[];
  if (!Array.isArray(data)) throw new Error("同步失败：上游数据格式异常");
  const db = ctx.db<typeof schema>();
  const existing = await db
    .select({ extId: schema.prompts.extId })
    .from(schema.prompts)
    .where(eq(schema.prompts.source, "synced"));
  const seen = new Set(existing.map((r) => r.extId));
  let added = 0;
  for (const item of data) {
    const extId = str(item.id);
    const textBody = str(item.text);
    if (!extId || !textBody || seen.has(extId)) continue;
    seen.add(extId);
    await db.insert(schema.prompts).values({
      extId,
      source: "synced",
      titleZh: str(item.title_zh) ?? str(item.title_en) ?? extId,
      titleEn: str(item.title_en),
      category: str(item.category) ?? "other",
      categoryZh: str(item.category_zh) ?? "其他",
      author: str(item.author),
      authorUrl: str(item.author_url),
      url: str(item.url),
      text: textBody,
      seconds: typeof item.seconds === "number" ? Math.round(item.seconds) : null,
      aspect: str(item.aspect),
      needsReference: item.needs_reference === true ? 1 : 0,
      structure: str(item.structure),
    });
    added++;
  }
  const countRows = await db
    .select({ n: sql<number>`count(*)` })
    .from(schema.prompts);
  return { added, total: countRows[0]?.n ?? 0 };
}

export const Actions = {
  // ---- Zone 1: library ----
  listPrompts: defineAction({
    description: "列出视频提示词库条目，支持关键词搜索、分类与来源筛选。",
    request: z.object({
      query: z.string().max(200).default(""),
      category: z.string().max(100).default(""),
      source: z.string().max(20).default(""),
      limit: z.number().int().min(1).max(200).default(60),
      offset: z.number().int().min(0).default(0),
    }),
    response: z.object({
      prompts: z.array(promptShape),
      total: z.number(),
      categories: z.array(
        z.object({
          category: z.string(),
          category_zh: z.string(),
          count: z.number(),
        }),
      ),
    }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const conds = [];
      if (args.query) {
        const pat = `%${args.query}%`;
        conds.push(
          or(
            like(schema.prompts.titleZh, pat),
            like(schema.prompts.text, pat),
            like(schema.prompts.author, pat),
          ),
        );
      }
      if (args.category) conds.push(eq(schema.prompts.category, args.category));
      if (args.source === "user" || args.source === "synced")
        conds.push(eq(schema.prompts.source, args.source));
      const where = conds.length ? sql.join(conds, sql` and `) : undefined;
      const rows = await db
        .select()
        .from(schema.prompts)
        .where(where)
        .orderBy(asc(schema.prompts.extId), desc(schema.prompts.id))
        .limit(args.limit)
        .offset(args.offset);
      const countRows = await db
        .select({ n: sql<number>`count(*)` })
        .from(schema.prompts)
        .where(where);
      const catRows = await db
        .select({
          category: schema.prompts.category,
          categoryZh: schema.prompts.categoryZh,
          n: sql<number>`count(*)`,
        })
        .from(schema.prompts)
        .groupBy(schema.prompts.category, schema.prompts.categoryZh)
        .orderBy(desc(sql`count(*)`));
      return {
        prompts: rows.map(toPrompt),
        total: countRows[0]?.n ?? 0,
        categories: catRows.map((c) => ({
          category: c.category,
          category_zh: c.categoryZh,
          count: c.n,
        })),
      };
    },
  }),

  syncPrompts: defineAction({
    description:
      "从 GitHub 仓库 apimodels/muse-video-prompts 同步提示词库，按 id 去重合并，不覆盖、不删除用户自建条目。",
    request: z.object({}),
    response: z.object({ added: z.number(), total: z.number() }),
    async handler(ctx) {
      const r = await runSync(ctx);
      ctx.invalidateQueries();
      return r;
    },
  }),

  addPrompt: defineAction({
    description: "新建一条用户自建提示词库条目。",
    request: z.object({
      title_zh: z.string().trim().min(1).max(200),
      category: z.string().trim().min(1).max(100).default("custom"),
      category_zh: z.string().trim().min(1).max(100).default("我的收藏"),
      text: z.string().trim().min(1).max(20000),
      author: z.string().max(100).default(""),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const [row] = await db
        .insert(schema.prompts)
        .values({
          source: "user",
          titleZh: args.title_zh,
          category: args.category,
          categoryZh: args.category_zh,
          text: args.text,
          author: args.author || null,
        })
        .returning({ id: schema.prompts.id });
      if (!row) throw new Error("新建失败");
      ctx.invalidateQueries();
      return { id: row.id };
    },
  }),

  deletePrompt: defineAction({
    description: "删除一条用户自建提示词条目（同步条目不可删除）。",
    request: z.object({ id: z.number().int() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const [row] = await db
        .select()
        .from(schema.prompts)
        .where(eq(schema.prompts.id, args.id));
      if (!row) throw new Error("条目不存在");
      if (row.source !== "user") throw new Error("同步条目不可删除，只能删除自建条目");
      await db.delete(schema.prompts).where(eq(schema.prompts.id, args.id));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  listTechniques: defineAction({
    description: "列出标杆案例技法库条目。",
    request: z.object({}),
    response: z.object({
      items: z.array(
        z.object({
          id: z.number(),
          title: z.string(),
          kind: z.string(),
          content: z.string(),
          created_at: z.string(),
        }),
      ),
    }),
    async handler(ctx) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.techniques)
        .orderBy(desc(schema.techniques.id));
      return {
        items: rows.map((r) => ({
          id: r.id,
          title: r.title,
          kind: r.kind,
          content: r.content,
          created_at: r.createdAt.toISOString(),
        })),
      };
    },
  }),

  addTechnique: defineAction({
    description: "新建一条标杆案例技法。",
    request: z.object({
      title: z.string().trim().min(1).max(200),
      kind: z.string().trim().min(1).max(50).default("技法"),
      content: z.string().trim().min(1).max(20000),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const [row] = await db
        .insert(schema.techniques)
        .values({ title: args.title, kind: args.kind, content: args.content })
        .returning({ id: schema.techniques.id });
      if (!row) throw new Error("新建失败");
      ctx.invalidateQueries();
      return { id: row.id };
    },
  }),

  deleteTechnique: defineAction({
    description: "删除一条标杆案例技法。",
    request: z.object({ id: z.number().int() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db.delete(schema.techniques).where(eq(schema.techniques.id, args.id));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  listTemplates: defineAction({
    description: "列出模板句式条目。",
    request: z.object({}),
    response: z.object({
      items: z.array(
        z.object({
          id: z.number(),
          title: z.string(),
          content: z.string(),
          created_at: z.string(),
        }),
      ),
    }),
    async handler(ctx) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.templates)
        .orderBy(desc(schema.templates.id));
      return {
        items: rows.map((r) => ({
          id: r.id,
          title: r.title,
          content: r.content,
          created_at: r.createdAt.toISOString(),
        })),
      };
    },
  }),

  addTemplate: defineAction({
    description: "新建一条模板句式。",
    request: z.object({
      title: z.string().trim().min(1).max(200),
      content: z.string().trim().min(1).max(20000),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const [row] = await db
        .insert(schema.templates)
        .values({ title: args.title, content: args.content })
        .returning({ id: schema.templates.id });
      if (!row) throw new Error("新建失败");
      ctx.invalidateQueries();
      return { id: row.id };
    },
  }),

  deleteTemplate: defineAction({
    description: "删除一条模板句式。",
    request: z.object({ id: z.number().int() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db.delete(schema.templates).where(eq(schema.templates.id, args.id));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  // ---- Zone 2: planning desk ----
  createPlan: defineAction({
    description:
      "输入一句话创意，派 Muse 生产任务生成剧本、美术方向与逐镜分镜表。",
    request: z.object({ idea: z.string().trim().min(1).max(2000) }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const [row] = await db
        .insert(schema.plans)
        .values({
          title: args.idea.slice(0, 60),
          idea: args.idea,
          status: "generating",
        })
        .returning({ id: schema.plans.id });
      if (!row) throw new Error("创建策划失败");
      const task = await ctx.agent.spawnTask(
        [
          "你是「AI 视频工作流」空间的策划生产任务，内核是 Muse 本体。",
          `用户的一句话创意：「${args.idea}」`,
          "请完成一份可直接进入制作的策划：",
          "1) 一个贴切的片名；",
          "2) 完整剧本：用中文写清故事梗概、人物、场景与对白/旁白走向（300-800 字）；",
          "3) 美术方向：画面风格、色调、光影、镜头语言、角色与场景一致性要求（150-400 字）；",
          "4) 逐镜分镜表：4-8 个镜头，每镜给出画面内容、运镜、时长（秒，单镜约 10 秒）、可直接用于视频生成的完整中文提示词、配音台词、字幕文本。提示词要遵循提示词库验证过的写法：先锁定格式与角色一致性，再逐镜描述动作节拍，结尾带负面提示词。",
          `完成后调用 savePlanResult 动作回传全部内容，planId=${row.id}。`,
          "若确实无法完成，调用 failPlan 动作并说明原因。",
        ].join("\n"),
        { expectsAction: "savePlanResult", dedupeKey: `plan-${row.id}` },
      );
      if (task.ok) {
        await db
          .update(schema.plans)
          .set({ taskId: task.taskId })
          .where(eq(schema.plans.id, row.id));
      } else {
        await db
          .update(schema.plans)
          .set({ status: "failed" })
          .where(eq(schema.plans.id, row.id));
      }
      ctx.invalidateQueries();
      return { id: row.id };
    },
  }),

  savePlanResult: defineAction({
    description: "策划生产任务回传剧本、美术方向与分镜表并保存。",
    request: z.object({
      planId: z.number().int(),
      title: z.string().min(1).max(200),
      script: z.string().max(20000),
      artDirection: z.string().max(10000),
      shots: z.array(shotInput).min(1).max(30),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db
        .update(schema.plans)
        .set({
          title: args.title,
          script: args.script,
          artDirection: args.artDirection,
          status: "ready",
        })
        .where(eq(schema.plans.id, args.planId));
      await db
        .delete(schema.planShots)
        .where(eq(schema.planShots.planId, args.planId));
      for (let i = 0; i < args.shots.length; i++) {
        const s = args.shots[i];
        if (!s) continue;
        await db.insert(schema.planShots).values({
          planId: args.planId,
          seq: i + 1,
          visual: s.visual,
          camera: s.camera,
          duration: s.duration,
          prompt: s.prompt,
          voiceover: s.voiceover,
          subtitle: s.subtitle,
        });
      }
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  failPlan: defineAction({
    description: "策划生产任务报告生成失败及原因。",
    request: z.object({
      planId: z.number().int(),
      error: z.string().max(2000).default(""),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db
        .update(schema.plans)
        .set({ status: "failed" })
        .where(eq(schema.plans.id, args.planId));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  listPlans: defineAction({
    description: "列出全部策划（想法→剧本→分镜）。",
    request: z.object({}),
    response: z.object({
      plans: z.array(
        z.object({
          id: z.number(),
          title: z.string(),
          idea: z.string(),
          status: z.string(),
          created_at: z.string(),
        }),
      ),
    }),
    async handler(ctx) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.plans)
        .orderBy(desc(schema.plans.id));
      return {
        plans: rows.map((r) => ({
          id: r.id,
          title: r.title,
          idea: r.idea,
          status: r.status,
          created_at: r.createdAt.toISOString(),
        })),
      };
    },
  }),

  getPlan: defineAction({
    description: "读取一份策划的剧本、美术方向与逐镜分镜表。",
    request: z.object({ id: z.number().int() }),
    response: z.object({
      plan: z.object({
        id: z.number(),
        title: z.string(),
        idea: z.string(),
        script: z.string(),
        art_direction: z.string(),
        status: z.string(),
        created_at: z.string(),
      }),
      shots: z.array(shotShape),
    }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const [plan] = await db
        .select()
        .from(schema.plans)
        .where(eq(schema.plans.id, args.id));
      if (!plan) throw new Error("策划不存在");
      const shots = await db
        .select()
        .from(schema.planShots)
        .where(eq(schema.planShots.planId, args.id))
        .orderBy(asc(schema.planShots.seq));
      return {
        plan: {
          id: plan.id,
          title: plan.title,
          idea: plan.idea,
          script: plan.script,
          art_direction: plan.artDirection,
          status: plan.status,
          created_at: plan.createdAt.toISOString(),
        },
        shots: shots.map((s) => ({
          id: s.id,
          seq: s.seq,
          visual: s.visual,
          camera: s.camera,
          duration: s.duration,
          prompt: s.prompt,
          voiceover: s.voiceover,
          subtitle: s.subtitle,
        })),
      };
    },
  }),

  updatePlan: defineAction({
    description: "编辑策划的片名、剧本或美术方向。",
    request: z.object({
      id: z.number().int(),
      title: z.string().trim().min(1).max(200).optional(),
      script: z.string().max(20000).optional(),
      art_direction: z.string().max(10000).optional(),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const patch: Partial<typeof schema.plans.$inferInsert> = {};
      if (args.title !== undefined) patch.title = args.title;
      if (args.script !== undefined) patch.script = args.script;
      if (args.art_direction !== undefined) patch.artDirection = args.art_direction;
      await db.update(schema.plans).set(patch).where(eq(schema.plans.id, args.id));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  updatePlanShot: defineAction({
    description: "逐镜编辑策划分镜（画面、运镜、时长、提示词、配音、字幕）。",
    request: shotInput.extend({ shotId: z.number().int() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db
        .update(schema.planShots)
        .set({
          visual: args.visual,
          camera: args.camera,
          duration: args.duration,
          prompt: args.prompt,
          voiceover: args.voiceover,
          subtitle: args.subtitle,
        })
        .where(eq(schema.planShots.id, args.shotId));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  addPlanShot: defineAction({
    description: "给策划新增一个分镜。",
    request: shotInput.extend({ planId: z.number().int() }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select({ seq: schema.planShots.seq })
        .from(schema.planShots)
        .where(eq(schema.planShots.planId, args.planId))
        .orderBy(desc(schema.planShots.seq))
        .limit(1);
      const [row] = await db
        .insert(schema.planShots)
        .values({
          planId: args.planId,
          seq: (rows[0]?.seq ?? 0) + 1,
          visual: args.visual,
          camera: args.camera,
          duration: args.duration,
          prompt: args.prompt,
          voiceover: args.voiceover,
          subtitle: args.subtitle,
        })
        .returning({ id: schema.planShots.id });
      if (!row) throw new Error("新增分镜失败");
      ctx.invalidateQueries();
      return { id: row.id };
    },
  }),

  deletePlanShot: defineAction({
    description: "删除策划的一个分镜。",
    request: z.object({ shotId: z.number().int() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db
        .delete(schema.planShots)
        .where(eq(schema.planShots.id, args.shotId));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  deletePlan: defineAction({
    description: "删除一份策划及其全部分镜。",
    request: z.object({ id: z.number().int() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db.delete(schema.planShots).where(eq(schema.planShots.planId, args.id));
      await db.delete(schema.plans).where(eq(schema.plans.id, args.id));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  // ---- Zone 3: canvas ----
  listCanvases: defineAction({
    description: "列出全部节点画布。",
    request: z.object({}),
    response: z.object({
      canvases: z.array(
        z.object({
          id: z.number(),
          title: z.string(),
          updated_at: z.string(),
        }),
      ),
    }),
    async handler(ctx) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.canvases)
        .orderBy(desc(schema.canvases.updatedAt));
      return {
        canvases: rows.map((r) => ({
          id: r.id,
          title: r.title,
          updated_at: r.updatedAt.toISOString(),
        })),
      };
    },
  }),

  getCanvas: defineAction({
    description: "读取一张节点画布的节点与连线。",
    request: z.object({ id: z.number().int() }),
    response: z.object({
      id: z.number(),
      title: z.string(),
      nodes_json: z.string(),
      edges_json: z.string(),
    }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const [row] = await db
        .select()
        .from(schema.canvases)
        .where(eq(schema.canvases.id, args.id));
      if (!row) throw new Error("画布不存在");
      return {
        id: row.id,
        title: row.title,
        nodes_json: row.nodesJson,
        edges_json: row.edgesJson,
      };
    },
  }),

  saveCanvas: defineAction({
    description: "新建或保存一张节点画布（节点、连线、时间线排序）。",
    request: z.object({
      id: z.number().int().nullable().default(null),
      title: z.string().trim().min(1).max(200),
      nodes_json: z.string().max(200000),
      edges_json: z.string().max(100000),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      if (args.id) {
        await db
          .update(schema.canvases)
          .set({
            title: args.title,
            nodesJson: args.nodes_json,
            edgesJson: args.edges_json,
            updatedAt: new Date(),
          })
          .where(eq(schema.canvases.id, args.id));
        ctx.invalidateQueries();
        return { id: args.id };
      }
      const [row] = await db
        .insert(schema.canvases)
        .values({
          title: args.title,
          nodesJson: args.nodes_json,
          edgesJson: args.edges_json,
        })
        .returning({ id: schema.canvases.id });
      if (!row) throw new Error("保存画布失败");
      ctx.invalidateQueries();
      return { id: row.id };
    },
  }),

  deleteCanvas: defineAction({
    description: "删除一张节点画布。",
    request: z.object({ id: z.number().int() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db.delete(schema.canvases).where(eq(schema.canvases.id, args.id));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

// ---- Zone 4: director compiler ----
compilePrompt: defineAction({
description:
"把一条创意编译成 Muse Video 优化版提示词，并附 Veo、Kling、Sora、Wan、混元 5 个模型的参考版本；自动存入编译历史。默认单镜（约 10 秒一镜到底），只有传入逐镜节拍时才编译成多镜。",
request: z.object({
idea: z.string().trim().min(1).max(4000),
shot_prompts: z.array(z.string().max(4000)).max(30).default([]),
}),
response: z.object({
id: z.number(),
muse_prompt: z.string(),
negative_prompt: z.string(),
refs: z.array(
z.object({
model: z.string(),
duration: z.string(),
aspect: z.string(),
params: z.string(),
entry: z.string(),
prompt: z.string(),
}),
),
}),
async handler(ctx, args) {
const negative =
"换脸、五官漂移、服装变化、发型变化、手指畸形、多余肢体、肢体穿模、画面闪烁、光影跳变、镜头乱晃、低清、噪点、水印、字幕、logo、变形、卡顿";
// Default is ONE shot (single ~10s clip): a one-line idea must not be
// inflated into a multi-shot structure. Multi-shot only when the user
// explicitly supplied per-shot beats (one line per shot).
const beats =
args.shot_prompts.length > 0
? args.shot_prompts
: [
`单镜头一镜到底：在一个连续镜头内完整呈现「${args.idea}」，呈现核心场景与主角，动作自然展开、情绪一气呵成，不切镜`,
];
const single = beats.length === 1;
const totalSeconds = beats.length * 10;
const beatText = single
? (beats[0] ?? "")
: beats
.map((b, i) => `镜头${i + 1}（${i * 10}–${(i + 1) * 10}秒）：${b}`)
.join("\n");
const musePrompt = single
? [
`16:9 横屏 · 约 10 秒 · 单镜头一镜到底 · 写实电影质感 · 30fps`,
`主角的长相、发型、妆容、服装与配饰全程严格一致，不换脸、不变装；场景空间关系连贯，光线方向统一。`,
`${args.idea}`,
`\n${beatText}`,
`单镜头内运镜连贯：手持呼吸感与稳定推拉结合，动作一气呵成，不切镜。`,
`${negative}`,
].join("\n\n")
: [
`16:9 横屏 · 约 ${totalSeconds} 秒 · ${beats.length} 个镜头逐镜卡点切换 · 写实电影质感 · 30fps`,
`主角的长相、发型、妆容、服装与配饰在全部镜头中严格一致，不换脸、不变装；场景空间关系前后连贯，光线方向统一。`,
`${args.idea}`,
`\n${beatText}`,
`手持呼吸感与稳定推拉结合，切镜干脆，卡在动作与情绪节拍上。`,
`${negative}`,
].join("\n\n");
const refs = [
{
model: "Veo（Google Veo 3）",
duration: "单条 8 秒，可多条拼接",
aspect: "16:9 / 9:16",
params: "原生生成音频与对白；提示词用自然语言长句，单独写明音效与对白内容",
entry: "Google Flow / Gemini 应用（需 Google AI 订阅）",
prompt: single
? `Cinematic 16:9 video, one continuous 10-second single shot, no cuts. ${args.idea}. Keep the main character's face, hairstyle and outfit identical throughout. Shot: ${beatText}\nAudio: ambient sound and music matching the mood. Avoid: face morphing, extra fingers, flicker, watermark, subtitles.`
: `Cinematic 16:9 video, ${totalSeconds} seconds total across ${beats.length} shots. ${args.idea}. Keep the main character's face, hairstyle and outfit identical in every shot. Beats:\n${beatText}\nAudio: ambient sound and music matching the mood. Avoid: face morphing, extra fingers, flicker, watermark, subtitles.`,
},
{
model: "Kling（快手可灵）",
duration: "单条 5 秒 / 10 秒两档",
aspect: "16:9 / 9:16 / 1:1",
params: "图生视频与首尾帧是强项；运动幅度分低/高两档，复杂动作建议拆镜",
entry: "可灵 AI 官网 / App（klingai.com）",
prompt: single
? `${args.idea}，主角外貌与服装全程一致\n\n${beatText}\n电影感推拉摇移，单镜头一镜到底不切镜\n${negative}`
: `${args.idea}，主角外貌与服装全程一致\n\n${beatText}\n电影感推拉摇移，切镜卡点\n${negative}`,
},
{
model: "Sora（OpenAI）",
duration: "单条最长约 25 秒",
aspect: "16:9 / 9:16",
params: "长镜头物理连贯性强；用分镜脚本式写法，注明镜头切换时间点",
entry: "Sora 应用 / ChatGPT（需订阅）",
prompt: single
? `A 10-second cinematic video in 16:9, one continuous shot with no cuts. Story: ${args.idea}. The protagonist looks exactly the same throughout — same face, hair and clothes.\nShot: ${beatText}\nPhotorealistic, coherent physics, no morphing, no watermark, no captions.`
: `A ${totalSeconds}-second cinematic video in 16:9. Story: ${args.idea}. The protagonist looks exactly the same in every shot — same face, hair and clothes.\nStoryboard:\n${beatText}\nPhotorealistic, coherent physics, no morphing, no watermark, no captions.`,
},
{
model: "Wan（阿里万相）",
duration: "2–15 秒（文生视频单条）",
aspect: "16:9 / 9:16，720P / 1080P",
params: "按秒计费；图生视频对原图与人物一致性保持较好，中文提示词友好",
entry: "阿里云百炼控制台（需 API Key 与账户额度）",
prompt: single
? `写实电影感，16:9。${args.idea}。主角长相、发型、服装全程严格一致。\n镜头：${beatText}\n负面提示词：${negative}`
: `写实电影感，16:9。${args.idea}。主角长相、发型、服装全程严格一致。\n分镜：\n${beatText}\n负面提示词：${negative}`,
},
{
model: "混元（腾讯 HunyuanVideo）",
duration: "单条约 5 秒（开源版）",
aspect: "16:9，720P 为主",
params: "开源权重可本地部署，无按秒费用；显存需求高，短镜头多次生成再拼接",
entry: "GitHub 开源仓库本地部署 / 腾讯云",
prompt: single
? `电影质感短片，主题：${args.idea}。角色一致性锁定：同一张脸、同一套服装贯穿全片。\n镜头安排：${beatText}\n避免：${negative}`
: `电影质感短片，主题：${args.idea}。角色一致性锁定：同一张脸、同一套服装贯穿全部镜头。\n镜头安排：\n${beatText}\n避免：${negative}`,
},
];
const db = ctx.db<typeof schema>();
const [row] = await db
.insert(schema.compiles)
.values({
idea: args.idea,
musePrompt,
negativePrompt: negative,
shotsJson: JSON.stringify(beats),
refsJson: JSON.stringify(refs),
})
.returning({ id: schema.compiles.id});
if (!row) throw new Error("编译失败");
ctx.invalidateQueries();
return {
id: row.id,
muse_prompt: musePrompt,
negative_prompt: negative,
refs,
};
},
}),

listCompiles: defineAction({
description: "列出导演台编译历史。",
request: z.object({}),
response: z.object({
compiles: z.array(
z.object({
id: z.number(),
idea: z.string(),
created_at: z.string(),
}),
),
}),
async handler(ctx) {
const db = ctx.db<typeof schema>();
const rows = await db
.select()
.from(schema.compiles)
.orderBy(desc(schema.compiles.id));
return {
compiles: rows.map((r) => ({
id: r.id,
idea: r.idea,
created_at: r.createdAt.toISOString(),
})),
};
},
}),

getCompile: defineAction({
description: "读取一条编译历史的完整结果（Muse 优化版 + 5 个模型参考版本）。",
request: z.object({ id: z.number().int()}),
response: z.object({
id: z.number(),
idea: z.string(),
muse_prompt: z.string(),
negative_prompt: z.string(),
shots: z.array(z.string()),
refs: z.array(
z.object({
model: z.string(),
duration: z.string(),
aspect: z.string(),
params: z.string(),
entry: z.string(),
prompt: z.string(),
}),
),
created_at: z.string(),
}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const [row] = await db
.select()
.from(schema.compiles)
.where(eq(schema.compiles.id, args.id));
if (!row) throw new Error("编译记录不存在");
return {
id: row.id,
idea: row.idea,
muse_prompt: row.musePrompt,
negative_prompt: row.negativePrompt,
shots: JSON.parse(row.shotsJson) as string[],
refs: JSON.parse(row.refsJson) as {
model: string;
duration: string;
aspect: string;
params: string;
entry: string;
prompt: string;
}[],
created_at: row.createdAt.toISOString(),
};
},
}),

deleteCompile: defineAction({
description: "删除一条编译历史。",
request: z.object({ id: z.number().int()}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
await db.delete(schema.compiles).where(eq(schema.compiles.id, args.id));
ctx.invalidateQueries();
return { ok: true as const};
},
}),

// ---- Zone 5: productions ----
createProduction: defineAction({
description:
"用一句话新建成片任务单，派 Muse 生产任务生成脚本、关键帧与逐镜分镜。",
request: z.object({
idea: z.string().trim().min(1).max(2000),
burn_subtitles: z.boolean().default(false),
}),
response: z.object({ id: z.number()}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const [row] = await db
.insert(schema.productions)
.values({
title: args.idea.slice(0, 60),
idea: args.idea,
status: "planning",
burnSubtitles: args.burn_subtitles? 1: 0,
})
.returning({ id: schema.productions.id});
if (!row) throw new Error("创建成片任务失败");
const task = await ctx.agent.spawnTask(
[
"你是「AI 视频工作流」空间的成片筹备任务，内核是 Muse 本体。",
`用户的一句话创意：「${args.idea}」`,
"请产出一份成片任务单：",
"1) 片名；2) 完整脚本（梗概、人物、对白/旁白走向）；",
"3) 逐镜分镜 3-8 镜，每镜给出：画面内容、运镜、时长（秒，单镜约 10 秒）、可直接用于 Muse 视频生成的完整中文提示词（格式锁+角色锁定+逐镜节拍+负面提示词的写法）、配音台词、字幕文本、关键帧描述（这一镜定格画面的详细描述）。",
`完成后调用 saveProductionPlan 动作回传，productionId=${row.id}。`,
"若无法完成，调用 failProduction 动作说明原因。",
].join("\n"),
{
expectsAction: "saveProductionPlan",
dedupeKey: `production-plan-${row.id}`,
},
);
if (task.ok) {
await db
.update(schema.productions)
.set({ taskId: task.taskId})
.where(eq(schema.productions.id, row.id));
} else {
await db
.update(schema.productions)
.set({ status: "failed"})
.where(eq(schema.productions.id, row.id));
}
ctx.invalidateQueries();
return { id: row.id};
},
}),

createProductionFromCompile: defineAction({
description: "把一条导演台编译结果一键生成成片任务单（逐镜提示词直接落位）。",
request: z.object({
compileId: z.number().int(),
burn_subtitles: z.boolean().default(false),
}),
response: z.object({ id: z.number()}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const [comp] = await db
.select()
.from(schema.compiles)
.where(eq(schema.compiles.id, args.compileId));
if (!comp) throw new Error("编译记录不存在");
const beats = JSON.parse(comp.shotsJson) as string[];
const [row] = await db
.insert(schema.productions)
.values({
title: comp.idea.slice(0, 60),
idea: comp.idea,
script: comp.musePrompt,
status: "draft",
burnSubtitles: args.burn_subtitles? 1: 0,
})
.returning({ id: schema.productions.id});
if (!row) throw new Error("生成成片任务单失败");
for (let i = 0; i < beats.length; i++) {
const beat = beats[i]?? "";
await db.insert(schema.productionShots).values({
productionId: row.id,
seq: i + 1,
visual: beat,
duration: 10,
// Single-shot compile: the beat is already written into the prompt
// itself, so the shot uses the compiled prompt verbatim.
prompt: beats.length === 1 ? comp.musePrompt : `${comp.musePrompt}\n\n${beat}`,
keyframeDesc: beat,
});
}
ctx.invalidateQueries();
return { id: row.id};
},
}),

createFlowProduction: defineAction({
description:
"流水线第 3 步建单：把第 1 步确认的成品提示词（原样使用，不改写）与第 2 步选定的生成方式组装成成片任务单。有逐镜节拍时按节拍建多镜（每镜提示词 = 成品提示词全文 + 本镜节拍，与导演台转单口径一致）；无节拍时建成单镜头，提示词逐字落位。",
request: z.object({
idea: z.string().trim().max(2000).default(""),
prompt_text: z.string().trim().min(1).max(20000),
mode: z.enum(["text", "image", "video"]).default("text"),
shot_prompts: z.array(z.string().max(4000)).max(30).default([]),
burn_subtitles: z.boolean().default(false),
}),
response: z.object({ id: z.number()}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const beats = args.shot_prompts.map((s) => s.trim()).filter(Boolean);
const titleSrc = args.idea || args.prompt_text;
const [row] = await db
.insert(schema.productions)
.values({
title: titleSrc.replace(/\s+/g, " ").slice(0, 60),
idea: args.idea,
script: args.prompt_text,
promptText: args.prompt_text,
mode: args.mode,
status: "draft",
burnSubtitles: args.burn_subtitles? 1: 0,
})
.returning({ id: schema.productions.id});
if (!row) throw new Error("生成成片任务单失败");
if (beats.length > 0) {
for (let i = 0; i < beats.length; i++) {
const beat = beats[i]?? "";
await db.insert(schema.productionShots).values({
productionId: row.id,
seq: i + 1,
visual: beat,
duration: 10,
prompt: `${args.prompt_text}\n\n【本镜节拍】${beat}`,
keyframeDesc: beat,
});
}
} else {
// Finished prompt used verbatim as a single shot — never split, never
// rewritten (the 珊瑚橙 lesson).
await db.insert(schema.productionShots).values({
productionId: row.id,
seq: 1,
visual: args.prompt_text.slice(0, 300),
duration: 10,
prompt: args.prompt_text,
keyframeDesc: "",
});
}
ctx.invalidateQueries();
return { id: row.id};
},
}),

saveProductionPlan: defineAction({
description: "成片筹备任务回传脚本、关键帧与逐镜分镜并保存。",
request: z.object({
productionId: z.number().int(),
title: z.string().min(1).max(200),
script: z.string().max(20000),
shots: z
.array(shotInput.extend({ keyframe_desc: z.string().max(2000).default("")}))
.min(1)
.max(30),
}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
await db
.update(schema.productions)
.set({ title: args.title, script: args.script, status: "draft"})
.where(eq(schema.productions.id, args.productionId));
await db
.delete(schema.productionShots)
.where(eq(schema.productionShots.productionId, args.productionId));
for (let i = 0; i < args.shots.length; i++) {
const s = args.shots[i];
if (!s) continue;
await db.insert(schema.productionShots).values({
productionId: args.productionId,
seq: i + 1,
visual: s.visual,
camera: s.camera,
duration: s.duration,
prompt: s.prompt,
voiceover: s.voiceover,
subtitle: s.subtitle,
keyframeDesc: s.keyframe_desc,
});
}
ctx.invalidateQueries();
return { ok: true as const};
},
}),

failProduction: defineAction({
description: "成片筹备/生产任务报告失败及原因。",
request: z.object({
productionId: z.number().int(),
error: z.string().max(2000).default(""),
}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const shots = await db
.select({ status: schema.productionShots.status})
.from(schema.productionShots)
.where(eq(schema.productionShots.productionId, args.productionId));
if (shots.length === 0) {
// Planning-stage failure: nothing was ever produced.
await db
.update(schema.productions)
.set({ status: "failed"})
.where(eq(schema.productions.id, args.productionId));
} else {
// Assembly-stage failure: shots are intact, fall back to the status the
// real progress implies (e.g. 待合成） instead of failing the production.
const [prod] = await db
.select()
.from(schema.productions)
.where(eq(schema.productions.id, args.productionId));
const next = computeProductionStatus(
"draft",
shots.map((s) => s.status),
prod?.finalBlobKey!= null,
);
await db
.update(schema.productions)
.set({ status: next})
.where(eq(schema.productions.id, args.productionId));
}
ctx.invalidateQueries();
return { ok: true as const};
},
}),

listProductions: defineAction({
description: "列出全部成片任务（看板）。",
request: z.object({}),
response: z.object({
productions: z.array(
z.object({
id: z.number(),
title: z.string(),
idea: z.string(),
status: z.string(),
mode: z.string(),
prompt_text: z.string(),
burn_subtitles: z.boolean(),
has_final: z.boolean(),
final_url: z.string().nullable(),
has_ref_image: z.boolean(),
has_ref_video: z.boolean(),
shot_total: z.number(),
shot_done: z.number(),
shot_generating: z.number(),
shot_failed: z.number(),
created_at: z.string(),
}),
),
}),
async handler(ctx) {
const db = ctx.db<typeof schema>();
const rows = await db
.select()
.from(schema.productions)
.orderBy(desc(schema.productions.id));
const out = [];
for (const r of rows) {
const shots = await db
.select({ status: schema.productionShots.status})
.from(schema.productionShots)
.where(eq(schema.productionShots.productionId, r.id));
out.push({
id: r.id,
title: r.title,
idea: r.idea,
// Derived from real shot progress so the board never shows a stale
// "制作中" after every shot has actually finished.
status: computeProductionStatus(
r.status,
shots.map((s) => s.status),
r.finalBlobKey!= null,
),
mode: r.mode,
prompt_text: r.promptText,
burn_subtitles: r.burnSubtitles === 1,
has_final: r.finalBlobKey!= null,
final_url: await videoUrlOrNull(ctx, r.finalBlobKey),
has_ref_image: r.refImageKey!= null,
has_ref_video: r.refVideoKey!= null,
shot_total: shots.length,
shot_done: shots.filter((s) => s.status === "done").length,
shot_generating: shots.filter((s) => s.status === "generating").length,
shot_failed: shots.filter((s) => s.status === "failed").length,
created_at: r.createdAt.toISOString(),
});
}
return { productions: out};
},
}),

getProduction: defineAction({
description: "读取一份成片任务单：脚本、逐镜分镜、逐镜生成状态与成片播放地址。",
request: z.object({ id: z.number().int()}),
response: z.object({
production: z.object({
id: z.number(),
title: z.string(),
idea: z.string(),
script: z.string(),
prompt_text: z.string(),
mode: z.string(),
status: z.string(),
burn_subtitles: z.boolean(),
final_url: z.string().nullable(),
ref_image_url: z.string().nullable(),
ref_video_url: z.string().nullable(),
created_at: z.string(),
}),
shots: z.array(prodShotShape),
}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const [prod] = await db
.select()
.from(schema.productions)
.where(eq(schema.productions.id, args.id));
if (!prod) throw new Error("成片任务不存在");
const shots = await db
.select()
.from(schema.productionShots)
.where(eq(schema.productionShots.productionId, args.id))
.orderBy(asc(schema.productionShots.seq));
const shotOut = [];
for (const s of shots) {
shotOut.push({
id: s.id,
seq: s.seq,
visual: s.visual,
camera: s.camera,
duration: s.duration,
prompt: s.prompt,
voiceover: s.voiceover,
subtitle: s.subtitle,
keyframe_desc: s.keyframeDesc,
status: s.status,
gen_mode: s.genMode,
accepted: s.accepted === 1,
video_url: await videoUrlOrNull(ctx, s.videoBlobKey),
error: s.error,
ref_image_url: await blobUrlOrNull(ctx, s.refImageKey),
effective_image_url: await blobUrlOrNull(ctx, s.refImageKey ?? prod.refImageKey),
used_image_url: await blobUrlOrNull(ctx, s.usedImageKey),
});
}
return {
production: {
id: prod.id,
title: prod.title,
idea: prod.idea,
script: prod.script,
prompt_text: prod.promptText,
mode: prod.mode,
status: computeProductionStatus(
prod.status,
shots.map((s) => s.status),
prod.finalBlobKey!= null,
),
burn_subtitles: prod.burnSubtitles === 1,
final_url: await videoUrlOrNull(ctx, prod.finalBlobKey),
ref_image_url: await blobUrlOrNull(ctx, prod.refImageKey),
ref_video_url: await videoUrlOrNull(ctx, prod.refVideoKey),
created_at: prod.createdAt.toISOString(),
},
shots: shotOut,
};
},
}),

setProductionRefImage: defineAction({
description:
"给成片任务设置一张全片参考图/首帧图（图生视频用），未单独设图的镜头自动继承它。",
request: z.object({
productionId: z.number().int(),
image_data: z.string().min(1).max(12_000_000),
content_type: z.string().max(50),
}),
response: z.object({ ok: z.literal(true), image_url: z.string() }),
async handler(ctx, args): Promise<{ ok: true; image_url: string }> {
const db = ctx.db<typeof schema>();
const [prod] = await db
.select()
.from(schema.productions)
.where(eq(schema.productions.id, args.productionId));
if (!prod) throw new Error("成片任务不存在");
const { bytes, ext } = decodeRefImage(args.image_data, args.content_type);
const key = `refs/prod-${args.productionId}.${ext}`;
await ctx.blobs.put(key, bytes, { contentType: args.content_type });
if (prod.refImageKey && prod.refImageKey !== key) {
// Keep the old file if a shot still records it as its used image.
const usedRows = await db
.select({ id: schema.productionShots.id })
.from(schema.productionShots)
.where(eq(schema.productionShots.usedImageKey, prod.refImageKey));
if (usedRows.length === 0) {
await ctx.blobs.delete(prod.refImageKey).catch(() => {});
}
}
await db
.update(schema.productions)
.set({ refImageKey: key, mode: "image" })
.where(eq(schema.productions.id, args.productionId));
ctx.invalidateQueries();
return { ok: true as const, image_url: await ctx.blobs.getUrl(key) };
},
}),

clearProductionRefImage: defineAction({
description: "删除成片任务的全片参考图。",
request: z.object({ productionId: z.number().int() }),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const [prod] = await db
.select()
.from(schema.productions)
.where(eq(schema.productions.id, args.productionId));
if (prod?.refImageKey) {
const usedRows = await db
.select({ id: schema.productionShots.id })
.from(schema.productionShots)
.where(eq(schema.productionShots.usedImageKey, prod.refImageKey));
if (usedRows.length === 0) {
await ctx.blobs.delete(prod.refImageKey).catch(() => {});
}
await db
.update(schema.productions)
.set({ refImageKey: null })
.where(eq(schema.productions.id, args.productionId));
}
ctx.invalidateQueries();
return { ok: true as const };
},
}),

setProductionRefVideo: defineAction({
description:
"给成片任务设置一段参考视频（视频生视频用）：内核抽帧/解析其内容与运镜后按提示词重新生成新视频，不逐帧编辑原视频。",
request: z.object({
productionId: z.number().int(),
video_data: z.string().min(1).max(90_000_000),
content_type: z.string().max(50),
}),
response: z.object({ ok: z.literal(true), video_url: z.string() }),
async handler(ctx, args): Promise<{ ok: true; video_url: string }> {
const db = ctx.db<typeof schema>();
const [prod] = await db
.select()
.from(schema.productions)
.where(eq(schema.productions.id, args.productionId));
if (!prod) throw new Error("成片任务不存在");
const { bytes, ext } = decodeRefVideo(args.video_data, args.content_type);
const key = `refs/prod-video-${args.productionId}.${ext}`;
await ctx.blobs.put(key, bytes, { contentType: args.content_type });
if (prod.refVideoKey && prod.refVideoKey !== key) {
await ctx.blobs.delete(prod.refVideoKey).catch(() => {});
}
await db
.update(schema.productions)
.set({ refVideoKey: key, mode: "video" })
.where(eq(schema.productions.id, args.productionId));
ctx.invalidateQueries();
return {
ok: true as const,
video_url: (await videoUrlOrNull(ctx, key)) ?? (await ctx.blobs.getUrl(key)),
};
},
}),

clearProductionRefVideo: defineAction({
description: "删除成片任务的参考视频。",
request: z.object({ productionId: z.number().int() }),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const [prod] = await db
.select()
.from(schema.productions)
.where(eq(schema.productions.id, args.productionId));
if (prod?.refVideoKey) {
await ctx.blobs.delete(prod.refVideoKey).catch(() => {});
await db
.update(schema.productions)
.set({ refVideoKey: null })
.where(eq(schema.productions.id, args.productionId));
}
ctx.invalidateQueries();
return { ok: true as const };
},
}),

setShotRefImage: defineAction({
description:
"给单个镜头设置参考图/首帧图（图生视频用），优先于全片参考图。",
request: z.object({
shotId: z.number().int(),
image_data: z.string().min(1).max(12_000_000),
content_type: z.string().max(50),
}),
response: z.object({ ok: z.literal(true), image_url: z.string() }),
async handler(ctx, args): Promise<{ ok: true; image_url: string }> {
const db = ctx.db<typeof schema>();
const [shot] = await db
.select()
.from(schema.productionShots)
.where(eq(schema.productionShots.id, args.shotId));
if (!shot) throw new Error("分镜不存在");
const { bytes, ext } = decodeRefImage(args.image_data, args.content_type);
const key = `refs/shot-${args.shotId}.${ext}`;
await ctx.blobs.put(key, bytes, { contentType: args.content_type });
if (
shot.refImageKey &&
shot.refImageKey !== key &&
shot.refImageKey !== shot.usedImageKey
) {
await ctx.blobs.delete(shot.refImageKey).catch(() => {});
}
await db
.update(schema.productionShots)
.set({ refImageKey: key })
.where(eq(schema.productionShots.id, args.shotId));
ctx.invalidateQueries();
return { ok: true as const, image_url: await ctx.blobs.getUrl(key) };
},
}),

clearShotRefImage: defineAction({
description: "删除单个镜头的参考图（之后回退到全片参考图）。",
request: z.object({ shotId: z.number().int() }),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const [shot] = await db
.select()
.from(schema.productionShots)
.where(eq(schema.productionShots.id, args.shotId));
if (shot?.refImageKey) {
if (shot.refImageKey !== shot.usedImageKey) {
await ctx.blobs.delete(shot.refImageKey).catch(() => {});
}
await db
.update(schema.productionShots)
.set({ refImageKey: null })
.where(eq(schema.productionShots.id, args.shotId));
}
ctx.invalidateQueries();
return { ok: true as const };
},
}),

updateProduction: defineAction({
description: "编辑成片任务的标题、看板状态或是否烧录字幕。",
request: z.object({
id: z.number().int(),
title: z.string().trim().min(1).max(200).optional(),
status: z
.enum([
"planning",
"draft",
"producing",
"ready",
"assembling",
"done",
"partial",
"failed",
])
.optional(),
burn_subtitles: z.boolean().optional(),
}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const patch: Partial<typeof schema.productions.$inferInsert> = {};
if (args.title!== undefined) patch.title = args.title;
if (args.status!== undefined) patch.status = args.status;
if (args.burn_subtitles!== undefined)
patch.burnSubtitles = args.burn_subtitles? 1: 0;
await db
.update(schema.productions)
.set(patch)
.where(eq(schema.productions.id, args.id));
ctx.invalidateQueries();
return { ok: true as const};
},
}),

deleteProduction: defineAction({
description: "删除一份成片任务单及其全部分镜。",
request: z.object({ id: z.number().int()}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
await db
.delete(schema.productionShots)
.where(eq(schema.productionShots.productionId, args.id));
await db
.delete(schema.productions)
.where(eq(schema.productions.id, args.id));
ctx.invalidateQueries();
return { ok: true as const};
},
}),

updateProductionShot: defineAction({
description: "编辑成片分镜（画面、运镜、时长、提示词、配音、字幕、关键帧）。",
request: shotInput.extend({
shotId: z.number().int(),
keyframe_desc: z.string().max(2000).default(""),
}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
await db
.update(schema.productionShots)
.set({
visual: args.visual,
camera: args.camera,
duration: args.duration,
prompt: args.prompt,
voiceover: args.voiceover,
subtitle: args.subtitle,
keyframeDesc: args.keyframe_desc,
})
.where(eq(schema.productionShots.id, args.shotId));
ctx.invalidateQueries();
return { ok: true as const};
},
}),

setShotGenMode: defineAction({
description:
"设置单个镜头的生成方式：inherit 跟随全片（图生任务带参考图、视频生任务带参考视频），text 本镜文生——只用本镜文字提示词出片，不带参考图也不带参考视频。",
request: z.object({
shotId: z.number().int(),
gen_mode: z.enum(["inherit", "text"]),
}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const [shot] = await db
.select({ id: schema.productionShots.id })
.from(schema.productionShots)
.where(eq(schema.productionShots.id, args.shotId));
if (!shot) throw new Error("分镜不存在");
await db
.update(schema.productionShots)
.set({ genMode: args.gen_mode })
.where(eq(schema.productionShots.id, args.shotId));
ctx.invalidateQueries();
return { ok: true as const };
},
}),

setShotAccepted: defineAction({
description: "给单个镜头设置/取消「已验收」标记（逐镜验收模式点「满意」时置为已验收）。",
request: z.object({ shotId: z.number().int(), accepted: z.boolean() }),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const [shot] = await db
.select({ id: schema.productionShots.id })
.from(schema.productionShots)
.where(eq(schema.productionShots.id, args.shotId));
if (!shot) throw new Error("分镜不存在");
await db
.update(schema.productionShots)
.set({ accepted: args.accepted ? 1 : 0 })
.where(eq(schema.productionShots.id, args.shotId));
ctx.invalidateQueries();
return { ok: true as const };
},
}),

addProductionShot: defineAction({
description: "给成片任务单新增一个分镜。",
request: shotInput.extend({
productionId: z.number().int(),
keyframe_desc: z.string().max(2000).default(""),
}),
response: z.object({ id: z.number()}),
async handler(ctx, args) {
const db = ctx.db<typeof schema>();
const rows = await db
.select({ seq: schema.productionShots.seq})
.from(schema.productionShots)
.where(eq(schema.productionShots.productionId, args.productionId))
.orderBy(desc(schema.productionShots.seq))
.limit(1);
const [row] = await db
.insert(schema.productionShots)
.values({
productionId: args.productionId,
seq: (rows[0]?.seq?? 0) + 1,
visual: args.visual,
camera: args.camera,
duration: args.duration,
prompt: args.prompt,
voiceover: args.voiceover,
subtitle: args.subtitle,
keyframeDesc: args.keyframe_desc,
})
.returning({ id: schema.productionShots.id});
if (!row) throw new Error("新增分镜失败");
await syncProductionStatus(ctx, args.productionId);
ctx.invalidateQueries();
return { id: row.id};
},
}),

deleteProductionShot: defineAction({
description: "删除成片任务单的一个分镜。",
request: z.object({ shotId: z.number().int()}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const [shot] = await db
.select({ productionId: schema.productionShots.productionId})
.from(schema.productionShots)
.where(eq(schema.productionShots.id, args.shotId));
await db
.delete(schema.productionShots)
.where(eq(schema.productionShots.id, args.shotId));
if (shot) await syncProductionStatus(ctx, shot.productionId);
ctx.invalidateQueries();
return { ok: true as const};
},
}),

produceShot: defineAction({
description:
"向 Muse 内核派工生成某一个镜头的视频（单镜约 10 秒），状态实时回写；镜头有参考图时（本镜图优先、全片图继承）走图生视频，图片随派工一并交出并记录在镜头上；镜头切到「本镜文生」时只用文字提示词出片，不带参考图也不带参考视频。",
request: z.object({ shotId: z.number().int()}),
response: z.object({
ok: z.literal(true),
image_used: z.boolean(),
text_only: z.boolean(),
}),
async handler(
ctx,
args,
): Promise<{ ok: true; image_used: boolean; text_only: boolean }> {
const db = ctx.db<typeof schema>();
const [shot] = await db
.select()
.from(schema.productionShots)
.where(eq(schema.productionShots.id, args.shotId));
if (!shot) throw new Error("分镜不存在");
const [prod] = await db
.select()
.from(schema.productions)
.where(eq(schema.productions.id, shot.productionId));
// 本镜文生：只用本镜的文字提示词，全片的参考图与参考视频都不带。
const textOnly = shot.genMode === "text";
// Effective reference image: the shot's own wins, else the production's.
const imageKey = textOnly ? null : (shot.refImageKey ?? prod?.refImageKey ?? null);
const imageUrl = await blobUrlOrNull(ctx, imageKey);
const usedImageKey = imageUrl ? imageKey : null;
// Reference video (mode="video"): handed to the kernel for analysis /
// frame sampling; the shot is regenerated from it, never edited in place.
const refVideoUrl =
!textOnly && prod?.mode === "video"
? await blobUrlOrNull(ctx, prod.refVideoKey)
: null;
await db
.update(schema.productionShots)
.set({ status: "generating", error: null, usedImageKey, accepted: 0 })
.where(eq(schema.productionShots.id, args.shotId));
await syncProductionStatus(ctx, shot.productionId);
const task = await ctx.agent.spawnTask(
[
"你是「AI 视频工作流」空间的出片任务，内核是 Muse 本体（不是任何第三方 API）。",
`请用你自己的视频生成能力生成下面这一个镜头的视频：时长约 ${shot.duration} 秒；画幅以提示词正文中写明的参数为准（例如竖屏 9:16 就出竖屏），正文未写明时用 16:9 横屏。`,
`${shot.visual}`,
`${shot.camera}`,
`\n${shot.prompt}`,
...(textOnly
? [
"【文生视频 · 本镜只用文字提示词】",
"本镜不使用任何参考图，也不使用参考视频：只按上面的画面、运镜与提示词文字生成这一镜。不要等待或索要图片/视频素材，也不要借用其他镜头的参考图。",
]
: []),
...(usedImageKey
? [
"【图生视频 · 本镜头带参考图，必须用图】",
`参考图地址：${imageUrl}（相对空间根目录的地址）。先调用本空间（slug: ai-shi-pin-gong-zuo-liu）的 getProduction 动作（id=${shot.productionId}）核对本镜头的 effective_image_url，再用 curl 把该地址的文件下载到本地，得到参考图图片文件。`,
"生成本镜头时必须走图生视频：把这张参考图作为首帧图/参考图传入你的视频生成；人物长相、服装、场景与画风以参考图为准，保持原图的视角与风格，在此基础上按下文提示词的动作与运镜生成。不得忽略参考图、不得换人换装。",
"服务端已把本镜本次实际使用的参考图记录在镜头数据上，回传视频时无需再报图片。",
]
: []),
...(refVideoUrl
? [
"【视频生视频 · 参考视频重生成，必须按此口径执行】",
`参考视频地址：${refVideoUrl}（相对空间根目录的地址）。先调用本空间（slug: ai-shi-pin-gong-zuo-liu）的 getProduction 动作（id=${shot.productionId}）核对 ref_video_url，再用 curl 把该地址的文件下载到本地。`,
"用 ffmpeg 从参考视频抽取关键帧并解析它的内容、主体、动作节奏与运镜方式，然后按下文提示词重新生成一条新视频：主体、动作与运镜尽量贴合参考视频，画风与细节以提示词为准。",
"注意口径：这是「以参考视频为蓝本重新生成」，不是逐帧修改或剪辑原视频；不要把原视频文件直接回传当作生成结果。",
]
: []),
"生成完成后，把成片视频文件通过 saveShotVideo 动作回传保存：" +
`shotId=${shot.id}，视频文件用 {"$file": "<视频文件路径>"} 的方式作为 video 字段传入。`,
"若生成被内容审核拒绝或失败，调用 failShot 动作并在 error 里写明真实原因，不要编造。",
].join("\n"),
{
expectsAction: "saveShotVideo",
dedupeKey: `shot-${shot.id}-${Date.now()}`,
},
);
if (!task.ok) {
await db
.update(schema.productionShots)
.set({ status: "failed", error: "派工失败，请重试"})
.where(eq(schema.productionShots.id, args.shotId));
await syncProductionStatus(ctx, shot.productionId);
}
ctx.invalidateQueries();
return {
ok: true as const,
image_used: usedImageKey != null,
text_only: textOnly,
};
},
}),

saveShotVideo: defineAction({
description: "出片任务回传单个镜头的视频文件并保存到空间存储。",
request: z.object({
shotId: z.number().int(),
video: z.string().min(1),
content_type: z.string().max(100).default("video/mp4"),
}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const [shot] = await db
.select()
.from(schema.productionShots)
.where(eq(schema.productionShots.id, args.shotId));
if (!shot) throw new Error("分镜不存在");
const key = `shots/${args.shotId}.mp4`;
await ctx.blobs.put(key, b64ToBytes(args.video), {
contentType: args.content_type || "video/mp4",
});
await db
.update(schema.productionShots)
.set({ status: "done", videoBlobKey: key, error: null})
.where(eq(schema.productionShots.id, args.shotId));
// Advance the production itself: when the last shot lands it must leave
// "producing" and become 待合成 (or 已完成 if a final already exists).
await syncProductionStatus(ctx, shot.productionId);
ctx.invalidateQueries();
return { ok: true as const};
},
}),

failShot: defineAction({
description: "出片任务报告某镜头生成失败及真实原因。",
request: z.object({
shotId: z.number().int(),
error: z.string().max(2000).default("生成失败"),
}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const [shot] = await db
.select({ productionId: schema.productionShots.productionId})
.from(schema.productionShots)
.where(eq(schema.productionShots.id, args.shotId));
await db
.update(schema.productionShots)
.set({ status: "failed", error: args.error})
.where(eq(schema.productionShots.id, args.shotId));
if (shot) await syncProductionStatus(ctx, shot.productionId);
ctx.invalidateQueries();
return { ok: true as const};
},
}),

assembleProduction: defineAction({
description:
"派 Muse 生产任务把全部已完成镜头按顺序用 ffmpeg 拼接为成片（可选烧录字幕）。",
request: z.object({ productionId: z.number().int()}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const [prod] = await db
.select()
.from(schema.productions)
.where(eq(schema.productions.id, args.productionId));
if (!prod) throw new Error("成片任务不存在");
const shots = await db
.select()
.from(schema.productionShots)
.where(eq(schema.productionShots.productionId, args.productionId))
.orderBy(asc(schema.productionShots.seq));
const done = shots.filter((s) => s.status === "done" && s.videoBlobKey);
if (done.length === 0) throw new Error("还没有已完成的镜头，无法拼接");
const task = await ctx.agent.spawnTask(
[
"你是「AI 视频工作流」空间的成片拼接任务，内核是 Muse 本体。",
`请把成片任务 #${prod.id}「${prod.title}」的已完成镜头按镜头顺序拼接成一条完整成片：`,
`1) 调用本空间（slug: ai-shi-pin-gong-zuo-liu）的 getProduction 动作（id=${prod.id}），拿到每个已完成镜头的 video_url、时长与字幕；`,
"2) 用 curl 按 seq 顺序把各镜头视频下载到 /tmp 的工作目录；",
"3) 用 ffmpeg 的 concat 方式按顺序拼接（优先 -c copy，失败则重编码为 H.264/AAC、16:9）；",
prod.burnSubtitles === 1
? "4) 本任务要求烧录字幕：按各镜时长累加生成 SRT 并用 ffmpeg subtitles 滤镜烧录进画面；"
: "4) 本任务不烧录字幕；",
`5) 完成后调用 saveFinalVideo 动作回传成片文件：productionId=${prod.id}，视频用 {"$file": "<成片文件路径>"} 作为 video 字段传入。`,
"若拼接失败，调用 failProduction 动作说明原因。",
].join("\n"),
{
expectsAction: "saveFinalVideo",
dedupeKey: `assemble-${prod.id}-${Date.now()}`,
},
);
if (!task.ok) throw new Error("拼接派工失败，请重试");
await db
.update(schema.productions)
.set({ status: "assembling"})
.where(eq(schema.productions.id, args.productionId));
ctx.invalidateQueries();
return { ok: true as const};
},
}),

saveFinalVideo: defineAction({
description: "拼接任务回传成片文件并保存，成片任务标记完成。",
request: z.object({
productionId: z.number().int(),
video: z.string().min(1),
content_type: z.string().max(100).default("video/mp4"),
}),
response: okResponse,
async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
const db = ctx.db<typeof schema>();
const key = `finals/${args.productionId}.mp4`;
await ctx.blobs.put(key, b64ToBytes(args.video), {
contentType: args.content_type || "video/mp4",
});
const shots = await db
.select({ status: schema.productionShots.status})
.from(schema.productionShots)
.where(eq(schema.productionShots.productionId, args.productionId));
const allDone =
shots.length > 0 && shots.every((s) => s.status === "done");
await db
.update(schema.productions)
.set({
finalBlobKey: key,
status: allDone? "done": "partial",
})
.where(eq(schema.productions.id, args.productionId));
ctx.invalidateQueries();
return { ok: true as const};
},
}),
} satisfies ActionsModule;
