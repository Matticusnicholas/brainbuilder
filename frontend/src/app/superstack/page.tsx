"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { Bar, CitationLink, FlagPill } from "@/components/ui";
import type { Compound, StackResult } from "@/lib/types";

export default function Superstack() {
  const [all, setAll] = useState<Compound[]>([]);
  const [picked, setPicked] = useState<string[]>(["caffeine", "l-theanine"]);
  const [result, setResult] = useState<StackResult | null>(null);
  const [tab, setTab] = useState<"build" | "discover">("build");

  useEffect(() => { api.compounds().then((r) => setAll(r.compounds)); }, []);
  useEffect(() => {
    if (typeof window !== "undefined" && new URLSearchParams(window.location.search).get("tab") === "discover") setTab("discover");
  }, []);
  useEffect(() => {
    if (picked.length < 1) { setResult(null); return; }
    api.scoreStack(picked).then(setResult).catch(() => {});
  }, [picked]);

  const toggle = (id: string) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]));

  return (
    <div>
      <h1 style={{ fontSize: 30, fontWeight: 900, letterSpacing: -0.6, marginBottom: 4 }}>Superstack Lab</h1>
      <p style={{ color: "var(--muted)", marginBottom: 16 }}>Build a stack and watch the safety engine react live — or let the optimizer discover new ones.</p>

      <div style={{ display: "flex", gap: 8, marginBottom: 18 }}>
        <button className="btn" style={tab === "build" ? { borderColor: "var(--brand)", color: "#fff" } : {}} onClick={() => setTab("build")}>🧪 Build</button>
        <button className="btn" style={tab === "discover" ? { borderColor: "var(--brand)", color: "#fff" } : {}} onClick={() => setTab("discover")}>✨ Discover</button>
      </div>

      {tab === "build" ? (
        <div style={{ display: "grid", gridTemplateColumns: "320px 1fr", gap: 18 }}>
          <div style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 640, overflowY: "auto", paddingRight: 4 }}>
            {all.map((c) => (
              <button key={c.id} onClick={() => toggle(c.id)} className="glass card-hover" style={{ textAlign: "left", padding: "9px 12px", cursor: "pointer", borderColor: picked.includes(c.id) ? "var(--brand)" : "var(--border)", background: picked.includes(c.id) ? "rgba(124,92,255,0.1)" : undefined }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ fontWeight: 600, fontSize: 13.5 }}>{c.name}</span>
                  <span style={{ fontSize: 16 }}>{picked.includes(c.id) ? "✓" : "+"}</span>
                </div>
              </button>
            ))}
          </div>
          <StackPanel result={result} picked={picked} />
        </div>
      ) : (
        <Discover />
      )}
    </div>
  );
}

function StackPanel({ result, picked }: { result: StackResult | null; picked: string[] }) {
  if (picked.length === 0) return <div className="glass" style={{ padding: 24, color: "var(--muted)" }}>Pick compounds to build a stack.</div>;
  if (!result) return <div className="glass" style={{ padding: 24, color: "var(--muted)" }}>Evaluating…</div>;
  const s = result.safety;
  return (
    <div className="glass" style={{ padding: 24 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
        <div>
          <div style={{ color: "var(--muted)", fontSize: 12, textTransform: "uppercase", letterSpacing: 1 }}>Brain-Enhancement Score</div>
          <div className="mono" style={{ fontSize: 46, fontWeight: 900, color: s.overall_flag === "red" ? "var(--red)" : "var(--brand2)", lineHeight: 1 }}>{result.group_bes}</div>
          <div style={{ color: "var(--muted)", fontSize: 12, marginTop: 2 }}>synergy ×{result.synergy_multiplier} · {picked.length} compounds</div>
        </div>
        <div style={{ textAlign: "right" }}>
          <FlagPill flag={s.overall_flag} />
          <div style={{ color: "var(--muted)", fontSize: 12, marginTop: 6 }}>total caffeine {s.caffeine_mg} mg</div>
        </div>
      </div>

      {s.interactions.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          {s.interactions.map((it) => (
            <div key={it.id} style={{ padding: "10px 12px", borderRadius: 10, marginBottom: 6, background: it.severity === "red" ? "rgba(255,84,112,0.1)" : "rgba(255,203,71,0.1)", border: `1px solid ${it.severity === "red" ? "rgba(255,84,112,0.3)" : "rgba(255,203,71,0.3)"}` }}>
              <div style={{ display: "flex", gap: 8, alignItems: "center", fontWeight: 700, fontSize: 13.5, color: it.severity === "red" ? "var(--red)" : "var(--yellow)" }}>
                {it.severity === "red" ? "⛔" : "⚠️"} {it.title}
              </div>
              <div style={{ color: "#cdd3e6", fontSize: 12.5, marginTop: 3, lineHeight: 1.45 }}>{it.detail}</div>
            </div>
          ))}
        </div>
      )}

      <div style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase", letterSpacing: 1, fontWeight: 700, marginBottom: 8 }}>Per-compound</div>
      {result.per_compound.map((p) => {
        const dose = s.per_compound.find((x) => x.id === p.id);
        return (
          <div key={p.id} style={{ display: "grid", gridTemplateColumns: "1fr auto auto", gap: 12, alignItems: "center", padding: "9px 0", borderBottom: "1px solid var(--border)" }}>
            <div>
              <div style={{ fontWeight: 600, fontSize: 14 }}>{p.name}</div>
              <div style={{ color: "var(--muted)", fontSize: 11 }}>{dose?.note}</div>
            </div>
            <div style={{ display: "flex", gap: 4 }}>
              {(["evidence", "safety", "bbb", "docking"] as const).map((k) => (
                <div key={k} title={k} style={{ width: 30 }}>
                  <div style={{ height: 4, borderRadius: 3, background: "#1c2032", overflow: "hidden" }}>
                    <div style={{ width: `${p.subscores[k] * 100}%`, height: "100%", background: "var(--brand)" }} />
                  </div>
                  <div style={{ fontSize: 9, color: "var(--muted)", textAlign: "center", marginTop: 2 }}>{k[0].toUpperCase()}</div>
                </div>
              ))}
            </div>
            <FlagPill flag={dose?.flag ?? "green"} text={dose?.flag} />
          </div>
        );
      })}
    </div>
  );
}

function Discover() {
  const [size, setSize] = useState({ min: 2, max: 3 });
  const [green, setGreen] = useState(true);
  const [res, setRes] = useState<{ evaluated: number; top_stacks: StackResult[]; docking_mode: string } | null>(null);
  const [loading, setLoading] = useState(false);
  const [dock, setDock] = useState<{ running: boolean; done: number; total: number } | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [info, setInfo] = useState<Record<string, Compound>>({});
  const optsRef = useRef({ min: 2, max: 3, green: true });

  useEffect(() => {
    api.compounds().then((r) => {
      const m: Record<string, Compound> = {};
      r.compounds.forEach((c) => { m[c.id] = c; });
      setInfo(m);
    });
  }, []);
  optsRef.current = { ...size, green };

  const refresh = () =>
    api.optimize({ min_size: optsRef.current.min, max_size: optsRef.current.max, top_n: 12, require_green: optsRef.current.green })
      .then(setRes);

  // poll docking + auto-refresh rankings while real docking fills the cache
  useEffect(() => {
    let timer: ReturnType<typeof setInterval>;
    const tick = async () => {
      try {
        const s = await api.precomputeStatus();
        setDock(s);
        await refresh(); // re-rank with whatever real scores have landed
        if (!s.running) clearInterval(timer);
      } catch { /* backend busy */ }
    };
    timer = setInterval(tick, 3000);
    tick();
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const run = async () => {
    setLoading(true);
    try {
      await api.startPrecompute().catch(() => {}); // dock-as-you-discover (no-op if already running / heuristic mode)
      await refresh();
      const s = await api.precomputeStatus().catch(() => null);
      if (s) setDock(s);
    } finally {
      setLoading(false);
    }
  };

  const pct = dock && dock.total ? Math.round((dock.done / dock.total) * 100) : 0;

  return (
    <div>
      <div className="glass" style={{ padding: 18, display: "flex", gap: 18, alignItems: "center", flexWrap: "wrap", marginBottom: 14 }}>
        <label style={{ fontSize: 13, color: "var(--muted)" }}>Stack size
          <select value={size.max} onChange={(e) => setSize({ min: 2, max: +e.target.value })} className="btn" style={{ marginLeft: 8 }}>
            <option value={2}>2</option><option value={3}>2–3</option><option value={4}>2–4</option>
          </select>
        </label>
        <label style={{ fontSize: 13, color: "var(--muted)", display: "flex", alignItems: "center", gap: 8 }}>
          <input type="checkbox" checked={green} onChange={(e) => setGreen(e.target.checked)} /> green-only (fully safe)
        </label>
        <button className="btn btn-brand" onClick={run} disabled={loading}>{loading ? "Searching…" : "🚀 Run + dock"}</button>
        {res && <span style={{ color: "var(--muted)", fontSize: 12, marginLeft: "auto" }} className="mono">{res.evaluated.toLocaleString()} combos · {res.docking_mode}</span>}
      </div>

      {dock && dock.running && (
        <div className="glass" style={{ padding: "12px 16px", marginBottom: 14 }}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, marginBottom: 6 }}>
            <span style={{ color: "var(--brand2)", fontWeight: 600 }}>⚛ Docking compounds live — rankings refining as real binding scores land…</span>
            <span className="mono" style={{ color: "var(--muted)" }}>{dock.done}/{dock.total} ({pct}%)</span>
          </div>
          <Bar value={pct} max={100} color="var(--brand2)" />
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(2,1fr)", gap: 12 }}>
        {res?.top_stacks.map((s) => (
          <DiscoverCard key={s.members.join()} s={s} info={info} open={expanded === s.members.join()} onToggle={() => setExpanded(expanded === s.members.join() ? null : s.members.join())} />
        ))}
      </div>
    </div>
  );
}

function DiscoverCard({ s, info, open, onToggle }: { s: StackResult; info: Record<string, Compound>; open: boolean; onToggle: () => void }) {
  return (
    <div className="glass card-hover" style={{ padding: 16, gridColumn: open ? "1 / -1" : undefined }}>
      <div onClick={onToggle} style={{ cursor: "pointer" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div className="mono" style={{ fontSize: 30, fontWeight: 900, color: s.safety.overall_flag === "red" ? "var(--red)" : "var(--brand2)" }}>{s.group_bes}</div>
          <FlagPill flag={s.safety.overall_flag} />
        </div>
        <div style={{ fontWeight: 700, marginTop: 6 }}>{s.members.join("  +  ")}</div>
        {/* optimal daily doses */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 }}>
          {s.members.map((m) => {
            const d = s.doses[m];
            return (
              <span key={m} className="mono" style={{ fontSize: 11.5, background: "#0d0f1a", border: "1px solid var(--border)", borderRadius: 7, padding: "3px 8px" }}>
                {m} <b style={{ color: "var(--brand2)" }}>{d?.dose}{d?.unit}</b>
              </span>
            );
          })}
        </div>
        <div style={{ color: "var(--muted)", fontSize: 12, marginTop: 8, display: "flex", justifyContent: "space-between" }}>
          <span>synergy ×{s.synergy_multiplier}{s.safety.interactions.length > 0 && ` · ${s.safety.interactions.length} caution(s)`}</span>
          <span style={{ color: "var(--brand2)" }}>{open ? "▲ hide analysis" : "▼ open analysis"}</span>
        </div>
      </div>

      {open && (
        <div style={{ marginTop: 14, paddingTop: 14, borderTop: "1px solid var(--border)" }}>
          {s.safety.interactions.map((it) => (
            <div key={it.id} style={{ padding: "8px 10px", borderRadius: 8, marginBottom: 6, background: it.severity === "red" ? "rgba(255,84,112,0.1)" : "rgba(255,203,71,0.1)", border: `1px solid ${it.severity === "red" ? "rgba(255,84,112,0.3)" : "rgba(255,203,71,0.3)"}` }}>
              <div style={{ fontWeight: 700, fontSize: 13, color: it.severity === "red" ? "var(--red)" : "var(--yellow)" }}>{it.severity === "red" ? "⛔" : "⚠️"} {it.title}</div>
              <div style={{ color: "#cdd3e6", fontSize: 12, marginTop: 2 }}>{it.detail}</div>
            </div>
          ))}
          {s.per_compound.map((p) => {
            const dose = s.safety.per_compound.find((x) => x.id === p.id);
            const d = s.doses[p.id];
            const ci = info[p.id];
            return (
              <div key={p.id} style={{ padding: "10px 0", borderBottom: "1px solid var(--border)" }}>
                <div style={{ display: "grid", gridTemplateColumns: "1.3fr auto auto", gap: 12, alignItems: "center" }}>
                  <div style={{ fontWeight: 600, fontSize: 13.5 }}>{p.name} <span className="mono" style={{ color: "var(--brand2)", fontSize: 12 }}>{d?.dose}{d?.unit}/day</span></div>
                  <div style={{ display: "flex", gap: 4 }}>
                    {(["evidence", "safety", "bbb", "docking"] as const).map((k) => (
                      <div key={k} title={`${k}: ${p.subscores[k]}`} style={{ width: 28 }}>
                        <div style={{ height: 4, borderRadius: 3, background: "#1c2032", overflow: "hidden" }}>
                          <div style={{ width: `${p.subscores[k] * 100}%`, height: "100%", background: "var(--brand)" }} />
                        </div>
                        <div style={{ fontSize: 9, color: "var(--muted)", textAlign: "center", marginTop: 2 }}>{k[0].toUpperCase()}</div>
                      </div>
                    ))}
                  </div>
                  <FlagPill flag={dose?.flag ?? "green"} text={dose?.flag} />
                </div>
                {ci?.summary && (
                  <div style={{ fontSize: 12.5, color: "#cdd3e6", lineHeight: 1.5, marginTop: 5 }}>
                    {ci.summary}
                    {ci.sources && <span style={{ color: "var(--muted)" }}> <span style={{ color: "var(--green)" }}>🌿 {ci.sources}</span></span>}
                  </div>
                )}
                {dose?.note && <div style={{ color: "var(--muted)", fontSize: 11, marginTop: 3 }}>{dose.note}</div>}
                {ci?.citations && ci.citations.length > 0 && (
                  <div style={{ marginTop: 5, display: "flex", flexWrap: "wrap", gap: "2px 14px" }}>
                    <span style={{ fontSize: 10.5, color: "var(--muted)", textTransform: "uppercase", letterSpacing: 0.8, fontWeight: 700, marginRight: 4 }}>Studies:</span>
                    {ci.citations.map((cit, i) => <CitationLink key={i} text={cit} />)}
                  </div>
                )}
              </div>
            );
          })}
          <div style={{ color: "var(--muted)", fontSize: 11, marginTop: 8 }}>
            Doses are grid-searched for the optimal safe daily amount (sub-bars: E=evidence, S=safety, B=BBB, D=docking). Educational only — not a recommendation.
          </div>
        </div>
      )}
    </div>
  );
}
