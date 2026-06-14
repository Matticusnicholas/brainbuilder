# 🧠 BrainBuilder

**A local-first engine that mines the molecular structure of nature for safe cognitive "superstacks."**

Every natural compound (vitamins, minerals, fungi, herbs, amino acids, polyphenols) is:
1. **Analyzed with RDKit** — molecular descriptors, CNS MPO score, blood-brain-barrier heuristic.
2. **Docked against brain receptors** — AutoDock Vina / Uni-Dock (GPU) vs a panel of real PDB structures (AChE, MAO-A/B, COMT, adenosine A2A, GSK-3β, SIRT1, sigma-1, BACE1, Keap1…).
3. **Bounded by real toxicology** — doses kept under US (NIH/IOM) **and** EFSA Tolerable Upper Intake Levels, with a mechanism-interaction graph that flags serotonin syndrome, bleeding, cholinergic excess, CYP450 load, narrow-therapeutic-window minerals, and more.
4. **Combined** — a brute-force optimizer searches thousands of combinations for the highest-scoring, interaction-safe stacks.

> ⚠️ **Educational / research tool. AI-generated, may contain errors. NOT medical advice.**
> Doses are theoretical study ranges, not recommendations. Docking & Brain-Enhancement
> scores are exploratory computational heuristics — not measures of real-world efficacy.
> Consult a qualified healthcare professional before taking any supplement.

---

## Architecture

| Layer | Stack |
|---|---|
| Frontend | Next.js 16 (App Router) · Tailwind v4 · 3Dmol.js molecule viewer |
| Backend  | FastAPI · RDKit · AutoDock Vina/Uni-Dock (CUDA) |
| Data     | Curated, citation-backed JSON DB built from a parallel deep-research sweep |

```
backend/   FastAPI + RDKit (chem, safety, scoring, docking, superstack)
  data/    compounds.json · targets.json · interactions.json
frontend/  Next.js UI (overview, compounds, docking heatmap, superstack lab)
```

## Run it

### Windows — one click

```bat
setup.bat   :: first time only — installs deps, downloads AutoDock Vina, preps receptors
start.bat   :: launches backend + frontend and opens the app
```

`start.bat` also auto-runs setup on first launch if anything's missing. That's it — the app opens at **http://localhost:3000**.

### Manual (any OS)

**1. Backend** (RDKit + FastAPI):
```bash
cd backend
pip install -r requirements.txt        # rdkit already present in many envs
python -m uvicorn app.main:app --reload --port 8000
```

**2. Frontend** (in a second terminal):
```bash
cd frontend
npm install
npm run dev                            # http://localhost:3000
```

Open **http://localhost:3000**.

## GPU docking (optional, makes it real)

Out of the box the docking layer runs in **transparent heuristic mode** (clearly
labelled in the UI) so the app works with zero extra setup. To switch to real
GPU-accelerated docking on an NVIDIA card (e.g. RTX 4090):

```bash
# 1. install a CUDA docking engine on PATH: Uni-Dock or AutoDock-GPU
# 2. install ligand/receptor prep: Open Babel + Meeko
pip install meeko
# 3. fetch + prep the receptor panel
python backend/scripts/prepare_receptors.py
```

The backend auto-detects `nvidia-smi` + an engine + prepared `receptors/*.pdbqt` and
flips `mode` from `heuristic` to `real`. The combinatorial optimizer pre-computes the
compound × target affinity matrix once on the GPU and reuses it across every stack.

## Safety model

- **Dose fraction** `f = dose / min(UL_US, UL_EFSA)` → 🟢 ≤0.5, 🟡 ≤1.0, 🔴 >1.0.
- **Interaction graph**: compounds carry mechanism tags; ≥2 sharing a hazardous tag fires a rule. Serotonergic pairs and MAOI+precursor combos are hard 🔴.
- **Brain-Enhancement Score** `BES = 100·(0.35·evidence + 0.30·safety + 0.20·BBB + 0.15·docking)` — every sub-score is surfaced so the number is auditable. Evidence & safety deliberately dominate.

## Data provenance

The compound DB was built by a fan-out of research agents across medicinal fungi,
adaptogenic herbs, vitamins/minerals, amino acids/cholinergics, polyphenols, and a
toxicology + CNS-target + PDB sweep, then qualified by a lead reviewer. SMILES/CIDs
were verified live against PubChem; evidence grades (A–D) are conservative and apply
to **human cognition specifically**. Hype and safety standouts are flagged honestly.
