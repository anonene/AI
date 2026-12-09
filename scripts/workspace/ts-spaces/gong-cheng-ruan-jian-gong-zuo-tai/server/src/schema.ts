// Drizzle schema for this space.
//
// Tables:
//   tasks — user-owned engineering task records (models built, drawings
//   produced) logged in the workbench. The tool catalog itself is static
//   reference content rendered by the client and is not stored here.
//   requests — generation-desk submissions from the user: a written brief,
//   an optional uploaded reference file (photo / screenshot / DXF / STEP …)
//   whose bytes live in ctx.blobs (only the blob key is stored here), the
//   target tool, the expected output format, and a processing status the
//   user's agent works through （待处理 → 进行中 → 已完成）.
//   upload_chunks — transient slices of a large reference file. The client
//   uploads a file in 4MB base64 chunks (one action call each, small enough
//   for the platform gateway); submitRequest reassembles them into a single
//   blob, then deletes the chunk rows. ctx.blobs has no byte-read API, which
//   is why the slices transit through this table instead of blob storage.
//   request_progress — append-only progress log for one request: the agent
//   appends a stage line （已接收 / 读图确认尺寸 / 建模中 / 校验 / 完成 …) as
//   work proceeds, and the desk page polls and renders it as a live
//   timeline. Status changes through updateRequestStatus also land here so
//   the timeline and the status never disagree.
//   request_deliverables — finished output files attached to a request
//   by the agent when the work is done (STEP / STL / DXF / DWG / PDF …).
//   Bytes live in ctx.blobs under the stored key; listRequests returns a
//   download URL per file and the desk page renders download buttons.
//   attachment_chunks — a persistent, agent-readable mirror of each
//   request's attachment bytes, stored as 4MB base64 slices at submit
//   time. ctx.blobs can serve the file to the page but exposes no
//   byte-read to actions, so the main-chat agent fetches the attachment
//   through getAttachmentInfo / getAttachmentChunk instead. The blob copy
//   remains the one the page displays.
//   dimension_checklists / dimension_items — the pre-modeling dimension
//   checklist gate. After reading a drawing, the agent writes one
//   checklist per request: every annotation on the drawing as an item
//   （标注原文 / agent 解读 / 建模处理方式）. The user confirms or rejects
//   items (or the whole list, with an opinion) on the desk page; only a
//   fully confirmed checklist lets modeling start. Checklist status is
//   derived from item verdicts and mirrored onto the checklist row, and
//   every confirm/reject transition is also written to request_progress
//   so the timeline tells the whole story.

import { integer, sqliteTable, text } from "drizzle-orm/sqlite-core";

export const tasks = sqliteTable("tasks", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  title: text("title").notNull(),
  tool: text("tool", {
    enum: [
      "FreeCAD",
      "OmniCAD",
      "SolidWorks",
      "AutoCAD",
      "drawio-mcp",
      "arxiv-mcp-server",
      "其他",
    ],
  }).notNull(),
  kind: text("kind", {
    enum: ["三维建模", "二维工程图", "图纸发布", "图表绘制", "文献检索", "其他"],
  }).notNull(),
  // User-entered calendar date, YYYY-MM-DD, rendered as-is.
  date: text("date").notNull(),
  note: text("note").notNull().default(""),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const requestProgress = sqliteTable("request_progress", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  requestId: integer("request_id").notNull(),
  // Short stage label, e.g. 已接收 / 读图确认尺寸 / 建模中 / 校验 / 已完成.
  stage: text("stage").notNull(),
  // Optional longer detail line shown under the stage.
  note: text("note").notNull().default(""),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const attachmentChunks = sqliteTable("attachment_chunks", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  requestId: integer("request_id").notNull(),
  chunkIndex: integer("chunk_index").notNull(),
  // Base64 of one ≤4MB slice of the request's attachment file.
  dataBase64: text("data_base64").notNull(),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const uploadChunks = sqliteTable("upload_chunks", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  uploadId: text("upload_id").notNull(),
  chunkIndex: integer("chunk_index").notNull(),
  // Base64 of one ≤4MB slice of the original file.
  dataBase64: text("data_base64").notNull(),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const requestDeliverables = sqliteTable("request_deliverables", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  requestId: integer("request_id").notNull(),
  // Finished output file (STEP / STL / DXF / DWG / PDF …): bytes in
  // ctx.blobs under this key; the page downloads it via the blob URL.
  blobKey: text("blob_key").notNull(),
  filename: text("filename").notNull(),
  mime: text("mime").notNull().default(""),
  sizeBytes: integer("size_bytes").notNull().default(0),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const dimensionChecklists = sqliteTable("dimension_checklists", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  requestId: integer("request_id").notNull(),
  // 待确认 while any item is undecided and none rejected; 已打回 as soon
  // as any item (or the whole list) is rejected; 已确认 only when every
  // item is confirmed.
  status: text("status", {
    enum: ["待确认", "已确认", "已打回"],
  })
    .notNull()
    .default("待确认"),
  // Agent's cover note for the list (e.g. which drawing it was read from).
  note: text("note").notNull().default(""),
  // User's overall opinion when rejecting the whole list at once.
  feedback: text("feedback").notNull().default(""),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
  updatedAt: integer("updated_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const dimensionItems = sqliteTable("dimension_items", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  checklistId: integer("checklist_id").notNull(),
  requestId: integer("request_id").notNull(),
  // Reading order on the drawing, as listed by the agent.
  position: integer("position").notNull().default(0),
  // The annotation exactly as it appears on the drawing, e.g. "φ32 分布圆".
  label: text("label").notNull(),
  // The agent's reading of what the annotation means.
  interpretation: text("interpretation").notNull().default(""),
  // How the model will honor it, e.g. "按攻丝底孔 φ2.5 建，不建牙型".
  handling: text("handling").notNull().default(""),
  verdict: text("verdict", {
    enum: ["待定", "已确认", "已打回"],
  })
    .notNull()
    .default("待定"),
  // User's opinion when rejecting this single item.
  feedback: text("feedback").notNull().default(""),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const requests = sqliteTable("requests", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  // What the user wants made, in their own words.
  brief: text("brief").notNull(),
  tool: text("tool", {
    enum: ["FreeCAD", "OmniCAD", "SolidWorks"],
  }).notNull(),
  format: text("format", {
    enum: ["STEP", "STL", "DXF", "DWG", "PDF"],
  }).notNull(),
  status: text("status", {
    enum: ["待处理", "进行中", "已完成"],
  })
    .notNull()
    .default("待处理"),
  // Uploaded reference file: bytes in ctx.blobs under this key; null when
  // the submission was text-only.
  attachmentKey: text("attachment_key"),
  attachmentName: text("attachment_name").notNull().default(""),
  attachmentMime: text("attachment_mime").notNull().default(""),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});
