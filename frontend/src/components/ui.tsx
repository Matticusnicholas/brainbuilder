import type { Flag } from "@/lib/types";

const FLAG_STYLES: Record<Flag, { bg: string; fg: string; label: string }> = {
  green: { bg: "rgba(46,230,166,0.12)", fg: "var(--green)", label: "SAFE" },
  yellow: { bg: "rgba(255,203,71,0.12)", fg: "var(--yellow)", label: "CAUTION" },
  red: { bg: "rgba(255,84,112,0.14)", fg: "var(--red)", label: "UNSAFE" },
};

export function FlagPill({ flag, text }: { flag: Flag; text?: string }) {
  const s = FLAG_STYLES[flag];
  return (
    <span
      className="mono"
      style={{
        background: s.bg, color: s.fg, padding: "3px 10px", borderRadius: 999,
        fontSize: 11, fontWeight: 700, letterSpacing: 0.5,
        border: `1px solid ${s.fg}33`,
      }}
    >
      {text ?? s.label}
    </span>
  );
}

const GRADE_COLOR: Record<string, string> = {
  A: "var(--green)", B: "var(--brand2)", C: "var(--yellow)", D: "var(--muted)",
};

export function GradeBadge({ grade }: { grade: string }) {
  return (
    <span
      title={`Evidence grade ${grade}`}
      style={{
        display: "inline-grid", placeItems: "center", width: 26, height: 26,
        borderRadius: 8, fontWeight: 800, fontSize: 13,
        color: GRADE_COLOR[grade] ?? "var(--muted)",
        border: `1px solid ${GRADE_COLOR[grade] ?? "var(--muted)"}44`,
        background: `${GRADE_COLOR[grade] ?? "var(--muted)"}14`,
      }}
    >
      {grade}
    </span>
  );
}

export function Stat({ label, value, sub }: { label: string; value: React.ReactNode; sub?: string }) {
  return (
    <div className="glass" style={{ padding: 16 }}>
      <div style={{ color: "var(--muted)", fontSize: 12, textTransform: "uppercase", letterSpacing: 1 }}>{label}</div>
      <div style={{ fontSize: 26, fontWeight: 800, marginTop: 4 }}>{value}</div>
      {sub && <div style={{ color: "var(--muted)", fontSize: 12, marginTop: 2 }}>{sub}</div>}
    </div>
  );
}

export function Bar({ value, max = 1, color = "var(--brand)" }: { value: number; max?: number; color?: string }) {
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div style={{ background: "#1c2032", borderRadius: 6, height: 8, overflow: "hidden" }}>
      <div style={{ width: `${pct}%`, height: "100%", background: color, borderRadius: 6, transition: "width .4s ease" }} />
    </div>
  );
}

/** Turn a free-text citation into a clickable link. Prefers a direct PMID / PMC / DOI;
 * otherwise falls back to a PubMed search of the citation text so it's always clickable. */
export function CitationLink({ text }: { text: string }) {
  let href: string | null = null;
  let direct = true;
  const pmc = text.match(/PMC(\d+)/i);
  const pmid = text.match(/PMID\s*:?\s*(\d+)/i);
  const doi = text.match(/(10\.\d{4,9}\/[^\s,"]+)/);
  if (pmid) href = `https://pubmed.ncbi.nlm.nih.gov/${pmid[1]}/`;
  else if (pmc) href = `https://www.ncbi.nlm.nih.gov/pmc/articles/PMC${pmc[1]}/`;
  else if (doi) href = `https://doi.org/${doi[1]}`;
  else {
    // strip trailing identifiers/volume noise, search PubMed for the rest
    const q = text.replace(/PMID.*$/i, "").replace(/doi.*$/i, "").trim();
    href = `https://pubmed.ncbi.nlm.nih.gov/?term=${encodeURIComponent(q || text)}`;
    direct = false;
  }
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className="mono"
       title={direct ? "Open the paper" : "Search PubMed for this study"}
       style={{ fontSize: 11.5, color: direct ? "var(--brand2)" : "#9fb0d8", textDecoration: "none" }}>
      {text} {direct ? "↗" : "🔎"}
    </a>
  );
}

export function CategoryTag({ category }: { category: string }) {
  return (
    <span className="mono" style={{ fontSize: 11, color: "var(--muted)", textTransform: "uppercase", letterSpacing: 1 }}>
      {category}
    </span>
  );
}
