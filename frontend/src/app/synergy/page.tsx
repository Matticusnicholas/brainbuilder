"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

type Graph = Awaited<ReturnType<typeof api.synergyGraph>>;

const CAT_COLOR: Record<string, string> = {
  "amino-cholinergic": "#36d0ff",
  herb: "#2ee6a6",
  fungi: "#ffcb47",
  polyphenol: "#c98bff",
  vitamin: "#ff8f6b",
  mineral: "#7c9bff",
};

interface Node { id: string; name: string; category: string; grade: string; x: number; y: number; vx: number; vy: number; }

export default function Synergy() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [g, setG] = useState<Graph | null>(null);
  const [hover, setHover] = useState<string | null>(null);
  const stateRef = useRef<{ nodes: Node[]; edges: Graph["edges"] }>({ nodes: [], edges: [] });

  useEffect(() => { api.synergyGraph().then(setG).catch(() => {}); }, []);

  useEffect(() => {
    if (!g || !canvasRef.current) return;
    const canvas = canvasRef.current;
    const W = canvas.width, H = canvas.height;
    // seed nodes on a circle by category
    const nodes: Node[] = g.nodes.map((n, i) => {
      const a = (i / g.nodes.length) * Math.PI * 2;
      return { ...n, x: W / 2 + Math.cos(a) * 220, y: H / 2 + Math.sin(a) * 220, vx: 0, vy: 0 };
    });
    const idx = new Map(nodes.map((n, i) => [n.id, i]));
    stateRef.current = { nodes, edges: g.edges };

    let raf = 0, ticks = 0;
    const step = () => {
      ticks++;
      // repulsion
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          let dx = nodes[i].x - nodes[j].x, dy = nodes[i].y - nodes[j].y;
          let d2 = dx * dx + dy * dy + 0.01; const d = Math.sqrt(d2);
          const f = 1800 / d2;
          dx /= d; dy /= d;
          nodes[i].vx += dx * f; nodes[i].vy += dy * f;
          nodes[j].vx -= dx * f; nodes[j].vy -= dy * f;
        }
      }
      // springs (edges)
      for (const e of g.edges) {
        const a = nodes[idx.get(e.source)!], b = nodes[idx.get(e.target)!];
        if (!a || !b) continue;
        let dx = b.x - a.x, dy = b.y - a.y; const d = Math.sqrt(dx * dx + dy * dy) + 0.01;
        const target = e.type === "synergy" ? 90 : 150;
        const f = (d - target) * 0.01;
        dx /= d; dy /= d;
        a.vx += dx * f; a.vy += dy * f; b.vx -= dx * f; b.vy -= dy * f;
      }
      // centering + integrate
      for (const n of nodes) {
        n.vx += (W / 2 - n.x) * 0.002; n.vy += (H / 2 - n.y) * 0.002;
        n.vx *= 0.85; n.vy *= 0.85;
        n.x += n.vx; n.y += n.vy;
      }
      draw();
      if (ticks < 400) raf = requestAnimationFrame(step);
    };

    const draw = () => {
      const ctx = canvas.getContext("2d")!;
      ctx.clearRect(0, 0, W, H);
      // edges
      for (const e of g.edges) {
        const a = nodes[idx.get(e.source)!], b = nodes[idx.get(e.target)!];
        if (!a || !b) continue;
        const hot = hover && (e.source === hover || e.target === hover);
        ctx.strokeStyle = e.type === "synergy" ? `rgba(46,230,166,${hot ? 0.9 : 0.32})`
          : e.severity === "red" ? `rgba(255,84,112,${hot ? 0.95 : 0.34})` : `rgba(255,203,71,${hot ? 0.9 : 0.22})`;
        ctx.lineWidth = e.type === "synergy" ? (hot ? 3 : 1.8) : (hot ? 2.4 : 1);
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
      }
      // nodes
      for (const n of nodes) {
        const hot = hover === n.id;
        ctx.beginPath();
        ctx.arc(n.x, n.y, hot ? 9 : 6, 0, Math.PI * 2);
        ctx.fillStyle = CAT_COLOR[n.category] ?? "#8b93ab";
        ctx.globalAlpha = hover && !hot ? 0.5 : 1;
        ctx.fill();
        ctx.globalAlpha = 1;
        if (hot || n.grade === "A") {
          ctx.fillStyle = "#e8ebf5"; ctx.font = "600 12px sans-serif"; ctx.textAlign = "center";
          ctx.fillText(n.name, n.x, n.y - 12);
        }
      }
    };

    raf = requestAnimationFrame(step);

    const onMove = (ev: MouseEvent) => {
      const r = canvas.getBoundingClientRect();
      const mx = (ev.clientX - r.left) * (W / r.width), my = (ev.clientY - r.top) * (H / r.height);
      let best: string | null = null, bd = 16 * 16;
      for (const n of nodes) { const d = (n.x - mx) ** 2 + (n.y - my) ** 2; if (d < bd) { bd = d; best = n.id; } }
      setHover(best); draw();
    };
    canvas.addEventListener("mousemove", onMove);
    return () => { cancelAnimationFrame(raf); canvas.removeEventListener("mousemove", onMove); };
  }, [g, hover]);

  return (
    <div>
      <h1 style={{ fontSize: 30, fontWeight: 900, letterSpacing: -0.6, marginBottom: 4 }}>Synergy & Interaction Graph</h1>
      <p style={{ color: "var(--muted)", marginBottom: 14 }}>
        Every compound, wired by relationship. <b style={{ color: "var(--green)" }}>Green</b> = documented synergy ·
        <b style={{ color: "var(--yellow)" }}> yellow</b> / <b style={{ color: "var(--red)" }}>red</b> = interaction risk from the safety engine.
      </p>
      <div style={{ display: "flex", gap: 18, flexWrap: "wrap", marginBottom: 14 }}>
        {Object.entries(CAT_COLOR).map(([k, v]) => (
          <span key={k} style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: "var(--muted)" }}>
            <span style={{ width: 10, height: 10, borderRadius: 99, background: v, display: "inline-block" }} /> {k}
          </span>
        ))}
        {g && <span style={{ marginLeft: "auto", fontSize: 12, color: "var(--muted)" }} className="mono">{g.counts.synergy} synergies · {g.counts.risk} risk links</span>}
      </div>
      <div className="glass" style={{ padding: 8 }}>
        <canvas ref={canvasRef} width={1100} height={620} style={{ width: "100%", height: "auto", display: "block", borderRadius: 12, cursor: "crosshair" }} />
      </div>
      {hover && g && (
        <div className="glass" style={{ padding: 14, marginTop: 12 }}>
          <b>{g.nodes.find((n) => n.id === hover)?.name}</b>
          <span style={{ color: "var(--muted)", marginLeft: 8, fontSize: 13 }}>
            {g.edges.filter((e) => e.source === hover || e.target === hover).map((e) => {
              const other = e.source === hover ? e.target : e.source;
              const on = g.nodes.find((n) => n.id === other)?.name;
              return `${e.type === "synergy" ? "🟢" : e.severity === "red" ? "🔴" : "🟡"} ${on}`;
            }).join("   ") || "no links"}
          </span>
        </div>
      )}
    </div>
  );
}
