"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Matrix = Awaited<ReturnType<typeof api.dockingMatrix>>;

// affinity ~ -3.5 (weak) .. -11.5 (strong). Map to color intensity.
function cell(aff: number | null): { bg: string; fg: string } {
  if (aff == null) return { bg: "#0d0f1a", fg: "var(--muted)" };
  const t = Math.max(0, Math.min(1, (-aff - 5) / 6)); // 0..1
  const alpha = 0.12 + t * 0.6;
  return { bg: `rgba(124,92,255,${alpha.toFixed(2)})`, fg: t > 0.55 ? "#fff" : "#c7cbe0" };
}

export default function Docking() {
  const [m, setM] = useState<Matrix | null>(null);
  useEffect(() => { api.dockingMatrix().then(setM).catch(() => {}); }, []);

  return (
    <div>
      <h1 style={{ fontSize: 30, fontWeight: 900, letterSpacing: -0.6, marginBottom: 4 }}>Molecular Docking Heatmap</h1>
      <p style={{ color: "var(--muted)", marginBottom: 8 }}>
        Predicted binding affinity (kcal/mol — more negative = stronger) of each compound against the brain-target panel.
        <br /><span style={{ fontSize: 13 }}>Optional inspection view — docking runs automatically and feeds the Superstack scores. You don&apos;t need to visit this tab to discover stacks; it&apos;s here to see <i>why</i> a compound scores well.</span>
      </p>
      <div className="glass" style={{ display: "inline-block", padding: "6px 12px", marginBottom: 18, fontSize: 12.5 }}>
        Engine: <b style={{ color: m?.mode === "real" ? "var(--green)" : "var(--yellow)" }}>{m?.mode ?? "…"}</b>
        {m?.mode !== "real" && <span style={{ color: "var(--muted)" }}> — install Uni-Dock / AutoDock-GPU + prep receptors to switch to real GPU docking</span>}
      </div>

      {!m && <div style={{ color: "var(--muted)" }}>Docking the library…</div>}
      {m && (
        <div style={{ overflowX: "auto" }} className="glass">
          <table className="mono" style={{ borderCollapse: "collapse", fontSize: 12, width: "100%" }}>
            <thead>
              <tr>
                <th style={{ position: "sticky", left: 0, background: "var(--panel)", textAlign: "left", padding: "10px 12px", zIndex: 2 }}>Compound</th>
                {m.targets.map((t) => (
                  <th key={t.id} title={t.name} style={{ padding: "10px 8px", color: "var(--muted)", fontWeight: 600, whiteSpace: "nowrap" }}>{t.id}</th>
                ))}
                <th style={{ padding: "10px 12px", color: "var(--brand2)" }}>BEST</th>
              </tr>
            </thead>
            <tbody>
              {m.rows.map((r) => (
                <tr key={r.id} style={{ borderTop: "1px solid var(--border)" }}>
                  <td style={{ position: "sticky", left: 0, background: "var(--panel)", padding: "8px 12px", fontFamily: "var(--font-geist-sans)", fontWeight: 600, whiteSpace: "nowrap", zIndex: 1 }}>{r.name}</td>
                  {m.targets.map((t) => {
                    const a = r.affinities[t.id];
                    const c = cell(a);
                    return <td key={t.id} style={{ padding: "8px 6px", textAlign: "center", background: c.bg, color: c.fg }}>{a ?? "—"}</td>;
                  })}
                  <td style={{ padding: "8px 12px", textAlign: "center", fontWeight: 800, color: "var(--brand2)" }}>{r.best_affinity ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
