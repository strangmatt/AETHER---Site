"""Ligand SDF at experimental coordinates, with the basic amine PROTONATED.

Two traps this avoids:
 1. Open Babel's PDB bond perception is unreliable -> bond orders come from the
    authoritative RCSB component SMILES via AssignBondOrdersFromTemplate.
 2. RDKit returns the neutral molecule. The piperidine/aliphatic amine is
    protonated at pH 7.4 and that cation IS the Asp149 salt bridge. Leaving it
    neutral silently destroys the one interaction the simulation is about.
Verification: the protonated nitrogen must be the atom closest to the Asp149
carboxylate in the experimental structure.
"""
import sys, json, math, urllib.request
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit import RDLogger
RDLogger.DisableLog('rdApp.*')
BASIC = Chem.MolFromSmarts("[NX3;H0;!$(N-C=O);!$(N-[a]);!$([N+]);$(N(-[CX4])(-[CX4])-[CX4])]")

def rcsb(comp):
    d=json.load(urllib.request.urlopen(f"https://data.rcsb.org/rest/v1/core/chemcomp/{comp}",timeout=30))
    return d["rcsb_chem_comp_descriptor"]["SMILES"], d["chem_comp"]["name"]

def nearest_asp(pdb_path, chain, lig_pts):
    """Find the Asp3.32 equivalent by geometry, not by assuming a residue number.
    7SCG numbers it Asp147 and 8EFL Asp149 -- hardcoding either is a trap."""
    best=(1e9,None)
    for l in open(pdb_path):
        if l.startswith("ATOM  ") and l[21]==chain and l[17:20].strip()=="ASP" \
           and l[12:16].strip() in ("OD1","OD2"):
            p=(float(l[30:38]),float(l[38:46]),float(l[46:54]))
            d=min(math.dist(p,q) for q in lig_pts)
            if d<best[0]: best=(d,int(l[22:26]))
    return best[1]

def build(pdb_path, comp, chain, asp_resi, out_sdf, tag):
    smi,name=rcsb(comp)
    lines=[l for l in open(pdb_path) if l.startswith("HETATM") and l[17:20].strip()==comp and l[21]==chain]
    raw=Chem.MolFromPDBBlock("".join(lines)+"END\n", removeHs=False, sanitize=False)
    m=AllChem.AssignBondOrdersFromTemplate(Chem.MolFromSmiles(smi), raw)
    Chem.SanitizeMol(m)
    # --- protonate the basic amine ---
    hits=m.GetSubstructMatches(BASIC)
    if len(hits)!=1:
        print(f"  !! expected exactly one basic amine, found {len(hits)} -> CHECK MANUALLY")
    rw=Chem.RWMol(m)
    prot_idx=None
    for (i,) in hits:
        rw.GetAtomWithIdx(i).SetFormalCharge(1)
        rw.GetAtomWithIdx(i).SetNumExplicitHs(1)
        prot_idx=i
    m=rw.GetMol(); Chem.SanitizeMol(m)
    # --- verify against the experimental salt bridge ---
    ligpts=[(float(l[30:38]),float(l[38:46]),float(l[46:54])) for l in lines]
    if asp_resi is None:
        asp_resi=nearest_asp(pdb_path, chain, ligpts)
        print(f"    (Asp3.32 located by geometry: Asp{asp_resi})")
    asp=[(float(l[30:38]),float(l[38:46]),float(l[46:54])) for l in open(pdb_path)
         if l.startswith("ATOM  ") and l[21]==chain and int(l[22:26])==asp_resi
         and l[12:16].strip() in ("OD1","OD2")]
    conf=m.GetConformer()
    best=(1e9,None)
    for a in m.GetAtoms():
        if a.GetSymbol()!="N": continue
        p=conf.GetAtomPosition(a.GetIdx())
        d=min(math.dist((p.x,p.y,p.z),o) for o in asp)
        pdbname=a.GetPDBResidueInfo().GetName().strip() if a.GetPDBResidueInfo() else f"idx{a.GetIdx()}"
        chg=a.GetFormalCharge()
        print(f"    N {pdbname:<5} charge {chg:+d}  {d:5.2f} A from Asp{asp_resi} carboxylate"
              + ("   <-- protonated" if a.GetIdx()==prot_idx else ""))
        if d<best[0]: best=(d,a.GetIdx())
    ok = best[1]==prot_idx
    print(f"    VERIFY: protonated N is the closest N to Asp{asp_resi}? {'YES' if ok else 'NO -- WRONG ATOM'}")
    m=Chem.AddHs(m, addCoords=True)
    Chem.MolToMolFile(m, out_sdf)
    print(f"    {Chem.rdMolDescriptors.CalcMolFormula(m)}  net charge {Chem.GetFormalCharge(m):+d}"
          f"  -> {out_sdf}")
    return ok

if __name__=="__main__":
    allok=True
    for pdb,comp,ch,asp,tag in (("8EFL","WH9","M",None,"SR-17018"),("7SCG","8RI","D",None,"FH210")):
        print(f"{tag}:")
        allok &= build(f"mor/{pdb}.pdb", comp, ch, asp, f"lig_{tag}.sdf", tag)
        print()
    print("ALL VERIFIED" if allok else "SOMETHING IS WRONG -- do not run MD")
