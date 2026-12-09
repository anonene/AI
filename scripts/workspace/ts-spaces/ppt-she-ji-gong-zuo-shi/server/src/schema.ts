// Drizzle schema for the PPT 设计工作室 space.
//
// projects        — one row per commissioned deck, holding the brief, the
//                   visual scheme, the 10-point review state and the five
//                   weighted quality scores from the studio charter.
// outline_pages   — stage-one outline: one row per planned slide.
// deliverables    — real files only (PPTX / PDF / thumbnails / source
//                   upload); bytes live in ctx.blobs, keyed by blob_key.
// project_events  — append-only activity log per project (stage moves,
//                   gates, task reports, deliverables).

import { integer, sqliteTable, text } from "drizzle-orm/sqlite-core";

export const projects = sqliteTable("projects", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  topic: text("topic").notNull(),
  scenario: text("scenario", {
    enum: ["course", "competition", "business", "academic", "training", "other"],
  })
    .notNull()
    .default("course"),
  audience: text("audience").notNull().default(""),
  purpose: text("purpose").notNull().default(""),
  pageCount: integer("page_count"),
  durationMin: integer("duration_min"),
  needsCases: integer("needs_cases").notNull().default(0),
  needsData: integer("needs_data").notNull().default(0),
  needsImages: integer("needs_images").notNull().default(0),
  needsInteraction: integer("needs_interaction").notNull().default(0),
  formatsJson: text("formats_json").notNull().default("[\"PPTX\"]"),
  mode: text("mode", { enum: ["A", "B", "C"] }).notNull().default("B"),
  stage: integer("stage").notNull().default(0),
  status: text("status", {
    enum: ["active", "awaiting_confirm", "blocked", "delivered", "archived"],
  })
    .notNull()
    .default("active"),
  gate: text("gate", { enum: ["outline", "sample"] }),
  designStyle: text("design_style").notNull().default(""),
  primaryColor: text("primary_color").notNull().default(""),
  secondaryColor: text("secondary_color").notNull().default(""),
  titleFont: text("title_font").notNull().default(""),
  bodyFont: text("body_font").notNull().default(""),
  gridNotes: text("grid_notes").notNull().default(""),
  iconNotes: text("icon_notes").notNull().default(""),
  reviewJson: text("review_json").notNull().default("[false,false,false,false,false,false,false,false,false,false]"),
  scoreContent: integer("score_content"),
  scoreVisual: integer("score_visual"),
  scoreStructure: integer("score_structure"),
  scoreReadability: integer("score_readability"),
  scoreFit: integer("score_fit"),
  sourceFileName: text("source_file_name"),
  taskId: text("task_id"),
  taskStatus: text("task_status"),
  taskError: text("task_error"),
  dispatchCount: integer("dispatch_count").notNull().default(0),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
  updatedAt: integer("updated_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const outlinePages = sqliteTable("outline_pages", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  projectId: integer("project_id")
    .notNull()
    .references(() => projects.id),
  position: integer("position").notNull().default(0),
  title: text("title").notNull().default(""),
  corePoint: text("core_point").notNull().default(""),
  content: text("content").notNull().default(""),
  mediaNeeds: text("media_needs").notNull().default(""),
  layoutType: text("layout_type").notNull().default(""),
  speakerNotes: text("speaker_notes").notNull().default(""),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
  updatedAt: integer("updated_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const deliverables = sqliteTable("deliverables", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  projectId: integer("project_id")
    .notNull()
    .references(() => projects.id),
  kind: text("kind", {
    enum: ["pptx", "pdf", "thumbnails", "source_upload", "other"],
  })
    .notNull()
    .default("other"),
  filename: text("filename").notNull(),
  blobKey: text("blob_key").notNull(),
  mimeType: text("mime_type").notNull().default("application/octet-stream"),
  sizeBytes: integer("size_bytes").notNull().default(0),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

export const projectEvents = sqliteTable("project_events", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  projectId: integer("project_id")
    .notNull()
    .references(() => projects.id),
  kind: text("kind", {
    enum: ["note", "stage", "review", "score", "deliverable", "task", "gate"],
  })
    .notNull()
    .default("note"),
  text: text("text").notNull(),
  createdAt: integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});
