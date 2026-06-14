"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { FlagPill, Stat } from "@/components/ui";
import type { Capabilities, StackResult } from "@/lib/types";

export default function Overview() {
  const [caps, setCaps] = useState<Capabilities | null>(null);
  const [counts, setCounts] = useState<{ compounds: number; targets: number } | null>(null);
  const [top, setTop] = useState<StackResult[]>([]);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api.root().then((r) => { setCaps(r.docking); setCounts(r.counts); }).catch(() => setErr("backend"));
    api.optimize({ min_size: 2, max_size: 3, top_n: 3, require_green: true }).then((r) => setTop(r.top_stacks)).catch(() => {});
  }, []);

  if (err) return <BackendDown />;

  return (
    <div>
      <section style={{ marginBottom: 32 }}>
        <div style={{ fontSize: 13, color: "var(--brand2)", fontWeight: 700, letterSpacing: 2, textTransform: "uppercase" }}>Natural Nootropic Superstack Engine</div>
        <h1 style={{ fontSize: 44, fontWeight: 900, lineHeight: 1.05, margin: "10px 0", letterSpacing: -1.2 }}>
          Mine the molecular structure of nature for<br />
          <span className="gradient-text">safe cognitive superstacks.</span>
        </h1>
        <p style={{ color: "var(--muted)", maxWidth: 680, fontSize: 16, lineHeight: 1.6 }}>
          Every compound is analyzed with RDKit, scored for blood-brain-barrier penetration, docked against a panel of
          cognition-relevant brain receptors, and bounded by real toxicological upper limits — then combined into
          high-scoring, interaction-safe stacks.
        </p>
        <div style={{ display: "flex", gap: 12, marginTop: 22, flexWrap: "wrap" }}>
          <Link href="/superstack?tab=discover" className="btn btn-brand" style={{ fontSize: 16, padding: "14px 26px" }}>
            ✨ Discover Superstacks
          </Link>
          <Link href="/compounds" className="btn" style={{ fontSize: 16, padding: "14px 22px" }}>
            Browse compounds
          </Link>
        </div>
      </section>

      <section style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 14, marginBottom: 30 }}>
        <Stat label="Compounds" value={counts?.compounds ?? "—"} sub="curated, citation-backed" />
        <Stat label="Brain targets" value={counts?.targets ?? "—"} sub="real PDB structures" />
        <Stat label="Docking engine" value={caps ? (caps.mode === "real" ? "GPU" : "Heuristic") : "—"} sub={caps?.gpu ? "RTX GPU detected" : "no GPU yet"} />
        <Stat label="Safety model" value="US + EFSA" sub="UL + interaction graph" />
      </section>

      <section style={{ display: "grid", gridTemplateColumns: "1.4fr 1fr", gap: 16 }}>
        <div className="glass" style={{ padding: 22 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
            <h2 style={{ fontSize: 18, fontWeight: 800 }}>Top safe superstacks</h2>
            <Link href="/superstack" className="btn">Open optimizer →</Link>
          </div>
          {top.length === 0 && <div style={{ color: "var(--muted)", fontSize: 14 }}>Computing…</div>}
          {top.map((s, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 14, padding: "12px 0", borderBottom: i < top.length - 1 ? "1px solid var(--border)" : "none" }}>
              <div style={{ fontSize: 30, fontWeight: 900, width: 70, color: "var(--brand2)" }} className="mono">{s.group_bes}</div>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700 }}>{s.members.join(" + ")}</div>
                <div style={{ color: "var(--muted)", fontSize: 12 }}>synergy ×{s.synergy_multiplier} · Brain-Enhancement Score</div>
              </div>
              <FlagPill flag={s.safety.overall_flag} />
            </div>
          ))}
        </div>

        <div className="glass" style={{ padding: 22 }}>
          <h2 style={{ fontSize: 18, fontWeight: 800, marginBottom: 12 }}>How it works</h2>
          <Step n={1} t="Structure" d="RDKit descriptors + CNS MPO score gauge brain-penetration." />
          <Step n={2} t="Dock" d="AutoDock Vina (GPU) scores binding to AChE, MAO, A2A, GSK-3β & more." />
          <Step n={3} t="Bound by safety" d="Doses kept under US/EFSA upper limits; dangerous interactions flagged." />
          <Step n={4} t="Combine" d="Brute-force search finds the highest-scoring safe combinations." />
        </div>
      </section>
    </div>
  );
}

function Step({ n, t, d }: { n: number; t: string; d: string }) {
  return (
    <div style={{ display: "flex", gap: 12, marginBottom: 14 }}>
      <div className="mono" style={{ display: "grid", placeItems: "center", width: 28, height: 28, borderRadius: 8, background: "rgba(124,92,255,0.14)", color: "var(--brand)", fontWeight: 800, flexShrink: 0 }}>{n}</div>
      <div>
        <div style={{ fontWeight: 700, fontSize: 14 }}>{t}</div>
        <div style={{ color: "var(--muted)", fontSize: 13, lineHeight: 1.5 }}>{d}</div>
      </div>
    </div>
  );
}

function BackendDown() {
  return (
    <div className="glass" style={{ padding: 28, maxWidth: 560 }}>
      <h2 style={{ fontSize: 20, fontWeight: 800, marginBottom: 8 }}>Backend not reachable</h2>
      <p style={{ color: "var(--muted)", lineHeight: 1.6 }}>Start the Python API first:</p>
      <pre className="mono" style={{ background: "#0b0d16", padding: 14, borderRadius: 10, marginTop: 12, fontSize: 13, overflowX: "auto" }}>
{`cd backend
python -m uvicorn app.main:app --reload --port 8000`}
      </pre>
    </div>
  );
}
