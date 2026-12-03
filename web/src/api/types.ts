export interface Auth {
  configured: boolean;
  authenticated: boolean;
  username: string | null;
}
export interface SystemConfig {
  project_name: string;
  has_icon: boolean;
}
export interface Workflow {
  id: string;
  version: string;
  name: string;
  description: string;
  purpose: string;
}
export interface ModelProfile {
  id: string;
  name: string;
  base_url: string;
  model: string;
  has_key: boolean;
  timeout_seconds: number;
  input_price: number | null;
  output_price: number | null;
}
export interface FileItem {
  id: string;
  filename: string;
  kind: string;
  content_type: string;
  size_bytes: number;
  created_at: number;
}
export type RunStatus =
  "queued" | "running" | "succeeded" | "failed" | "interrupted";
export interface Run {
  id: string;
  title: string;
  workflow_id: string;
  workflow_version: string;
  status: RunStatus;
  retry_of: string | null;
  created_at: number;
  started_at: number | null;
  finished_at: number | null;
  error: string | null;
  model_snapshot: ModelProfile;
  input_payload?: { text: string; files: { id: string; filename: string }[] };
  result?: Record<string, unknown> | null;
  markdown?: string | null;
}
export interface Progress {
  id: number;
  kind: string;
  message: string;
  created_at: number;
}
export interface Worker {
  alive: boolean;
  heartbeat_at: number | null;
  active_run_id: string | null;
}
export interface Usage {
  id: string;
  run_id: string | null;
  model: string;
  purpose: string;
  status: string;
  input_tokens: number | null;
  output_tokens: number | null;
  estimated_cost: number | null;
  currency: string;
  duration_ms: number;
  created_at: number;
}
export interface UsageReport {
  items: Usage[];
  total_calls: number;
  known_cost: number | null;
  unknown_cost_calls: number;
  currency: string;
}
