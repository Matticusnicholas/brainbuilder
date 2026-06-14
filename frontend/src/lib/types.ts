export type Flag = "green" | "yellow" | "red";

export interface Dose {
  min: number;
  max: number;
  typical: number;
  unit: string;
}

export interface Safety {
  ul_us: number | null;
  ul_efsa: number | null;
  ld50?: string;
  noael?: string;
  unit?: string;
  flags: string[];
}

export interface CnsMpo {
  score: number;
  max: number;
  cns_likely: boolean;
  components: Record<string, number>;
  pka_note: string;
}

export interface ChemBundle {
  descriptors: Record<string, number>;
  cns_mpo: CnsMpo;
  bbb: { score: number; rules: Record<string, boolean>; verdict: string };
}

export interface Compound {
  id: string;
  name: string;
  category: string;
  bioactive: string;
  cid: number | null;
  smiles: string | null;
  mechanism: string;
  targets: string[];
  benefit: string;
  dose: Dose;
  safety: Safety;
  mechanism_tags: string[];
  evidence_grade: "A" | "B" | "C" | "D";
  dockable: boolean;
  citations: string[];
  summary?: string;
  sources?: string;
  chem?: ChemBundle | null;
  safe_max?: number | null;
  dose_fraction?: { fraction: number | null; flag: Flag; note: string; safe_max: number | null };
  docking?: { best_affinity: number | null; per_target: Record<string, { affinity: number | null; engine: string }> };
}

export interface Target {
  id: string;
  name: string;
  gene: string;
  role: string;
  pdb: string;
  resolution: number;
  reference_ligand: string;
  tractability: string;
  ship: boolean;
}

export interface StackResult {
  members: string[];
  group_bes: number;
  synergy_multiplier: number;
  safety: {
    overall_flag: Flag;
    safety_score: number;
    per_compound: { id: string; name: string; fraction: number | null; flag: Flag; note: string; safe_max: number | null }[];
    interactions: { id: string; severity: Flag; title: string; detail: string }[];
    caffeine_mg: number;
  };
  per_compound: {
    id: string;
    name: string;
    bes: number;
    subscores: { evidence: number; safety: number; bbb: number; docking: number };
  }[];
  doses: Record<string, { dose: number | null; unit: string | null }>;
}

export interface Capabilities {
  gpu: boolean;
  engine: string | null;
  prepared_receptors: string[];
  mode: "real" | "heuristic";
}
