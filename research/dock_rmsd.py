import sys, os, math, subprocess
from rdkit import Chem
from rdkit.Chem import rdMolAlign
from rdkit import RDLogger
RDLogger.DisableLog('rdApp.*')
DIRS=["SR-17018","fentanyl","morphine","PZM21","PZM21-indep","FH210"]

def namematch_rmsd(xtal_pdb, docked_pdbqt):
    X={}
    for L in open(xtal_pdb):
        if L.startswith("HETATM") and L[76:78].strip().upper()!="H":
            X[L[12:16].strip()]=(float(L[30:38]),float(L[38:46]),float(L[46:54]))
    D={}; inmodel=False
    for L in open(docked_pdbqt):
        if L.startswith("MODEL"):
            if D: break
            inmodel=True
        elif L.startswith("ENDMDL"):
            if D: break
        elif L.startswith(("ATOM","HETATM")):
            el=L[77:79].strip().upper()
            if el in ("H","HD","HS"): continue
            D[L[12:16].strip()]=(float(L[30:38]),float(L[38:46]),float(L[46:54]))
    common=[k for k in X if k in D]
    if not common: return None,0,len(X),len(D)
    s=sum(sum((X[k][i]-D[k][i])**2 for i in range(3)) for k in common)
    return math.sqrt(s/len(common)), len(common), len(X), len(D)

def sym_rmsd(d):
    try:
        subprocess.run(["obabel",f"{d}/lig_xtal.pdb","-O",f"{d}/xtal.sdf"],
                       capture_output=True,check=True)
        subprocess.run(["obabel",f"{d}/docked.pdbqt","-O",f"{d}/pose1.sdf","-f","1","-l","1"],
                       capture_output=True,check=True)
        a=Chem.MolFromMolFile(f"{d}/xtal.sdf",removeHs=True,sanitize=False)
        b=Chem.MolFromMolFile(f"{d}/pose1.sdf",removeHs=True,sanitize=False)
        if a is None or b is None: return None
        a=Chem.RemoveHs(a,sanitize=False); b=Chem.RemoveHs(b,sanitize=False)
        if a.GetNumAtoms()!=b.GetNumAtoms(): return None
        return rdMolAlign.CalcRMS(b,a)
    except Exception as e:
        return None

print("REDOCKING VALIDATION — can the method reproduce the experimental pose?")
print("="*94)
print(f"{'system':<13}{'best score':>11}{'RMSD (name)':>13}{'RMSD (sym)':>12}{'atoms':>8}   verdict")
print("-"*94)
ok=0; tot=0
for d in DIRS:
    if not os.path.exists(f"{d}/docked.pdbqt"):
        print(f"{d:<13}{'-':>11}{'DOCKING FAILED':>13}"); continue
    sc="?"
    for L in open(f"{d}/vina.log"):
        p=L.split()
        if len(p)>=4 and p[0]=="1":
            sc=p[1]; break
    r,n,nx,nd=namematch_rmsd(f"{d}/lig_xtal.pdb",f"{d}/docked.pdbqt")
    rs=sym_rmsd(d)
    best = rs if rs is not None else r
    tot+=1
    v = "REPRODUCED" if best is not None and best<2.0 else ("partial" if best is not None and best<3.0 else "FAILED")
    if best is not None and best<2.0: ok+=1
    print(f"{d:<13}{sc:>11}{(f'{r:.2f} A' if r else '-'):>13}"
          f"{(f'{rs:.2f} A' if rs is not None else 'n/a'):>12}{n:>8}   {v}")
print("-"*94)
print(f"\nReproduced within the standard 2.0 A criterion: {ok}/{tot}")
print("RMSD (sym) is symmetry-corrected (rdkit CalcRMS); RMSD (name) matches atom")
print("names directly and so penalises equivalent ring flips. Lower is better.")
