"use client";
import { useEffect, useState } from "react";

const TEXT =
  "BrainBuilder is an educational & research tool. It is AI-generated and may contain errors. " +
  "Nothing here is medical advice. Doses shown are theoretical study ranges, not recommendations. " +
  "Supplements can interact with medications and health conditions, and individual responses vary. " +
  "Docking and Brain-Enhancement scores are exploratory computational heuristics — not measures of real-world efficacy. " +
  "Always consult a qualified healthcare professional before taking any supplement.";

export function DisclaimerGate() {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (typeof window !== "undefined" && !localStorage.getItem("bb_disclaimer_ack")) {
      setOpen(true);
    }
  }, []);
  if (!open) return null;
  return (
    <div style={{ position: "fixed", inset: 0, zIndex: 100, background: "rgba(3,4,9,0.8)", backdropFilter: "blur(6px)", display: "grid", placeItems: "center", padding: 20 }}>
      <div className="glass" style={{ maxWidth: 540, padding: 28 }}>
        <div style={{ fontSize: 20, fontWeight: 800, marginBottom: 10 }}>⚠️ Read before you explore</div>
        <p style={{ color: "var(--muted)", lineHeight: 1.6, fontSize: 14 }}>{TEXT}</p>
        <button
          className="btn btn-brand"
          style={{ marginTop: 20, width: "100%", justifyContent: "center" }}
          onClick={() => {
            localStorage.setItem("bb_disclaimer_ack", "1");
            setOpen(false);
          }}
        >
          I understand — this is not medical advice
        </button>
      </div>
    </div>
  );
}

export function DisclaimerBar() {
  return (
    <div style={{ background: "rgba(255,84,112,0.08)", borderBottom: "1px solid rgba(255,84,112,0.2)", padding: "7px 20px", textAlign: "center", fontSize: 12, color: "#ffb3c0" }}>
      ⚠️ Educational tool · AI-generated, may contain errors · <b>not medical advice</b> · scores are computational heuristics, not efficacy claims · consult a professional.
    </div>
  );
}
