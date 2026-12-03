import type { RunStatus } from "./types";
export const statusLabel: Record<RunStatus, string> = {
  queued: "排队中",
  running: "运行中",
  succeeded: "已完成",
  failed: "失败",
  interrupted: "已中断",
};
export const terminal = (status: RunStatus) =>
  ["succeeded", "failed", "interrupted"].includes(status);
export const dateTime = (stamp: number | null | undefined) =>
  stamp
    ? new Date(stamp * 1000).toLocaleString("zh-CN", { hour12: false })
    : "—";
export const unknown = (value: number | null | undefined) =>
  value == null ? "未知" : value.toLocaleString();
