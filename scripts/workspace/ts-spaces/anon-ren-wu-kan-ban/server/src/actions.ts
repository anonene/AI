// 任务看板 actions。
// 读：listTasks（看板 + 每项任务的检查点与进展时间线）。
// 写（供助手维护看板）：createTask / updateTask / setSteps / addUpdate /
// completeTask / archiveTask / seedInitialTasks（一次性种入用户给定的初始任务）。

import {
defineAction,
z,
type ActionsModule,
type Ctx,
} from "@hatch/space-sdk";
import { asc, desc, eq } from "drizzle-orm";
import type { BatchItem } from "drizzle-orm/batch";
import * as schema from "./schema";

const statusEnum = z.enum(schema.TASK_STATUSES);
const ownerEnum = z.enum(schema.NEXT_OWNERS);
const modeEnum = z.enum(schema.PROGRESS_MODES);

const stepOut = z.object({
  id: z.number(),
  label: z.string(),
  done: z.boolean(),
});

const updateOut = z.object({
  id: z.number(),
  text: z.string(),
  created_at: z.string(),
});

const taskOut = z.object({
  id: z.number(),
  title: z.string(),
  summary: z.string(),
  status: statusEnum,
  next_owner: ownerEnum,
  progress_mode: modeEnum,
  progress_note: z.string(),
  steps: z.array(stepOut),
  updates: z.array(updateOut),
  archived: z.boolean(),
  completed_at: z.string().nullable(),
  created_at: z.string(),
  updated_at: z.string(),
});

const okResponse = z.object({ ok: z.literal(true) });

type TaskRow = typeof schema.tasks.$inferSelect;

async function loadTaskViews(
  ctx: Ctx,
  includeArchived: boolean,
): Promise<z.infer<typeof taskOut>[]> {
  const db = ctx.db<typeof schema>();
  const rows = await db
    .select()
    .from(schema.tasks)
    .orderBy(asc(schema.tasks.sortOrder), asc(schema.tasks.id));
  const visible = rows.filter((r) => includeArchived || r.archived === 0);
  const views: z.infer<typeof taskOut>[] = [];
  for (const row of visible) {
    views.push(await toView(ctx, row));
  }
  return views;
}

async function toView(
  ctx: Ctx,
  row: TaskRow,
): Promise<z.infer<typeof taskOut>> {
  const db = ctx.db<typeof schema>();
  const steps = await db
    .select()
    .from(schema.taskSteps)
    .where(eq(schema.taskSteps.taskId, row.id))
    .orderBy(asc(schema.taskSteps.sortOrder), asc(schema.taskSteps.id));
  const updates = await db
    .select()
    .from(schema.taskUpdates)
    .where(eq(schema.taskUpdates.taskId, row.id))
    .orderBy(desc(schema.taskUpdates.createdAt), desc(schema.taskUpdates.id));
  return {
    id: row.id,
    title: row.title,
    summary: row.summary,
    status: row.status,
    next_owner: row.nextOwner,
    progress_mode: row.progressMode,
    progress_note: row.progressNote,
    steps: steps.map((s) => ({ id: s.id, label: s.label, done: s.done === 1 })),
    updates: updates.map((u) => ({
      id: u.id,
      text: u.text,
      created_at: u.createdAt.toISOString(),
    })),
    archived: row.archived === 1,
    completed_at: row.completedAt ? row.completedAt.toISOString() : null,
    created_at: row.createdAt.toISOString(),
    updated_at: row.updatedAt.toISOString(),
  };
}

const stepInput = z.object({
  label: z.string().trim().min(1).max(120),
  done: z.boolean().default(false),
});

export const Actions = {
  listTasks: defineAction({
    description:
      "列出任务看板上的全部任务（含检查点与进展记录时间线），默认不含已归档任务。",
    request: z.object({
      include_archived: z.boolean().default(false),
    }),
    response: z.object({ tasks: z.array(taskOut) }),
    async handler(ctx, args) {
      return { tasks: await loadTaskViews(ctx, args.include_archived) };
    },
  }),

  createTask: defineAction({
    description:
      "在看板上新建一项任务，可同时给出真实检查点列表（进度由已完成/总步数推导）。",
    request: z.object({
      title: z.string().trim().min(1).max(80),
      summary: z.string().trim().min(1).max(200),
      status: statusEnum.default("in_progress"),
      next_owner: ownerEnum.default("assistant"),
      progress_mode: modeEnum.default("steps"),
      progress_note: z.string().trim().max(200).default(""),
      steps: z.array(stepInput).max(30).default([]),
      update_text: z.string().trim().max(500).optional(),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const now = new Date();
      const maxRow = await db
        .select({ sortOrder: schema.tasks.sortOrder })
        .from(schema.tasks)
        .orderBy(desc(schema.tasks.sortOrder))
        .limit(1);
      const sortOrder = (maxRow[0]?.sortOrder ?? 0) + 1;
      const inserted = await db
        .insert(schema.tasks)
        .values({
          title: args.title,
          summary: args.summary,
          status: args.status,
          nextOwner: args.next_owner,
          progressMode: args.progress_mode,
          progressNote: args.progress_note,
          sortOrder,
          completedAt: args.status === "done" ? now : null,
          createdAt: now,
          updatedAt: now,
        })
        .returning({ id: schema.tasks.id });
      const task = inserted[0];
      if (!task) throw new Error("createTask: insert returned no rows");
      const statements: BatchItem<"sqlite">[] = args.steps.map((s, i) =>
        db.insert(schema.taskSteps).values({
          taskId: task.id,
          label: s.label,
          done: s.done ? 1 : 0,
          sortOrder: i,
        }),
      );
      if (args.update_text) {
        statements.push(
          db.insert(schema.taskUpdates).values({
            taskId: task.id,
            text: args.update_text,
            createdAt: now,
          }),
        );
      }
      const [first, ...rest] = statements;
      if (first) await db.batch([first, ...rest]);
      ctx.invalidateQueries();
      return { id: task.id };
    },
  }),

  updateTask: defineAction({
    description:
      "更新一项任务的状态、下一步在谁手里、标题、说明或进度口径说明。",
    request: z.object({
      id: z.number().int().positive(),
      title: z.string().trim().min(1).max(80).optional(),
      summary: z.string().trim().min(1).max(200).optional(),
      status: statusEnum.optional(),
      next_owner: ownerEnum.optional(),
      progress_mode: modeEnum.optional(),
      progress_note: z.string().trim().max(200).optional(),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const patch: Partial<TaskRow> = { updatedAt: new Date() };
      if (args.title !== undefined) patch.title = args.title;
      if (args.summary !== undefined) patch.summary = args.summary;
      if (args.status !== undefined) {
        patch.status = args.status;
        if (args.status === "done") patch.completedAt = new Date();
      }
      if (args.next_owner !== undefined) patch.nextOwner = args.next_owner;
      if (args.progress_mode !== undefined) patch.progressMode = args.progress_mode;
      if (args.progress_note !== undefined) patch.progressNote = args.progress_note;
      await db
        .update(schema.tasks)
        .set(patch)
        .where(eq(schema.tasks.id, args.id));
      ctx.invalidateQueries();
      return { ok: true };
    },
  }),

  setSteps: defineAction({
    description:
      "整体替换一项任务的检查点列表（标签 + 是否完成），进度条按已完成/总步数重新推导。",
    request: z.object({
      id: z.number().int().positive(),
      steps: z.array(stepInput).max(30),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const statements: BatchItem<"sqlite">[] = [
        db
          .delete(schema.taskSteps)
          .where(eq(schema.taskSteps.taskId, args.id)),
        ...args.steps.map((s, i) =>
          db.insert(schema.taskSteps).values({
            taskId: args.id,
            label: s.label,
            done: s.done ? 1 : 0,
            sortOrder: i,
          }),
        ),
        db
          .update(schema.tasks)
          .set({ updatedAt: new Date() })
          .where(eq(schema.tasks.id, args.id)),
      ];
      const [first, ...rest] = statements;
      if (first) await db.batch([first, ...rest]);
      ctx.invalidateQueries();
      return { ok: true };
    },
  }),

  addUpdate: defineAction({
    description: "给一项任务追加一条进展记录（进入它时间线，并刷新最近更新时间）。",
    request: z.object({
      id: z.number().int().positive(),
      text: z.string().trim().min(1).max(500),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const now = new Date();
      await db.batch([
        db.insert(schema.taskUpdates).values({
          taskId: args.id,
          text: args.text,
          createdAt: now,
        }),
        db
          .update(schema.tasks)
          .set({ updatedAt: now })
          .where(eq(schema.tasks.id, args.id)),
      ]);
      ctx.invalidateQueries();
      return { ok: true };
    },
  }),

  completeTask: defineAction({
    description: "把一项任务标记为已完成（记录完成时间，下一步置为无）。",
    request: z.object({ id: z.number().int().positive() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const now = new Date();
      await db
        .update(schema.tasks)
        .set({
          status: "done",
          nextOwner: "none",
          completedAt: now,
          updatedAt: now,
        })
        .where(eq(schema.tasks.id, args.id));
      ctx.invalidateQueries();
      return { ok: true };
    },
  }),

  archiveTask: defineAction({
    description: "归档一项任务（从看板隐藏，数据保留，可通过 include_archived 查回）。",
    request: z.object({ id: z.number().int().positive() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db
        .update(schema.tasks)
        .set({ archived: 1, updatedAt: new Date() })
        .where(eq(schema.tasks.id, args.id));
      ctx.invalidateQueries();
      return { ok: true };
    },
  }),

  deleteTask: defineAction({
    description:
      "彻底删除一项任务，并一并删除它的全部检查点与进展记录（不可恢复）。",
    request: z.object({ id: z.number().int().positive() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db.batch([
        db
          .delete(schema.taskSteps)
          .where(eq(schema.taskSteps.taskId, args.id)),
        db
          .delete(schema.taskUpdates)
          .where(eq(schema.taskUpdates.taskId, args.id)),
        db.delete(schema.tasks).where(eq(schema.tasks.id, args.id)),
      ]);
      ctx.invalidateQueries();
      return { ok: true };
    },
  }),

  seedInitialTasks: defineAction({
    description:
      "一次性种入用户在建看板时给定的 5 项初始任务（状态以 2026-12-03 16:33 CST 为准）；看板已有任务时不做任何事。",
    request: z.object({}),
    response: z.object({ seeded: z.number() }),
    async handler(ctx) {
      const db = ctx.db<typeof schema>();
      const existing = await db
        .select({ id: schema.tasks.id })
        .from(schema.tasks)
        .limit(1);
      if (existing.length > 0) return { seeded: 0 };

      // 状态快照时间：2026-12-03 16:33 CST (UTC+8)
      const t0 = new Date("2026-12-03T16:33:00+08:00");

      type Seed = {
        title: string;
        summary: string;
        status: schema.TaskStatus;
        nextOwner: schema.NextOwner;
        progressNote: string;
        steps: { label: string; done: boolean }[];
        updateText: string;
        updateAt: Date;
        completedAt: Date | null;
      };

      const seeds: Seed[] = [
        {
          title: "AI 视频工作流 · 流水线重构",
          summary:
            "按四步流水线（提示词→素材→生成→历史）重构视频空间，数据与成片保留，交付后通知用户验收",
          status: "in_progress",
          nextOwner: "assistant",
          progressNote: "按重构阶段计：方案已确认，施工进行中，尚未进入自测",
          steps: [],
          updateText: "重构施工中：四步流水线骨架搭建中，旧数据与成片保留迁移。",
          updateAt: t0,
          completedAt: null,
        },
        {
          title: "连接你的电脑（Tailscale）",
          summary:
            "助手已发起加入，用户回寝室在笔记本装好 Tailscale 后打开批准链接批准 muse 设备，助手再验状态",
          status: "waiting_user",
          nextOwner: "user",
          progressNote: "按连接步骤计：已完成 1 / 4 步",
          steps: [
            { label: "助手发起加入，给出批准链接", done: true },
            { label: "在笔记本上安装 Tailscale", done: false },
            { label: "打开批准链接，批准 muse 设备", done: false },
            { label: "助手验证连接状态", done: false },
          ],
          updateText: "批准链接已发出，等用户回寝室装好 Tailscale 后批准 muse 设备。",
          updateAt: t0,
          completedAt: null,
        },
        {
          title: "马原答辩视频 · 拼接＋烧字幕",
          summary:
            "小组正在拍摄，8 段素材发来后助手按页序拼接并烧录字幕，配《小组分工表》一起交付",
          status: "waiting_external",
          nextOwner: "user",
          progressNote: "按素材段数计：已收到 0 / 8 段",
          steps: [
            { label: "收齐 8 段拍摄素材", done: false },
            { label: "按页序拼接 8 段素材", done: false },
            { label: "烧录字幕", done: false },
            { label: "配《小组分工表》一起交付", done: false },
          ],
          updateText: "小组拍摄中，素材尚未发来；收到后即按页序拼接并烧字幕。",
          updateAt: t0,
          completedAt: null,
        },
        {
          title: "视频空间 · 播放/下载修复＋镜头传图",
          summary:
            "成片区播放、iOS 保存、镜头参考图三项已修，请用户在成片区点开《珊瑚橙·影棚独舞》试播、试存、试传图验收",
          status: "pending_review",
          nextOwner: "user",
          progressNote: "按验收项计：修复 3 / 3 已完成，等用户实机验收",
          steps: [
            { label: "成片区播放修复", done: true },
            { label: "iOS 保存（下载）修复", done: true },
            { label: "镜头参考图上传", done: true },
          ],
          updateText:
            "三项修复已交付：播放器改直连原生播放、iOS 保存走系统分享存相册、镜头可传参考图走图生视频；等用户在手机上验收。",
          updateAt: t0,
          completedAt: null,
        },
        {
          title: "《实践出真知》PPT · 蓝缎带适配版",
          summary:
            "缎带适配版 PPTX/PDF 已在 PPT 设计工作室交付区（自评 92.1，逐页审查 10/10 通过）",
          status: "done",
          nextOwner: "none",
          progressNote: "逐页审查 10 / 10 项通过",
          steps: [
            { label: "蓝缎带适配制作", done: true },
            { label: "逐页审查 10 项", done: true },
            { label: "PPTX / PDF 交付到工作室交付区", done: true },
          ],
          updateText: "已交付：PPTX 与 PDF 均在 PPT 设计工作室交付区，自评 92.1。",
          updateAt: t0,
          completedAt: t0,
        },
      ];

      let seeded = 0;
      for (const [i, s] of seeds.entries()) {
        const inserted = await db
          .insert(schema.tasks)
          .values({
            title: s.title,
            summary: s.summary,
            status: s.status,
            nextOwner: s.nextOwner,
            progressMode: "steps",
            progressNote: s.progressNote,
            sortOrder: i + 1,
            completedAt: s.completedAt,
            createdAt: t0,
            updatedAt: t0,
          })
          .returning({ id: schema.tasks.id });
        const task = inserted[0];
        if (!task) continue;
        const statements: BatchItem<"sqlite">[] = s.steps.map((step, j) =>
          db.insert(schema.taskSteps).values({
            taskId: task.id,
            label: step.label,
            done: step.done ? 1 : 0,
            sortOrder: j,
          }),
        );
        statements.push(
          db.insert(schema.taskUpdates).values({
            taskId: task.id,
            text: s.updateText,
            createdAt: s.updateAt,
          }),
        );
        const [first, ...rest] = statements;
        if (first) await db.batch([first, ...rest]);
        seeded += 1;
      }
      ctx.invalidateQueries();
      return { seeded };
    },
  }),
} satisfies ActionsModule;
