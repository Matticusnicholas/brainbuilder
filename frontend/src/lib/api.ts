import type { Capabilities, Compound, StackResult, Target } from "./types";

export const API =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${API}${path}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${path} -> ${r.status}`);
  return r.json();
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });
  if (!r.ok) throw new Error(`${path} -> ${r.status}`);
  return r.json();
}

export const api = {
  root: () => get<{ disclaimer: string; docking: Capabilities; counts: { compounds: number; targets: number } }>("/"),
  capabilities: () => get<Capabilities>("/capabilities"),
  compounds: () => get<{ count: number; compounds: Compound[] }>("/compounds"),
  compound: (id: string) => get<Compound>(`/compounds/${id}`),
  targets: () => get<{ count: number; targets: Target[]; docking: Capabilities }>("/targets"),
  synergyGraph: () => get<{
    nodes: { id: string; name: string; category: string; grade: string; dockable: boolean; tags: string[] }[];
    edges: { source: string; target: string; type: "synergy" | "risk"; severity: "green" | "yellow" | "red"; title?: string; weight?: number }[];
    counts: { synergy: number; risk: number };
  }>("/synergy-graph"),
  dockingMatrix: () => get<{ targets: { id: string; name: string }[]; rows: { id: string; name: string; category: string; best_affinity: number | null; affinities: Record<string, number | null> }[]; mode: string }>("/docking-matrix"),
  scoreStack: (compound_ids: string[]) => post<StackResult>("/score-stack", { compound_ids }),
  optimize: (opts: { min_size: number; max_size: number; top_n: number; require_green: boolean }) =>
    post<{ evaluated: number; returned: number; docking_mode: string; top_stacks: StackResult[] }>("/optimize", opts),
  startPrecompute: () => post<{ status: string }>("/dock/precompute", {}),
  precomputeStatus: () => get<{ running: boolean; done: number; total: number; engine: string | null }>("/dock/precompute/status"),
};
