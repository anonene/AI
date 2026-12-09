// Actions for the 工程软件工作台 (engineering software workbench).
//
// The tool catalog (FreeCAD / OmniCAD / SolidWorks / AutoCAD / drawio-mcp /
// arxiv-mcp-server / watch list) is static reference content rendered by the
// client from verified facts. What lives in the database is the user's task
// log (models built and drawings produced with those tools) and the
// generation-desk submissions (brief + uploaded reference file + target tool
// + expected format + status), which the user's agent reads from the main
// chat and works through.
//
// Agent workflow for a submission: listRequests (brief + progress timeline)
// → getAttachmentInfo + getAttachmentChunk to recover the uploaded file's
// bytes (ctx.blobs has no byte-read; attachments are mirrored into
// attachment_chunks at submit time) → appendProgress per stage as work
// proceeds (pass status to move 待处理 → 进行中 → 已完成 in the same call).
// The desk page polls listRequests every 3s, so the user watches the
// timeline advance live.
//
// Finished outputs: addDeliverable attaches the result file (STEP / STL /
// DXF / DWG / PDF …) to the submission — inline for small files, or via
// uploadChunk slices + a chunked descriptor for large ones (same 200MB
// cap). listRequests returns each deliverable with a download URL, and
// the desk page renders a prominent download button per file.
//
// Dimension checklist gate: after reading a drawing, the agent calls
// setDimensionChecklist with every annotation on it （标注原文 / 解读 /
// 建模处理方式）. The checklist starts 待确认； the user confirms or
// rejects items one by one (reviewDimensionItem) or the whole list at
// once (reviewDimensionChecklist, rejection takes an opinion). Only when
// every item is confirmed does the checklist turn 已确认 — the gate that
// lets modeling start. getDimensionChecklist is the agent's read-back of
// the verdicts and rejection opinions; listRequests embeds the checklist
// too, and every confirm/reject transition lands in the progress
// timeline.

import {
defineAction,
z,
type ActionsModule,
type Ctx,
} from "@hatch/space-sdk";
import { and, asc, desc, eq } from "drizzle-orm";
import * as schema from "./schema";

/** Max size of one uploaded reference file: 200MB. Files travel in 4MB
 *  base64 chunks (see uploadChunk), so no single action call carries more
 *  than ~5.6MB and the gateway body limit is never the binding constraint. */
const MAX_FILE_BYTES = 200 * 1024 * 1024;
const MAX_CHUNKS = 64;
/** Slice size for the agent-readable attachment mirror (matches the
 *  client's upload slice size). */
const CHUNK_BYTES = 4 * 1024 * 1024;

const TOOL_ENUM = [
  "FreeCAD",
  "OmniCAD",
  "SolidWorks",
  "AutoCAD",
  "drawio-mcp",
  "arxiv-mcp-server",
  "其他",
] as const;

const KIND_ENUM = [
  "三维建模",
  "二维工程图",
  "图纸发布",
  "图表绘制",
  "文献检索",
  "其他",
] as const;

const taskShape = z.object({
  id: z.number(),
  title: z.string(),
  tool: z.enum(TOOL_ENUM),
  kind: z.enum(KIND_ENUM),
  date: z.string(),
  note: z.string(),
  created_at: z.string(),
});

const REQUEST_TOOL_ENUM = ["FreeCAD", "OmniCAD", "SolidWorks"] as const;
const FORMAT_ENUM = ["STEP", "STL", "DXF", "DWG", "PDF"] as const;
const STATUS_ENUM = ["待处理", "进行中", "已完成"] as const;

const progressShape = z.object({
  id: z.number(),
  stage: z.string(),
  note: z.string(),
  created_at: z.string(),
});

const deliverableShape = z.object({
  id: z.number(),
  filename: z.string(),
  mime: z.string(),
  size_bytes: z.number(),
  url: z.string().nullable(),
  created_at: z.string(),
});

const CHECKLIST_STATUS_ENUM = ["待确认", "已确认", "已打回"] as const;
const ITEM_VERDICT_ENUM = ["待定", "已确认", "已打回"] as const;

const dimensionItemShape = z.object({
  id: z.number(),
  position: z.number(),
  label: z.string(),
  interpretation: z.string(),
  handling: z.string(),
  verdict: z.enum(ITEM_VERDICT_ENUM),
  feedback: z.string(),
  created_at: z.string(),
});

const checklistShape = z.object({
  id: z.number(),
  status: z.enum(CHECKLIST_STATUS_ENUM),
  note: z.string(),
  feedback: z.string(),
  created_at: z.string(),
  updated_at: z.string(),
  items: z.array(dimensionItemShape),
});

const requestShape = z.object({
  id: z.number(),
  brief: z.string(),
  tool: z.enum(REQUEST_TOOL_ENUM),
  format: z.enum(FORMAT_ENUM),
  status: z.enum(STATUS_ENUM),
  attachment_name: z.string(),
  attachment_mime: z.string(),
  has_attachment: z.boolean(),
  attachment_url: z.string().nullable(),
  created_at: z.string(),
  updated_at: z.string(),
  progress: z.array(progressShape),
  deliverables: z.array(deliverableShape),
  checklist: checklistShape.nullable(),
});

type RequestRow = typeof schema.requests.$inferSelect;
type ProgressRow = typeof schema.requestProgress.$inferSelect;

function toProgress(row: ProgressRow) {
  return {
    id: row.id,
    stage: row.stage,
    note: row.note,
    created_at: row.createdAt.toISOString(),
  };
}

async function loadProgress(
  ctx: Ctx,
  requestId: number,
): Promise<ProgressRow[]> {
  const db = ctx.db<typeof schema>();
  return await db
    .select()
    .from(schema.requestProgress)
    .where(eq(schema.requestProgress.requestId, requestId))
    .orderBy(asc(schema.requestProgress.id));
}

type DeliverableRow = typeof schema.requestDeliverables.$inferSelect;

async function loadDeliverables(
  ctx: Ctx,
  requestId: number,
): Promise<DeliverableRow[]> {
  const db = ctx.db<typeof schema>();
  return await db
    .select()
    .from(schema.requestDeliverables)
    .where(eq(schema.requestDeliverables.requestId, requestId))
    .orderBy(asc(schema.requestDeliverables.id));
}

async function toDeliverable(ctx: Ctx, row: DeliverableRow) {
  return {
    id: row.id,
    filename: row.filename,
    mime: row.mime,
    size_bytes: row.sizeBytes,
    url: await ctx.blobs.getUrl(row.blobKey),
    created_at: row.createdAt.toISOString(),
  };
}

type ChecklistRow = typeof schema.dimensionChecklists.$inferSelect;
type DimensionItemRow = typeof schema.dimensionItems.$inferSelect;

function toDimensionItem(row: DimensionItemRow) {
  return {
    id: row.id,
    position: row.position,
    label: row.label,
    interpretation: row.interpretation,
    handling: row.handling,
    verdict: row.verdict,
    feedback: row.feedback,
    created_at: row.createdAt.toISOString(),
  };
}

/** The newest checklist for a request, with its items in reading order,
 *  or null when the agent has not listed dimensions yet. */
async function loadChecklist(ctx: Ctx, requestId: number) {
  const db = ctx.db<typeof schema>();
  const rows = await db
    .select()
    .from(schema.dimensionChecklists)
    .where(eq(schema.dimensionChecklists.requestId, requestId))
    .orderBy(desc(schema.dimensionChecklists.id))
    .limit(1);
  const row: ChecklistRow | undefined = rows[0];
  if (!row) return null;
  const items = await db
    .select()
    .from(schema.dimensionItems)
    .where(eq(schema.dimensionItems.checklistId, row.id))
    .orderBy(asc(schema.dimensionItems.position), asc(schema.dimensionItems.id));
  return {
    id: row.id,
    status: row.status,
    note: row.note,
    feedback: row.feedback,
    created_at: row.createdAt.toISOString(),
    updated_at: row.updatedAt.toISOString(),
    items: items.map(toDimensionItem),
  };
}

/** Recomputes a checklist's status from its item verdicts: 已打回 as
 *  soon as anything is rejected, 已确认 only when every item is
 *  confirmed, otherwise 待确认. On a transition, updates the row and
 *  appends the matching progress entry so the desk timeline shows the
 *  gate opening or bouncing back. Returns the resulting status. */
async function syncChecklistStatus(
  ctx: Ctx,
  checklist: ChecklistRow,
  transitionNote: string,
): Promise<(typeof CHECKLIST_STATUS_ENUM)[number]> {
  const db = ctx.db<typeof schema>();
  const items = await db
    .select()
    .from(schema.dimensionItems)
    .where(eq(schema.dimensionItems.checklistId, checklist.id));
  const next: (typeof CHECKLIST_STATUS_ENUM)[number] =
    items.length > 0 && items.every((i) => i.verdict === "已确认")
      ? "已确认"
      : items.some((i) => i.verdict === "已打回")
        ? "已打回"
        : "待确认";
  if (next !== checklist.status) {
    await db
      .update(schema.dimensionChecklists)
      .set({ status: next, updatedAt: new Date() })
      .where(eq(schema.dimensionChecklists.id, checklist.id));
    if (next === "已确认") {
      await db.insert(schema.requestProgress).values({
        requestId: checklist.requestId,
        stage: "尺寸清单已确认",
        note: transitionNote || "尺寸清单全部条目已确认，可以按清单开工建模",
      });
    } else if (next === "已打回") {
      await db.insert(schema.requestProgress).values({
        requestId: checklist.requestId,
        stage: "尺寸清单被打回",
        note: transitionNote || "有尺寸条目被打回，先按意见改清单，重新确认后再开工",
      });
    }
  }
  return next;
}

async function toRequest(ctx: Ctx, row: RequestRow) {
  const progress = await loadProgress(ctx, row.id);
  const deliverableRows = await loadDeliverables(ctx, row.id);
  const deliverables = [];
  for (const d of deliverableRows) deliverables.push(await toDeliverable(ctx, d));
  const checklist = await loadChecklist(ctx, row.id);
  const last = progress[progress.length - 1];
  return {
    id: row.id,
    brief: row.brief,
    tool: row.tool,
    format: row.format,
    status: row.status,
    attachment_name: row.attachmentName,
    attachment_mime: row.attachmentMime,
    has_attachment: row.attachmentKey != null,
    attachment_url: row.attachmentKey
      ? await ctx.blobs.getUrl(row.attachmentKey)
      : null,
    created_at: row.createdAt.toISOString(),
    updated_at: (last ? last.createdAt : row.createdAt).toISOString(),
    progress: progress.map(toProgress),
    deliverables,
    checklist,
  };
}

type TaskRow = typeof schema.tasks.$inferSelect;

function toTask(row: TaskRow) {
  return {
    id: row.id,
    title: row.title,
    tool: row.tool,
    kind: row.kind,
    date: row.date,
    note: row.note,
    created_at: row.createdAt.toISOString(),
  };
}

const okResponse = z.object({ ok: z.literal(true) });

export const Actions = {
  listTasks: defineAction({
    description: "Lists the engineering task log, newest first.",
    request: z.object({
      limit: z.number().int().positive().max(200).default(200),
    }),
    response: z.object({ tasks: z.array(taskShape) }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.tasks)
        .orderBy(desc(schema.tasks.id))
        .limit(args.limit);
      return { tasks: rows.map(toTask) };
    },
  }),

  addTask: defineAction({
    description: "Adds one record to the engineering task log.",
    request: z.object({
      title: z.string().trim().min(1, "请填写任务名称").max(120),
      tool: z.enum(TOOL_ENUM),
      kind: z.enum(KIND_ENUM),
      date: z
        .string()
        .regex(/^\d{4}-\d{2}-\d{2}$/, "日期格式应为 YYYY-MM-DD"),
      note: z.string().trim().max(500).default(""),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const result = await db
        .insert(schema.tasks)
        .values({
          title: args.title,
          tool: args.tool,
          kind: args.kind,
          date: args.date,
          note: args.note,
        })
        .returning({ id: schema.tasks.id });
      const inserted = result[0];
      if (!inserted) throw new Error("addTask: insert returned no rows");
      ctx.invalidateQueries();
      return { id: inserted.id };
    },
  }),

  updateTask: defineAction({
    description: "Edits one record in the engineering task log.",
    request: z.object({
      id: z.number().int().positive(),
      title: z.string().trim().min(1, "请填写任务名称").max(120),
      tool: z.enum(TOOL_ENUM),
      kind: z.enum(KIND_ENUM),
      date: z
        .string()
        .regex(/^\d{4}-\d{2}-\d{2}$/, "日期格式应为 YYYY-MM-DD"),
      note: z.string().trim().max(500).default(""),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db
        .update(schema.tasks)
        .set({
          title: args.title,
          tool: args.tool,
          kind: args.kind,
          date: args.date,
          note: args.note,
        })
        .where(eq(schema.tasks.id, args.id));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  deleteTask: defineAction({
    description: "Deletes one record from the engineering task log.",
    request: z.object({ id: z.number().int().positive() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      await db.delete(schema.tasks).where(eq(schema.tasks.id, args.id));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  uploadChunk: defineAction({
    description:
      "Stores one 4MB slice of a large reference file being uploaded to the generation desk; submitRequest with the matching uploadId reassembles the slices into the final file (up to 200MB total).",
    request: z.object({
      uploadId: z
        .string()
        .regex(/^[a-zA-Z0-9-]{8,80}$/, "uploadId 格式不对"),
      chunkIndex: z.number().int().min(0).max(MAX_CHUNKS - 1),
      totalChunks: z.number().int().min(1).max(MAX_CHUNKS),
      // 4MB of raw bytes is 5,592,408 base64 chars; headroom included.
      dataBase64: z.string().min(1).max(8_388_608),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      if (args.chunkIndex >= args.totalChunks)
        throw new Error("分片序号超出总数");
      const db = ctx.db<typeof schema>();
      // Re-sending the same slice (retry) replaces the earlier copy of
      // that slice only.
      await db
        .delete(schema.uploadChunks)
        .where(
          and(
            eq(schema.uploadChunks.uploadId, args.uploadId),
            eq(schema.uploadChunks.chunkIndex, args.chunkIndex),
          ),
        );
      await db.insert(schema.uploadChunks).values({
        uploadId: args.uploadId,
        chunkIndex: args.chunkIndex,
        dataBase64: args.dataBase64,
      });
      return { ok: true as const };
    },
  }),

  submitRequest: defineAction({
    description:
      "Submits one generation-desk request: a written brief, target tool, expected output format, and an optional uploaded reference file (photo, screenshot, DXF, STEP…) whose bytes are stored in blob storage. The file arrives either inline (small files) or as previously uploaded chunks via uploadChunk (up to 200MB). Creates a 待处理 record the user's agent picks up from the main chat.",
    request: z.object({
      brief: z.string().trim().min(1, "请先写下要做什么").max(1000),
      tool: z.enum(REQUEST_TOOL_ENUM),
      format: z.enum(FORMAT_ENUM),
      file: z
        .object({
          dataBase64: z.string().min(1),
          mimeType: z.string().max(120),
          filename: z.string().trim().min(1).max(200),
        })
        .optional(),
      chunked: z
        .object({
          uploadId: z
            .string()
            .regex(/^[a-zA-Z0-9-]{8,80}$/, "uploadId 格式不对"),
          totalChunks: z.number().int().min(1).max(MAX_CHUNKS),
          filename: z.string().trim().min(1).max(200),
          mimeType: z.string().max(120),
          totalBytes: z.number().int().positive().max(MAX_FILE_BYTES),
        })
        .optional(),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      let attachmentKey: string | null = null;
      let attachmentName = "";
      let attachmentMime = "";
      // Kept so the bytes can also be mirrored into attachment_chunks,
      // the store the agent reads back through getAttachmentChunk
      // (ctx.blobs itself has no byte-read API).
      let attachmentBytes: Buffer | null = null;
      if (args.file && args.chunked)
        throw new Error("file 与 chunked 只能传一种");
      if (args.chunked) {
        const { uploadId, totalChunks, filename, mimeType, totalBytes } =
          args.chunked;
        const rows = await db
          .select()
          .from(schema.uploadChunks)
          .where(eq(schema.uploadChunks.uploadId, uploadId))
          .orderBy(asc(schema.uploadChunks.chunkIndex));
        if (rows.length !== totalChunks)
          throw new Error(
            `分片不完整：应有 ${totalChunks} 片，收到 ${rows.length} 片，请重新上传`,
          );
        const parts: Buffer[] = [];
        let assembled = 0;
        for (let i = 0; i < rows.length; i++) {
          const row = rows[i];
          if (!row || row.chunkIndex !== i)
            throw new Error(`分片序号不连续（缺第 ${i} 片），请重新上传`);
          const buf = Buffer.from(row.dataBase64, "base64");
          parts.push(buf);
          assembled += buf.length;
        }
        if (assembled !== totalBytes)
          throw new Error(
            `拼装大小对不上：期望 ${totalBytes} 字节，实际 ${assembled} 字节`,
          );
        const bytes = Buffer.concat(parts, assembled);
        attachmentBytes = bytes;
        attachmentKey = `requests/${Date.now()}-${Math.random()
          .toString(36)
          .slice(2, 10)}`;
        attachmentName = filename;
        attachmentMime = mimeType || "application/octet-stream";
        await ctx.blobs.put(attachmentKey, bytes, {
          contentType: attachmentMime,
        });
        await db
          .delete(schema.uploadChunks)
          .where(eq(schema.uploadChunks.uploadId, uploadId));
      } else if (args.file) {
        const bytes = Buffer.from(args.file.dataBase64, "base64");
        if (bytes.length === 0) throw new Error("上传的文件是空的");
        if (bytes.length > MAX_FILE_BYTES)
          throw new Error("文件超过 200MB 上限");
        attachmentBytes = bytes;
        attachmentKey = `requests/${Date.now()}-${Math.random()
          .toString(36)
          .slice(2, 10)}`;
        attachmentName = args.file.filename;
        attachmentMime = args.file.mimeType || "application/octet-stream";
        await ctx.blobs.put(attachmentKey, bytes, {
          contentType: attachmentMime,
        });
      }
      const result = await db
        .insert(schema.requests)
        .values({
          brief: args.brief,
          tool: args.tool,
          format: args.format,
          status: "待处理",
          attachmentKey,
          attachmentName,
          attachmentMime,
        })
        .returning({ id: schema.requests.id });
      const inserted = result[0];
      if (!inserted) throw new Error("submitRequest: insert returned no rows");
      // Mirror the attachment bytes into the agent-readable chunk store,
      // in the same 4MB slices the upload used.
      if (attachmentBytes) {
        const totalChunks = Math.max(
          1,
          Math.ceil(attachmentBytes.length / CHUNK_BYTES),
        );
        for (let i = 0; i < totalChunks; i++) {
          const slice = attachmentBytes.subarray(
            i * CHUNK_BYTES,
            (i + 1) * CHUNK_BYTES,
          );
          await db.insert(schema.attachmentChunks).values({
            requestId: inserted.id,
            chunkIndex: i,
            dataBase64: slice.toString("base64"),
          });
        }
      }
      // First timeline entry: the desk shows progress from the moment the
      // request lands, before the agent has even picked it up.
      await db.insert(schema.requestProgress).values({
        requestId: inserted.id,
        stage: "已接收",
        note: attachmentName
          ? `需求已提交，附件「${attachmentName}」已存好，等待主对话处理`
          : "需求已提交，等待主对话处理",
      });
      ctx.invalidateQueries();
      return { id: inserted.id };
    },
  }),

  listRequests: defineAction({
    description:
      "Lists generation-desk submissions, newest first, each with its progress timeline (oldest first), last-update time, a URL for its uploaded reference file when one was attached, its finished deliverables (filename, size, download URL), and its dimension checklist when one exists (status, per-item verdicts and rejection opinions — the pre-modeling confirmation gate). To read the attachment bytes themselves use getAttachmentInfo / getAttachmentChunk — the URL is a page-relative path the agent cannot fetch.",
    request: z.object({
      limit: z.number().int().positive().max(100).default(100),
    }),
    response: z.object({ requests: z.array(requestShape) }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requests)
        .orderBy(desc(schema.requests.id))
        .limit(args.limit);
      const requests = [];
      for (const row of rows) requests.push(await toRequest(ctx, row));
      return { requests };
    },
  }),

  updateRequestStatus: defineAction({
    description:
      "Moves one generation-desk submission between 待处理 / 进行中 / 已完成 and appends a matching entry to its progress timeline, so status and log stay in sync.",
    request: z.object({
      id: z.number().int().positive(),
      status: z.enum(STATUS_ENUM),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requests)
        .where(eq(schema.requests.id, args.id))
        .limit(1);
      const row = rows[0];
      if (!row) throw new Error(`提交 #${args.id} 不存在`);
      if (row.status !== args.status) {
        await db
          .update(schema.requests)
          .set({ status: args.status })
          .where(eq(schema.requests.id, args.id));
        await db.insert(schema.requestProgress).values({
          requestId: args.id,
          stage: args.status,
          note: `状态更新为「${args.status}」`,
        });
      }
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  appendProgress: defineAction({
    description:
      "Appends one stage entry to a generation-desk submission's progress timeline (e.g. 读图确认尺寸 / 建模中 / 校验）, optionally moving its status in the same call. The desk page polls every few seconds, so the user sees the new entry without refreshing.",
    request: z.object({
      requestId: z.number().int().positive(),
      stage: z.string().trim().min(1, "请填写阶段名称").max(40),
      note: z.string().trim().max(500).default(""),
      status: z.enum(STATUS_ENUM).optional(),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requests)
        .where(eq(schema.requests.id, args.requestId))
        .limit(1);
      const row = rows[0];
      if (!row) throw new Error(`提交 #${args.requestId} 不存在`);
      const result = await db
        .insert(schema.requestProgress)
        .values({
          requestId: args.requestId,
          stage: args.stage,
          note: args.note,
        })
        .returning({ id: schema.requestProgress.id });
      const inserted = result[0];
      if (!inserted) throw new Error("appendProgress: insert returned no rows");
      if (args.status && args.status !== row.status) {
        await db
          .update(schema.requests)
          .set({ status: args.status })
          .where(eq(schema.requests.id, args.requestId));
      }
      ctx.invalidateQueries();
      return { id: inserted.id };
    },
  }),

  setDimensionChecklist: defineAction({
    description:
      "Writes (or replaces) the dimension checklist for one generation-desk submission: every annotation read from the drawing as an item with its original wording, the agent's interpretation, and how the model will honor it — including chamfers, fillets, threads, eccentricity and angles, nothing skipped. The checklist starts 待确认 and the submission shows 待确认尺寸 on the desk; the user must confirm it before modeling starts. Appends a 尺寸清单待确认 progress entry.",
    request: z.object({
      requestId: z.number().int().positive(),
      note: z.string().trim().max(500).default(""),
      items: z
        .array(
          z.object({
            label: z.string().trim().min(1, "请填写标注原文").max(200),
            interpretation: z.string().trim().max(500).default(""),
            handling: z.string().trim().max(500).default(""),
          }),
        )
        .min(1, "清单至少要有一条尺寸")
        .max(80),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requests)
        .where(eq(schema.requests.id, args.requestId))
        .limit(1);
      const request = rows[0];
      if (!request) throw new Error(`提交 #${args.requestId} 不存在`);
      // Replacing the list retires the previous checklist and its items:
      // the desk always shows exactly one current checklist per request.
      await db
        .delete(schema.dimensionItems)
        .where(eq(schema.dimensionItems.requestId, args.requestId));
      await db
        .delete(schema.dimensionChecklists)
        .where(eq(schema.dimensionChecklists.requestId, args.requestId));
      const result = await db
        .insert(schema.dimensionChecklists)
        .values({
          requestId: args.requestId,
          status: "待确认",
          note: args.note,
          feedback: "",
        })
        .returning({ id: schema.dimensionChecklists.id });
      const inserted = result[0];
      if (!inserted)
        throw new Error("setDimensionChecklist: insert returned no rows");
      for (let i = 0; i < args.items.length; i++) {
        const item = args.items[i];
        if (!item) continue;
        await db.insert(schema.dimensionItems).values({
          checklistId: inserted.id,
          requestId: args.requestId,
          position: i,
          label: item.label,
          interpretation: item.interpretation,
          handling: item.handling,
          verdict: "待定",
          feedback: "",
        });
      }
      await db.insert(schema.requestProgress).values({
        requestId: args.requestId,
        stage: "尺寸清单待确认",
        note: `已列出 ${args.items.length} 条尺寸标注（含倒角 / 圆角 / 螺纹 / 偏心），等你在生成台逐条确认后才开工`,
      });
      ctx.invalidateQueries();
      return { id: inserted.id };
    },
  }),

  getDimensionChecklist: defineAction({
    description:
      "Reads one submission's dimension checklist back: overall status （待确认 / 已确认 / 已打回）, the user's overall rejection opinion, and every item with its verdict and per-item rejection opinion. The agent checks this before modeling — model only when the status is 已确认； when 已打回， revise the list per the opinions and call setDimensionChecklist again.",
    request: z.object({ requestId: z.number().int().positive() }),
    response: z.object({ checklist: checklistShape.nullable() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requests)
        .where(eq(schema.requests.id, args.requestId))
        .limit(1);
      if (!rows[0]) throw new Error(`提交 #${args.requestId} 不存在`);
      return { checklist: await loadChecklist(ctx, args.requestId) };
    },
  }),

  reviewDimensionItem: defineAction({
    description:
      "Records the user's verdict on one dimension-checklist item: 确认 marks it 已确认， 打回 marks it 已打回 and stores the user's opinion on that item. The checklist status follows automatically — 已确认 only when every item is confirmed, 已打回 as soon as any item is rejected — and transitions are written to the progress timeline.",
    request: z.object({
      itemId: z.number().int().positive(),
      verdict: z.enum(["确认", "打回"]),
      feedback: z.string().trim().max(500).default(""),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const itemRows = await db
        .select()
        .from(schema.dimensionItems)
        .where(eq(schema.dimensionItems.id, args.itemId))
        .limit(1);
      const item = itemRows[0];
      if (!item) throw new Error(`尺寸条目 #${args.itemId} 不存在`);
      if (args.verdict === "打回" && !args.feedback)
        throw new Error("打回这一条时请写一句意见：哪里读错了");
      const checklistRows = await db
        .select()
        .from(schema.dimensionChecklists)
        .where(eq(schema.dimensionChecklists.id, item.checklistId))
        .limit(1);
      const checklist = checklistRows[0];
      if (!checklist) throw new Error("这条尺寸所属的清单不存在");
      await db
        .update(schema.dimensionItems)
        .set({
          verdict: args.verdict === "确认" ? "已确认" : "已打回",
          feedback: args.verdict === "打回" ? args.feedback : "",
        })
        .where(eq(schema.dimensionItems.id, args.itemId));
      const note =
        args.verdict === "打回"
          ? `「${item.label}」被打回：${args.feedback}`
          : "";
      await syncChecklistStatus(ctx, checklist, note);
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  reviewDimensionChecklist: defineAction({
    description:
      "Records the user's verdict on a whole dimension checklist at once: 确认 confirms every item; 打回 rejects every item and stores the user's overall opinion on the checklist. Appends the matching 尺寸清单已确认 / 尺寸清单被打回 entry to the progress timeline.",
    request: z.object({
      requestId: z.number().int().positive(),
      verdict: z.enum(["确认", "打回"]),
      feedback: z.string().trim().max(500).default(""),
    }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const checklistRows = await db
        .select()
        .from(schema.dimensionChecklists)
        .where(eq(schema.dimensionChecklists.requestId, args.requestId))
        .orderBy(desc(schema.dimensionChecklists.id))
        .limit(1);
      const checklist = checklistRows[0];
      if (!checklist)
        throw new Error(`提交 #${args.requestId} 还没有尺寸清单`);
      if (args.verdict === "打回" && !args.feedback)
        throw new Error("整体打回时请写一句意见：清单哪里不对");
      const itemVerdict = args.verdict === "确认" ? "已确认" : "已打回";
      await db
        .update(schema.dimensionItems)
        .set({ verdict: itemVerdict })
        .where(eq(schema.dimensionItems.checklistId, checklist.id));
      const next = args.verdict === "确认" ? "已确认" : "已打回";
      await db
        .update(schema.dimensionChecklists)
        .set({
          status: next,
          feedback: args.verdict === "打回" ? args.feedback : "",
          updatedAt: new Date(),
        })
        .where(eq(schema.dimensionChecklists.id, checklist.id));
      await db.insert(schema.requestProgress).values({
        requestId: args.requestId,
        stage: next === "已确认" ? "尺寸清单已确认" : "尺寸清单被打回",
        note:
          next === "已确认"
            ? "尺寸清单整体确认通过，可以按清单开工建模"
            : `尺寸清单被整体打回：${args.feedback}`,
      });
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  getAttachmentInfo: defineAction({
    description:
      "Reports a submission's uploaded reference file: name, MIME type, exact byte size, and how many base64 chunks getAttachmentChunk will return. Call this first, then fetch chunks 0..total_chunks-1 and concatenate their decoded bytes to recover the file.",
    request: z.object({ requestId: z.number().int().positive() }),
    response: z.object({
      has_attachment: z.boolean(),
      filename: z.string(),
      mime: z.string(),
      size_bytes: z.number(),
      total_chunks: z.number(),
      chunk_bytes: z.number(),
    }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requests)
        .where(eq(schema.requests.id, args.requestId))
        .limit(1);
      const row = rows[0];
      if (!row) throw new Error(`提交 #${args.requestId} 不存在`);
      if (!row.attachmentKey) {
        return {
          has_attachment: false,
          filename: "",
          mime: "",
          size_bytes: 0,
          total_chunks: 0,
          chunk_bytes: CHUNK_BYTES,
        };
      }
      const head = await ctx.blobs.head(row.attachmentKey);
      const chunks = await db
        .select({ id: schema.attachmentChunks.id })
        .from(schema.attachmentChunks)
        .where(eq(schema.attachmentChunks.requestId, args.requestId));
      return {
        has_attachment: true,
        filename: row.attachmentName,
        mime: row.attachmentMime,
        size_bytes: head?.sizeBytes ?? 0,
        total_chunks: chunks.length,
        chunk_bytes: CHUNK_BYTES,
      };
    },
  }),

  getAttachmentChunk: defineAction({
    description:
      "Returns one 4MB slice of a submission's uploaded reference file as base64 (chunkIndex from getAttachmentInfo). Decode each chunk and concatenate in index order to recover the exact original file bytes.",
    request: z.object({
      requestId: z.number().int().positive(),
      chunkIndex: z.number().int().min(0).max(MAX_CHUNKS - 1),
    }),
    response: z.object({
      data_base64: z.string(),
      chunk_index: z.number(),
      total_chunks: z.number(),
      filename: z.string(),
      mime: z.string(),
    }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requests)
        .where(eq(schema.requests.id, args.requestId))
        .limit(1);
      const row = rows[0];
      if (!row) throw new Error(`提交 #${args.requestId} 不存在`);
      if (!row.attachmentKey)
        throw new Error(`提交 #${args.requestId} 没有附件`);
      const chunks = await db
        .select()
        .from(schema.attachmentChunks)
        .where(eq(schema.attachmentChunks.requestId, args.requestId))
        .orderBy(asc(schema.attachmentChunks.chunkIndex));
      const chunk = chunks[args.chunkIndex];
      if (!chunk || chunk.chunkIndex !== args.chunkIndex)
        throw new Error(
          `附件分片 ${args.chunkIndex} 不存在（共 ${chunks.length} 片）`,
        );
      return {
        data_base64: chunk.dataBase64,
        chunk_index: chunk.chunkIndex,
        total_chunks: chunks.length,
        filename: row.attachmentName,
        mime: row.attachmentMime,
      };
    },
  }),

  addDeliverable: defineAction({
    description:
      "Attaches one finished output file (STEP / STL / DXF / DWG / PDF …) to a generation-desk submission so the user can download it from the desk page. The file arrives either inline (small files) or as previously uploaded chunks via uploadChunk (same 4MB slices, up to 200MB). Also appends a 成品交付 progress entry and marks the submission 已完成 unless markComplete is false.",
    request: z.object({
      requestId: z.number().int().positive(),
      file: z
        .object({
          dataBase64: z.string().min(1),
          mimeType: z.string().max(120),
          filename: z.string().trim().min(1).max(200),
        })
        .optional(),
      chunked: z
        .object({
          uploadId: z
            .string()
            .regex(/^[a-zA-Z0-9-]{8,80}$/, "uploadId 格式不对"),
          totalChunks: z.number().int().min(1).max(MAX_CHUNKS),
          filename: z.string().trim().min(1).max(200),
          mimeType: z.string().max(120),
          totalBytes: z.number().int().positive().max(MAX_FILE_BYTES),
        })
        .optional(),
      markComplete: z.boolean().default(true),
    }),
    response: z.object({ id: z.number() }),
    async handler(ctx, args) {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requests)
        .where(eq(schema.requests.id, args.requestId))
        .limit(1);
      const request = rows[0];
      if (!request) throw new Error(`提交 #${args.requestId} 不存在`);
      if (args.file && args.chunked)
        throw new Error("file 与 chunked 只能传一种");
      if (!args.file && !args.chunked)
        throw new Error("请提供成品文件（file 或 chunked）");
      let bytes: Buffer;
      let filename: string;
      let mime: string;
      if (args.chunked) {
        const { uploadId, totalChunks, totalBytes } = args.chunked;
        const chunkRows = await db
          .select()
          .from(schema.uploadChunks)
          .where(eq(schema.uploadChunks.uploadId, uploadId))
          .orderBy(asc(schema.uploadChunks.chunkIndex));
        if (chunkRows.length !== totalChunks)
          throw new Error(
            `分片不完整：应有 ${totalChunks} 片，收到 ${chunkRows.length} 片，请重新上传`,
          );
        const parts: Buffer[] = [];
        let assembled = 0;
        for (let i = 0; i < chunkRows.length; i++) {
          const row = chunkRows[i];
          if (!row || row.chunkIndex !== i)
            throw new Error(`分片序号不连续（缺第 ${i} 片），请重新上传`);
          const buf = Buffer.from(row.dataBase64, "base64");
          parts.push(buf);
          assembled += buf.length;
        }
        if (assembled !== totalBytes)
          throw new Error(
            `拼装大小对不上：期望 ${totalBytes} 字节，实际 ${assembled} 字节`,
          );
        bytes = Buffer.concat(parts, assembled);
        filename = args.chunked.filename;
        mime = args.chunked.mimeType || "application/octet-stream";
        await db
          .delete(schema.uploadChunks)
          .where(eq(schema.uploadChunks.uploadId, uploadId));
      } else {
        const file = args.file;
        if (!file) throw new Error("请提供成品文件（file 或 chunked）");
        bytes = Buffer.from(file.dataBase64, "base64");
        if (bytes.length === 0) throw new Error("上传的成品文件是空的");
        if (bytes.length > MAX_FILE_BYTES)
          throw new Error("文件超过 200MB 上限");
        filename = file.filename;
        mime = file.mimeType || "application/octet-stream";
      }
      const blobKey = `deliverables/${args.requestId}/${Date.now()}-${Math.random()
        .toString(36)
        .slice(2, 10)}`;
      await ctx.blobs.put(blobKey, bytes, { contentType: mime });
      const result = await db
        .insert(schema.requestDeliverables)
        .values({
          requestId: args.requestId,
          blobKey,
          filename,
          mime,
          sizeBytes: bytes.length,
        })
        .returning({ id: schema.requestDeliverables.id });
      const inserted = result[0];
      if (!inserted) throw new Error("addDeliverable: insert returned no rows");
      if (args.markComplete && request.status !== "已完成") {
        await db
          .update(schema.requests)
          .set({ status: "已完成" })
          .where(eq(schema.requests.id, args.requestId));
      }
      await db.insert(schema.requestProgress).values({
        requestId: args.requestId,
        stage: "成品交付",
        note: `成品文件「${filename}」已上传（${bytes.length} 字节），可在生成台点下载`,
      });
      ctx.invalidateQueries();
      return { id: inserted.id };
    },
  }),

  deleteDeliverable: defineAction({
    description:
      "Removes one finished output file from a generation-desk submission (deletes its stored bytes too).",
    request: z.object({ id: z.number().int().positive() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requestDeliverables)
        .where(eq(schema.requestDeliverables.id, args.id))
        .limit(1);
      const row = rows[0];
      if (row) {
        await ctx.blobs.delete(row.blobKey);
        await db
          .delete(schema.requestDeliverables)
          .where(eq(schema.requestDeliverables.id, args.id));
      }
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  deleteRequest: defineAction({
    description:
      "Deletes one generation-desk submission, its uploaded reference file, its progress timeline, its stored attachment chunks, its dimension checklist and items, and any finished deliverable files attached to it.",
    request: z.object({ id: z.number().int().positive() }),
    response: okResponse,
    async handler(ctx, args): Promise<z.infer<typeof okResponse>> {
      const db = ctx.db<typeof schema>();
      const rows = await db
        .select()
        .from(schema.requests)
        .where(eq(schema.requests.id, args.id))
        .limit(1);
      const row = rows[0];
      if (row?.attachmentKey) await ctx.blobs.delete(row.attachmentKey);
      const deliverableRows = await loadDeliverables(ctx, args.id);
      for (const d of deliverableRows) await ctx.blobs.delete(d.blobKey);
      await db
        .delete(schema.requestDeliverables)
        .where(eq(schema.requestDeliverables.requestId, args.id));
      await db
        .delete(schema.requestProgress)
        .where(eq(schema.requestProgress.requestId, args.id));
      await db
        .delete(schema.dimensionItems)
        .where(eq(schema.dimensionItems.requestId, args.id));
      await db
        .delete(schema.dimensionChecklists)
        .where(eq(schema.dimensionChecklists.requestId, args.id));
      await db
        .delete(schema.attachmentChunks)
        .where(eq(schema.attachmentChunks.requestId, args.id));
      await db
        .delete(schema.requests)
        .where(eq(schema.requests.id, args.id));
      ctx.invalidateQueries();
      return { ok: true as const };
    },
  }),

  seedVerifiedRecords: defineAction({
    description:
      "Seeds the task log with the three already-verified build records (FreeCAD flange model, OmniCAD flange DXF, SolidWorks bracket part). No-op when the log already has rows.",
    request: z.object({}),
    response: z.object({ seeded: z.number() }),
    async handler(ctx) {
      const db = ctx.db<typeof schema>();
      const existing = await db
        .select({ id: schema.tasks.id })
        .from(schema.tasks)
        .limit(1);
      if (existing.length > 0) return { seeded: 0 };
      const seedRows = [
        {
          title: "法兰三维建模（外径 100 / 内径 40 / 6×M8 孔）",
          tool: "FreeCAD" as const,
          kind: "三维建模" as const,
          date: "2026-12-07",
          note: "脚本建模验证通过，已导出 STEP 文件。",
        },
        {
          title: "法兰二维工程图",
          tool: "OmniCAD" as const,
          kind: "二维工程图" as const,
          date: "2026-12-08",
          note: "配方生成 67 个图元，导出可编辑 DXF（44KB），尺寸/图层自检通过。",
        },
        {
          title: "支座零件建模",
          tool: "SolidWorks" as const,
          kind: "三维建模" as const,
          date: "2026-12-05",
          note: "在笔记本上经 COM 接口远程驱动建模完成。",
        },
      ];
      for (const row of seedRows) {
        await db.insert(schema.tasks).values(row);
      }
      ctx.invalidateQueries();
      return { seeded: seedRows.length };
    },
  }),
} satisfies ActionsModule;
