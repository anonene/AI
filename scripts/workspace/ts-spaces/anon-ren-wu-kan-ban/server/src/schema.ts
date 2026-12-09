// 任务看板 schema：tasks（任务卡）+ task_steps（真实检查点，进度由此推导）
// + task_updates（进展记录时间线）。

import { integer, sqliteTable, text } from "drizzle-orm/sqlite-core";

export const TASK_STATUSES = [
  "in_progress",
  "waiting_user",
  "waiting_external",
  "pending_review",
  "done",
] as const;
export type TaskStatus = (typeof TASK_STATUSES)[number];

export const NEXT_OWNERS = ["assistant", "user", "external", "none"] as const;
export type NextOwner = (typeof NEXT_OWNERS)[number];

export const PROGRESS_MODES = ["steps", "indeterminate"] as const;
export type ProgressMode = (typeof PROGRESS_MODES)[number];

export const tasks = sqliteTable("tasks", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  title: text("title").notNull(),
  summary: text("summary").notNull(),
  status: text("status", { enum: TASK_STATUSES }).notNull(),
  nextOwner: text("next_owner", { enum: NEXT_OWNERS }).notNull(),
  // steps: 进度 = 已完成检查点 / 总检查点；indeterminate: 只显示阶段，不给百分比
  progressMode: text("progress_mode", { enum: PROGRESS_MODES }).notNull(),
  progressNote: text("progress_note").notNull().default(""),
  sortOrder: integer("sort_order").notNull().default(0),
  archived: integer("archived").notNull().default(0),
  completedAt: integer("completed_at", { mode: "timestamp_ms" }),
  createdAt: integer("created_at", { mode: "timestamp_ms" }).notNull(),
  updatedAt: integer("updated_at", { mode: "timestamp_ms" }).notNull(),
});

export const taskSteps = sqliteTable("task_steps", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  taskId: integer("task_id")
    .notNull()
    .references(() => tasks.id),
  label: text("label").notNull(),
  done: integer("done").notNull().default(0),
  sortOrder: integer("sort_order").notNull().default(0),
});

export const taskUpdates = sqliteTable("task_updates", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  taskId: integer("task_id")
    .notNull()
    .references(() => tasks.id),
  text: text("text").notNull(),
  createdAt: integer("created_at", { mode: "timestamp_ms" }).notNull(),
});
