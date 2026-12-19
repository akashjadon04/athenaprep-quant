export const hosted = !!document.querySelector('meta[name="athena-hosted"]');
export const sessionKey = "athenaprep:review:v1";
import type { components } from "./schema";
export type Batch = components["schemas"]["Batch"];
export type RefCard = {
  id: string;
  name: string;
  method: string;
  source: string;
  trap: string;
};
export type Q = {
  pipeline: number;
  id: number;
  revision: number;
  digest: string;
  status: string;
  stem: string;
  skill: string;
  unit: string;
  topic: string;
  level: string;
  created: string;
  model: string;
  checks: {
    flags: string[];
    witnesses: string[];
    notes?: string[];
    substitution?: boolean[];
    nearest: null | { score: number; stem: string };
  };
};
export type Item = Q & {
  blueprint: string;
  method_hint: string;
  level_reason?: string;
  target_level?: string;
  args: number[];
  option_notes?: string[];
  variant?: number;
  rule: number;
  reading?: {
    givens?: number[];
    method?: number;
    support?: string;
    level?: string;
  };
  observed_method: string;
  validation_route: "grammar" | "reader" | "unsupported";
  key: number;
  options: string[];
  hint: string;
  steps: string[];
  evidence: {
    cards: RefCard[];
    ms: number;
    snapshot: string;
    pinned?: boolean;
  } | null;
  trace: { writer: { seconds: number }; reader: { seconds: number } };
  history: {
    id: number;
    actor: string;
    action: string;
    created: string;
    revision: number;
    detail: { reason?: string };
  }[];
  versions: { revision: number; stem: string }[];
  repaired?: boolean;
};
export type Run = {
  id: number;
  created: string;
  config: Batch;
  slots: { id: number; status: string; error: string | null }[];
};
export type Desk = {
  questions: Q[];
  runs: Run[];
  user: string;
  releases: {
    id: number;
    created: string;
    manifest: { id: number; revision: number; digest: string }[];
    digest: string;
  }[];
};
export const topics = ["Motion", "Mixtures", "Percentages"];
export const levels = ["Easy", "Medium", "Hard"];
export const states: Record<string, string> = {
  review: "In review",
  approved: "Approved",
  held: "Flagged",
  rejected: "Rejected",
  withdrawn: "Withdrawn",
};
export const qid = (n: number) => "QA-" + String(n).padStart(3, "0");
export const stamp = (s: string) =>
  new Date(s).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
  });
export async function request(path: string, body?: unknown) {
  if (hosted) return (await import("./hosted")).publicRequest(path, body);
  const response = await fetch("/api/" + path, {
    headers: {
      "Content-Type": "application/json",
      "X-Athena": "desk",
      "X-Workspace-Key": sessionStorage.getItem("key") || "",
    },
    method: body ? "POST" : "GET",
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    const error = await response
      .json()
      .catch(() => ({ detail: "Request failed" }));
    throw Error(
      response.status === 401
        ? "Login required"
        : Array.isArray(error.detail)
          ? error.detail[0].msg
          : error.detail,
    );
  }
  return response;
}
export const api = async <T>(path: string, body?: unknown): Promise<T> =>
  (await request(path, body)).json();
