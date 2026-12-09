// Schema for AI 视频工作流 (AI Video Workflow).
// Five zones: 提示词库 / 策划台 / 节点画布 / 导演台 / 成片区.

import { integer, real, sqliteTable, text } from "drizzle-orm/sqlite-core";

const createdAt = () =>
  integer("created_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date());

// ---- Zone 1: prompt library -------------------------------------------------

export const prompts = sqliteTable("prompts", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  // Upstream repo id (e.g. "MV001"); null for user-created entries.
  extId: text("ext_id"),
  source: text("source", { enum: ["synced", "user"] }).notNull(),
  titleZh: text("title_zh").notNull(),
  titleEn: text("title_en"),
  category: text("category").notNull(),
  categoryZh: text("category_zh").notNull(),
  author: text("author"),
  authorUrl: text("author_url"),
  url: text("url"),
  text: text("text").notNull(),
  seconds: integer("seconds"),
  aspect: text("aspect"),
  needsReference: integer("needs_reference").notNull().default(0),
  structure: text("structure"),
  createdAt: createdAt(),
});

export const techniques = sqliteTable("techniques", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  title: text("title").notNull(),
  kind: text("kind").notNull().default("技法"),
  content: text("content").notNull(),
  createdAt: createdAt(),
});

export const templates = sqliteTable("templates", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  title: text("title").notNull(),
  content: text("content").notNull(),
  createdAt: createdAt(),
});

// ---- Zone 2: planning desk ----------------------------------------------------

export const plans = sqliteTable("plans", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  title: text("title").notNull(),
  idea: text("idea").notNull(),
  script: text("script").notNull().default(""),
  artDirection: text("art_direction").notNull().default(""),
  status: text("status", { enum: ["generating", "ready", "failed"] })
    .notNull()
    .default("generating"),
  taskId: text("task_id"),
  createdAt: createdAt(),
});

export const planShots = sqliteTable("plan_shots", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  planId: integer("plan_id").notNull(),
  seq: integer("seq").notNull(),
  visual: text("visual").notNull().default(""),
  camera: text("camera").notNull().default(""),
  duration: real("duration").notNull().default(10),
  prompt: text("prompt").notNull().default(""),
  voiceover: text("voiceover").notNull().default(""),
  subtitle: text("subtitle").notNull().default(""),
});

// ---- Zone 3: node canvas ------------------------------------------------------

export const canvases = sqliteTable("canvases", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  title: text("title").notNull(),
  nodesJson: text("nodes_json").notNull().default("[]"),
  edgesJson: text("edges_json").notNull().default("[]"),
  createdAt: createdAt(),
  updatedAt: integer("updated_at", { mode: "timestamp_ms" })
    .notNull()
    .$defaultFn(() => new Date()),
});

// ---- Zone 4: director / compiler ----------------------------------------------

export const compiles = sqliteTable("compiles", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  idea: text("idea").notNull(),
  musePrompt: text("muse_prompt").notNull(),
  negativePrompt: text("negative_prompt").notNull().default(""),
  shotsJson: text("shots_json").notNull().default("[]"),
  refsJson: text("refs_json").notNull().default("[]"),
  createdAt: createdAt(),
});

// ---- Zone 5: productions --------------------------------------------------------

export const productions = sqliteTable("productions", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  title: text("title").notNull(),
  idea: text("idea").notNull().default(""),
  script: text("script").notNull().default(""),
  status: text("status", {
    enum: [
      "planning",
      "draft",
      "producing",
      "ready",
      "assembling",
      "done",
      "partial",
      "failed",
    ],
  })
    .notNull()
    .default("planning"),
  burnSubtitles: integer("burn_subtitles").notNull().default(0),
  // Pipeline fields: how this production is generated (text-to-video /
  // image-to-video / reference-video regeneration) and the final prompt
  // text exactly as confirmed in step 1 of the pipeline (never rewritten).
  mode: text("mode", { enum: ["text", "image", "video"] })
    .notNull()
    .default("text"),
  promptText: text("prompt_text").notNull().default(""),
  // Production-wide reference / first-frame image (blob key); shots without
  // their own image inherit this one for image-to-video generation.
  refImageKey: text("ref_image_key"),
  // Reference video for mode="video" (blob key). The kernel analyses /
  // frame-samples it and regenerates a new video; the original is never
  // edited frame-by-frame.
  refVideoKey: text("ref_video_key"),
  finalBlobKey: text("final_blob_key"),
  taskId: text("task_id"),
  createdAt: createdAt(),
});

export const productionShots = sqliteTable("production_shots", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  productionId: integer("production_id").notNull(),
  seq: integer("seq").notNull(),
  visual: text("visual").notNull().default(""),
  camera: text("camera").notNull().default(""),
  duration: real("duration").notNull().default(10),
  prompt: text("prompt").notNull().default(""),
  voiceover: text("voiceover").notNull().default(""),
  subtitle: text("subtitle").notNull().default(""),
  keyframeDesc: text("keyframe_desc").notNull().default(""),
  // This shot's own reference / first-frame image (blob key); null = inherit
  // the production's image. usedImageKey records the image actually handed
  // to the kernel at the latest generation dispatch.
  refImageKey: text("ref_image_key"),
  usedImageKey: text("used_image_key"),
  status: text("status", {
    enum: ["pending", "generating", "done", "failed"],
  })
    .notNull()
    .default("pending"),
  // 逐镜验收标记：用户在逐镜验收模式里点「满意」后置 1；重新生成会清回 0。
  accepted: integer("accepted").notNull().default(0),
  // 逐镜生成方式：inherit = 跟随全片（有参考图走图生、视频生任务带参考
  // 视频重生成）；text = 本镜文生——只用本镜文字提示词出片，不带全片的
  // 参考图、也不带参考视频。让图生/视频生任务里也能混纯文字镜头。
  genMode: text("gen_mode", { enum: ["inherit", "text"] })
    .notNull()
    .default("inherit"),
  videoBlobKey: text("video_blob_key"),
  error: text("error"),
});
