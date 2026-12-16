export type Tab =
  | "Today"
  | "Jobs"
  | "Companies"
  | "Applications"
  | "Assistant"
  | "Activity"
  | "Profile"
  | "Settings";
export const tabs: Tab[] = [
  "Today",
  "Jobs",
  "Companies",
  "Applications",
  "Assistant",
  "Activity",
  "Profile",
  "Settings",
];
export type User = { id: string; email: string; role: string };
export type Session = {
  user: User | null;
  setup: boolean;
  oidc: boolean;
  bootstrap_required: boolean;
};
export type Base = { id: string; rev: number; updated: number };
export type Job = Base & {
  title: string;
  company: string;
  country: string;
  url: string;
  posting: string;
  eligibility: string;
  reason: string;
  fit: number | null;
  pay: string;
  saved: boolean;
  open: boolean;
  requirements: Record<string, string | null>;
  citations?: string[];
  company_id?: string;
  seen: number;
  rank?: number;
  coverage?: number;
  compensation?: { scope: string; settlement: string };
};
export type Company = Base & {
  name: string;
  url: string;
  origin: string;
  signal: string;
  contact_name: string;
  contact_url: string;
  note?: string;
  follow?: string;
  status: string;
  history: { stage: string; note: string; at: number }[];
};
export type Application = Base & {
  title: string;
  company: string;
  status: string;
  destination: string;
  integrated?: boolean;
  answers?: Record<string, string>;
  digest: string;
  job_id: string;
  lines: string[];
  letter: string;
  history?: { status: string; note: string; at: number }[];
};
export type Source = Base & {
  provider: string;
  board: string;
  company: string;
  country: string;
};
export type Doc = Base & {
  name: string;
  status: string;
  search: boolean;
  passages?: { text: string; anchor: string; suggested: boolean }[];
};
export type Claim = Base & {
  text: string;
  source: string;
  anchor: string;
  passage_index: number;
  document_id: string;
  shareable: boolean;
};
export type Run = {
  id: string;
  kind: string;
  status: string;
  stage: string;
  error: string;
  created: number;
  updated: number;
  attempt: number;
};
export type Ev = {
  seq: number;
  run_id: string;
  stage: string;
  summary: string;
  target: string;
  at: number;
};
export type Msg = Base & {
  role: string;
  text: string;
  citations: { text: string; label: string; target: string; id: string }[];
};
export type Workspace = {
  job: Job[];
  company: Company[];
  source: Source[];
  application: Application[];
  document: Doc[];
  claim: Claim[];
  preferences: (Base & { daily: boolean; time: string; focus: string })[];
  message: Msg[];
  events: Ev[];
  runs: Run[];
  models_ready: boolean;
  launch_feed: boolean;
  reminder: (Base & { title: string; due: string; done: boolean })[];
};
export type Change = (
  url: string,
  method?: string,
  payload?: unknown,
) => Promise<boolean>;
export const asForm = (f: HTMLFormElement) =>
  Object.fromEntries(new FormData(f).entries());
export async function api<T>(
  url: string,
  method = "GET",
  payload?: unknown,
): Promise<T> {
  const form = payload instanceof FormData;
  const r = await fetch("/api/" + url, {
    method,
    credentials: "same-origin",
    headers: {
      "X-Meridian-Request": "1",
      ...(method === "GET" ? {} : { "Idempotency-Key": crypto.randomUUID() }),
      ...(!form && payload !== undefined
        ? { "Content-Type": "application/json" }
        : {}),
    },
    body:
      payload === undefined
        ? undefined
        : form
          ? payload
          : JSON.stringify(payload),
  });
  if (!r.ok) {
    if (r.status === 401) window.dispatchEvent(new Event("meridian-session"));
    const data = await r.json().catch(() => ({}));
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Request failed. Please try again.",
    );
  }
  return r.json();
}
export function go(tab: Tab, id = "") {
  location.hash = "/" + tab + (id ? "/" + encodeURIComponent(id) : "");
}
export const label = (tab: Tab) => (tab === "Profile" ? "Profile & CV" : tab);
export const date = (n: number) =>
  new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(n * 1000);
