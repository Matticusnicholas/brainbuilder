"use client";
import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { MoleculeViewer } from "@/components/MoleculeViewer";
import { Bar, CategoryTag, CitationLink, FlagPill, GradeBadge } from "@/components/ui";
import type { Compound } from "@/lib/types";

const CATS = ["all", "amino-cholinergic", "herb", "fungi", "polyphenol", "vitamin", "mineral"];

export default function Compounds() {
  const [all, setAll] = useState<Compound[]>([]);
  const [cat, setCat] = useState("all");
  const [sel, setSel] = useState<Compound | null>(null);
  const [detail, setDetail] = useState<Compound | null>(null);

  useEffect(() => {
    api.compounds().then((r) => { setAll(r.compounds); setSel(r.compounds[0]); });
  }, []);

  useEffect(() => {
    if (!sel) return;
    setDetail(null);
    api.compound(sel.id).then(setDetail).catch(() => setDetail(sel));
  }, [sel]);

  const list = useMemo(() => (cat === "all" ? all : all.filter((c) => c.category === cat)), [all, cat]);

  return (
    <div>
      <h1 style={{ fontSize: 30, fontWeight: 900, letterSpacing: -0.6, marginBottom: 4 }}>Compound Explorer</h1>
      <p style={{ color: "var(--muted)", marginBottom: 18 }}>{all.length} natural compounds · molecular structure, brain-penetration, docking & safety.</p>

      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 18 }}>
        {CATS.map((c) => (
          <button key={c} className="btn" onClick={() => setCat(c)} style={cat === c ? { borderColor: "var(--brand)", color: "white" } : {}}>{c}</button>
        ))}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "300px 1fr", gap: 18 }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 8, maxHeight: 720, overflowY: "auto", paddingRight: 4 }}>
          {list.map((c) => (
            <button key={c.id} onClick={() => setSel(c)} className="glass card-hover" style={{ textAlign: "left", padding: 12, cursor: "pointer", borderColor: sel?.id === c.id ? "var(--brand)" : "var(--border)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontWeight: 700, fontSize: 14 }}>{c.name}</span>
                <GradeBadge grade={c.evidence_grade} />
              </div>
              <div style={{ marginTop: 4 }}><CategoryTag category={c.category} /></div>
            </button>
          ))}
        </div>

        {detail && <Detail c={detail} />}
        {!detail && sel && <div className="glass" style={{ padding: 24, color: "var(--muted)" }}>Loading {sel.name}…</div>}
      </div>
    </div>
  );
}

function Detail({ c }: { c: Compound }) {
  const chem = c.chem;
  const d = chem?.descriptors;
  const best = c.docking?.best_affinity;
  return (
    <div className="glass" style={{ padding: 24 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 4 }}>
        <div>
          <h2 style={{ fontSize: 24, fontWeight: 900 }}>{c.name}</h2>
          <div style={{ color: "var(--muted)", fontSize: 13 }}>{c.bioactive}</div>
        </div>
        <FlagPill flag={c.dose_fraction?.flag ?? "green"} text={`dose ${c.dose_fraction?.flag ?? "—"}`} />
      </div>

      {/* friendly plain-English explainer + where it comes from in nature */}
      {c.summary && (
        <div style={{ marginTop: 14, padding: 16, borderRadius: 12, background: "rgba(54,208,255,0.06)", border: "1px solid rgba(54,208,255,0.18)" }}>
          <div style={{ fontSize: 15, lineHeight: 1.55, color: "#dfe5f5" }}>{c.summary}</div>
          {c.sources && (
            <div style={{ marginTop: 10, display: "flex", gap: 8, alignItems: "flex-start" }}>
              <span style={{ fontSize: 16 }}>🌿</span>
              <div>
                <span style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase", letterSpacing: 1, fontWeight: 700 }}>Found naturally in</span>
                <div style={{ fontSize: 13.5, color: "#cdd3e6", marginTop: 2 }}>{c.sources}</div>
              </div>
            </div>
          )}
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18, marginTop: 16 }}>
        <MoleculeViewer cid={c.dockable ? c.cid : null} />
        <div>
          <SectionLabel>Brain-penetration</SectionLabel>
          {chem ? (
            <>
              <Metric label="CNS MPO" value={`${chem.cns_mpo.score} / 6`} hint={chem.cns_mpo.cns_likely ? "likely CNS-penetrant" : "borderline"} bar={chem.cns_mpo.score / 6} color={chem.cns_mpo.cns_likely ? "var(--green)" : "var(--yellow)"} />
              <Metric label="BBB heuristic" value={chem.bbb.verdict} bar={chem.bbb.score} color={chem.bbb.verdict === "likely" ? "var(--green)" : "var(--yellow)"} />
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8, marginTop: 10 }}>
                <Mini label="MW" v={d?.mw} />
                <Mini label="cLogP" v={d?.clogp} />
                <Mini label="TPSA" v={d?.tpsa} />
                <Mini label="HBD" v={d?.hbd} />
                <Mini label="HBA" v={d?.hba} />
                <Mini label="RotB" v={d?.rotatable_bonds} />
              </div>
            </>
          ) : (
            <div style={{ color: "var(--muted)", fontSize: 13 }}>No discrete structure — mixture, bare ion, or in-situ cofactor. Not docked.</div>
          )}
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18, marginTop: 18 }}>
        <div>
          <SectionLabel>Mechanism</SectionLabel>
          <p style={{ fontSize: 14, color: "#cdd3e6", lineHeight: 1.55 }}>{c.mechanism}</p>
          <div style={{ marginTop: 8 }}><SectionLabel>Cognitive benefit</SectionLabel></div>
          <p style={{ fontSize: 14, color: "#cdd3e6", lineHeight: 1.55 }}>{c.benefit}</p>
          {best != null && (
            <div style={{ marginTop: 10 }}>
              <SectionLabel>Best docking affinity</SectionLabel>
              <div className="mono" style={{ fontSize: 22, fontWeight: 800, color: "var(--brand2)" }}>{best} <span style={{ fontSize: 13, color: "var(--muted)" }}>kcal/mol</span></div>
            </div>
          )}
        </div>
        <div>
          <SectionLabel>Dose & safety</SectionLabel>
          <div style={{ fontSize: 14 }}>
            Typical <b>{c.dose.typical} {c.dose.unit}</b> · range {c.dose.min}–{c.dose.max}
          </div>
          <div style={{ fontSize: 13, color: "var(--muted)", marginTop: 4 }}>
            UL: US {c.safety.ul_us ?? "—"} · EFSA {c.safety.ul_efsa ?? "—"} {c.safety.unit ? `(${c.safety.unit})` : ""}
          </div>
          <div style={{ marginTop: 8, display: "flex", flexDirection: "column", gap: 6 }}>
            {c.safety.flags.map((f, i) => (
              <div key={i} style={{ fontSize: 12.5, color: /HEPATO|CRISIS|SEROTONIN|NARROW|MICROGRAM|TOXIC|BRADY|HYPERTENS|poisoning|CONTRA/i.test(f) ? "var(--red)" : "var(--muted)", lineHeight: 1.4 }}>
                • {f}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div style={{ marginTop: 16, paddingTop: 14, borderTop: "1px solid var(--border)" }}>
        <SectionLabel>Research & citations</SectionLabel>
        {c.citations.map((cit, i) => (
          <div key={i} style={{ marginTop: 3 }}><CitationLink text={cit} /></div>
        ))}
      </div>
    </div>
  );
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return <div style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase", letterSpacing: 1.2, fontWeight: 700, marginBottom: 6 }}>{children}</div>;
}
function Metric({ label, value, hint, bar, color }: { label: string; value: React.ReactNode; hint?: string; bar: number; color: string }) {
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 4 }}>
        <span style={{ color: "var(--muted)" }}>{label}</span>
        <span style={{ fontWeight: 700 }}>{value} {hint && <span style={{ color: "var(--muted)", fontWeight: 400, fontSize: 11 }}>· {hint}</span>}</span>
      </div>
      <Bar value={bar} color={color} />
    </div>
  );
}
function Mini({ label, v }: { label: string; v?: number }) {
  return (
    <div style={{ background: "#0d0f1a", border: "1px solid var(--border)", borderRadius: 8, padding: "6px 8px" }}>
      <div style={{ fontSize: 10, color: "var(--muted)", textTransform: "uppercase" }}>{label}</div>
      <div className="mono" style={{ fontWeight: 700, fontSize: 14 }}>{v ?? "—"}</div>
    </div>
  );
}
