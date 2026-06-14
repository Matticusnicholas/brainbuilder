"""Fetch + prepare the CNS docking-target panel for AutoDock Vina / Uni-Dock.

For each ship target in data/targets.json this:
  1. downloads the PDB from RCSB,
  2. auto-detects the co-crystal ligand (largest non-water/non-additive HETATM residue,
     from one chain) to define the binding pocket,
  3. splits out the protein, runs Meeko's mk_prepare_receptor to emit <ID>.pdbqt,
  4. writes a tight Vina box (<ID>.box.txt) centred on the ligand.

Requires: meeko + gemmi + prody (pip). Run:  python scripts/prepare_receptors.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "..", "data", "targets.json")
RECEPTORS = os.path.join(HERE, "..", "receptors")
RAW = os.path.join(RECEPTORS, "raw")

# HETATM residue names that are NOT the ligand of interest
EXCLUDE = {
    "HOH", "WAT", "DOD",                                  # water
    "NAG", "FUC", "MAN", "BMA", "GAL", "GLC", "FUL",      # sugars
    "EDO", "GOL", "PEG", "PG4", "PGE", "1PE", "DMS",      # cryo/buffer
    "NO3", "SO4", "PO4", "ACT", "FMT", "CL", "NA", "K",   # ions/small
    "MG", "ZN", "CA", "MN", "FE", "CD", "NI", "IOD", "BR",
    "FAD", "NAD", "NAP", "ADP", "ATP", "FMN",            # large cofactors (keep box on drug, not cofactor)
    "TRS", "EPE", "MES", "BME", "CSO", "CME", "ACE", "NH2",
    # lipids / detergents / cholesterol (common in GPCR & membrane-protein crystals)
    "OLA", "OLB", "OLC", "MC3", "LFA", "MYR", "PLM", "STE", "PEF",
    "D10", "LDA", "LMT", "LMN", "DDQ", "F09", "1PG", "P6G", "P33",
    "CLR", "Y01", "CHL", "PGW", "PTY", "PEE", "PC1", "HP6", "9PE",
    "SOG", "BOG", "BNG", "JEF", "UNL", "UNK",
}


def have(tool: str) -> bool:
    from shutil import which
    return which(tool) is not None


def download(pdb_id: str) -> str | None:
    os.makedirs(RAW, exist_ok=True)
    dest = os.path.join(RAW, f"{pdb_id}.pdb")
    if os.path.isfile(dest):
        return dest
    try:
        urllib.request.urlretrieve(f"https://files.rcsb.org/download/{pdb_id}.pdb", dest)
        return dest
    except Exception as e:
        print(f"  ! download failed: {e}")
        return None


def detect_ligand(pdb_path: str):
    """Return (resname, chain) of the best co-crystal ligand. Scores SINGLE residue
    instances (resname+chain+resseq) so multiple lipid copies don't merge, and prefers
    drug-sized ligands (~8-70 atoms)."""
    counts: dict = {}
    for l in open(pdb_path):
        if l.startswith("HETATM"):
            res, chain, seq = l[17:20].strip(), l[21], l[22:27].strip()
            if res in EXCLUDE or len(res) < 2:
                continue
            counts[(res, chain, seq)] = counts.get((res, chain, seq), 0) + 1
    if not counts:
        return None
    # prefer instances within a drug-like size window, else the largest available
    drug = {k: v for k, v in counts.items() if 8 <= v <= 70}
    pool = drug or counts
    (res, chain, seq), n = max(pool.items(), key=lambda kv: kv[1])
    return res, chain, seq, n


def split(pdb_path: str, lig_res: str, lig_chain: str, lig_seq: str):
    prot, lig = [], []
    for l in open(pdb_path):
        if l.startswith(("ATOM", "TER")):
            prot.append(l)
        elif l.startswith("HETATM") and l[17:20].strip() == lig_res and l[21] == lig_chain and l[22:27].strip() == lig_seq:
            lig.append(l)
    prot.append("END\n"); lig.append("END\n")
    base = os.path.splitext(pdb_path)[0]
    pp, lp = base + "_protein.pdb", base + f"_{lig_res}.pdb"
    open(pp, "w").writelines(prot)
    open(lp, "w").writelines(lig)
    return pp, lp


def box_from_ligand(lig_pdb: str, pad: float = 6.0, min_s: float = 20.0, max_s: float = 26.0):
    xs, ys, zs = [], [], []
    for l in open(lig_pdb):
        if l.startswith("HETATM"):
            xs.append(float(l[30:38])); ys.append(float(l[38:46])); zs.append(float(l[46:54]))
    cx, cy, cz = sum(xs) / len(xs), sum(ys) / len(ys), sum(zs) / len(zs)
    def span(v):
        return max(min_s, min(max_s, (max(v) - min(v)) + 2 * pad))
    return cx, cy, cz, span(xs), span(ys), span(zs)


def prepare(target: dict) -> bool:
    tid, pdb_id = target["id"], target["pdb"]
    print(f"[{tid}] {target['name']} — PDB {pdb_id}")
    raw = download(pdb_id)
    if not raw:
        return False
    det = detect_ligand(raw)
    if not det:
        print("  ! no co-crystal ligand detected; skipping (define box manually)")
        return False
    res, chain, seq, n = det
    print(f"  ligand {res} (chain {chain}, res {seq}, {n} atoms)")
    pp, lp = split(raw, res, chain, seq)
    cx, cy, cz, sx, sy, sz = box_from_ligand(lp)
    with open(os.path.join(RECEPTORS, f"{tid}.box.txt"), "w") as f:
        f.write(f"center_x = {cx:.3f}\ncenter_y = {cy:.3f}\ncenter_z = {cz:.3f}\n"
                f"size_x = {sx:.3f}\nsize_y = {sy:.3f}\nsize_z = {sz:.3f}\n")
    out_pdbqt = os.path.join(RECEPTORS, f"{tid}.pdbqt")
    cmd = ["mk_prepare_receptor", "--read_pdb", pp, "-o", os.path.join(RECEPTORS, tid),
           "-p", out_pdbqt, "--default_altloc", "A", "-a"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.isfile(out_pdbqt):
        print(f"  OK -> {tid}.pdbqt + box")
        return True
    print("  ! receptor prep failed:")
    print("   ", (r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else "unknown")
    return False


def main() -> int:
    os.makedirs(RECEPTORS, exist_ok=True)
    if not have("mk_prepare_receptor"):
        print("Meeko not found. Install with: pip install meeko gemmi prody")
        return 1
    with open(DATA, encoding="utf-8") as f:
        targets = [t for t in json.load(f)["targets"] if t.get("ship")]
    ok = sum(prepare(t) for t in targets)
    print(f"\nPrepared {ok}/{len(targets)} receptors -> {os.path.abspath(RECEPTORS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
