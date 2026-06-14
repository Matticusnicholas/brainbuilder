"use client";
import { useEffect, useRef, useState } from "react";

declare global {
  interface Window {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    $3Dmol?: any;
  }
}

let scriptPromise: Promise<void> | null = null;
function load3Dmol(): Promise<void> {
  if (typeof window === "undefined") return Promise.resolve();
  if (window.$3Dmol) return Promise.resolve();
  if (scriptPromise) return scriptPromise;
  scriptPromise = new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://3Dmol.org/build/3Dmol-min.js";
    s.async = true;
    s.onload = () => resolve();
    s.onerror = () => reject(new Error("Failed to load 3Dmol.js"));
    document.head.appendChild(s);
  });
  return scriptPromise;
}

export function MoleculeViewer({ cid, height = 320 }: { cid: number | null; height?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState<"loading" | "ok" | "error">("loading");

  useEffect(() => {
    let cancelled = false;
    if (!cid || !ref.current) {
      setStatus("error");
      return;
    }
    setStatus("loading");
    load3Dmol()
      .then(() => {
        if (cancelled || !ref.current || !window.$3Dmol) return;
        ref.current.innerHTML = "";
        const viewer = window.$3Dmol.createViewer(ref.current, { backgroundColor: "#0b0d16" });
        const url = `https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/${cid}/SDF?record_type=3d`;
        fetch(url)
          .then((r) => (r.ok ? r.text() : Promise.reject()))
          .then((sdf) => {
            if (cancelled) return;
            viewer.addModel(sdf, "sdf");
            viewer.setStyle({}, { stick: { radius: 0.16, colorscheme: "cyanCarbon" }, sphere: { scale: 0.26 } });
            viewer.zoomTo();
            viewer.spin("y", 0.4);
            viewer.render();
            setStatus("ok");
          })
          .catch(() => !cancelled && setStatus("error"));
      })
      .catch(() => !cancelled && setStatus("error"));
    return () => {
      cancelled = true;
    };
  }, [cid]);

  return (
    <div style={{ position: "relative", width: "100%", height, borderRadius: 14, overflow: "hidden", background: "#0b0d16", border: "1px solid var(--border)" }}>
      <div ref={ref} style={{ position: "absolute", inset: 0 }} />
      {status !== "ok" && (
        <div style={{ position: "absolute", inset: 0, display: "grid", placeItems: "center", color: "var(--muted)", fontSize: 13 }}>
          {status === "loading" ? "Rendering 3D structure…" : (cid ? "3D structure unavailable" : "No discrete structure (mixture / ion)")}
        </div>
      )}
      {status === "ok" && (
        <div className="mono" style={{ position: "absolute", bottom: 8, right: 10, fontSize: 10, color: "var(--muted)" }}>
          drag to rotate · PubChem CID {cid}
        </div>
      )}
    </div>
  );
}
