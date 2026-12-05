import math
from rdkit import Chem
from rdkit.Chem import AllChem, rdMolTransforms as rmt
from rdkit import RDLogger
RDLogger.DisableLog('rdApp.*')
SR17="Clc1ccc(CN2CCC(CC2)N3C(=O)Nc4cc(Cl)c(Cl)cc34)cc1"
DECL="c1ccc(CN2CCC(CC2)N3C(=O)Nc4cc(Cl)c(Cl)cc34)cc1"
NAKED="c1ccc(CN2CCC(CC2)N3C(=O)Nc4ccccc34)cc1"
V="MMFF94s"
def confs(smi,n=12,seed=42):
    m=Chem.AddHs(Chem.MolFromSmiles(smi))
    ps=AllChem.ETKDGv3(); ps.randomSeed=seed
    AllChem.EmbedMultipleConfs(m,numConfs=n,params=ps)
    AllChem.MMFFOptimizeMoleculeConfs(m,mmffVariant=V,maxIters=5000)
    return m
def tors_arm(m):
    mt=m.GetSubstructMatches(Chem.MolFromSmarts("[cX3][cX3][CH2][NX3]"))
    return mt[0] if mt else None
def tors_benz(m):
    mt=m.GetSubstructMatches(Chem.MolFromSmarts("[cX3][CH2][NX3][CH2]"))
    return mt[0] if mt else None
def ens_scan(m,tors,step=15):
    """for each angle, minimise from EVERY conformer and keep the lowest"""
    prof={}
    for cid in range(m.GetNumConformers()):
        for ang in range(0,360,step):
            mc=Chem.Mol(m,confId=cid) if False else Chem.Mol(m)
            # keep only this conformer
            c=Chem.Conformer(m.GetConformer(cid)); mc.RemoveAllConformers(); mc.AddConformer(c,assignId=True)
            rmt.SetDihedralDeg(mc.GetConformer(),*tors,float(ang))
            p=AllChem.MMFFGetMoleculeProperties(mc,mmffVariant=V)
            ff=AllChem.MMFFGetMoleculeForceField(mc,p)
            ff.MMFFAddTorsionConstraint(*tors,False,float(ang)-0.05,float(ang)+0.05,1000.0)
            ff.Minimize(maxIts=2000)
            p2=AllChem.MMFFGetMoleculeProperties(mc,mmffVariant=V)
            e=AllChem.MMFFGetMoleculeForceField(mc,p2).CalcEnergy()
            if ang not in prof or e<prof[ang]: prof[ang]=e
    lo=min(prof.values())
    return {a:e-lo for a,e in prof.items()}
RT=0.0019872*310
print("ENSEMBLE torsional scan: lowest energy over 12 starting conformers at each angle")
print("="*84)
print(f"{'molecule':<18}{'torsion':<22}{'barrier':>10}{'  in RT':>9}   profile max/min angles")
print("-"*84)
res={}
for name,smi in (("SR-17018 (3 Cl)",SR17),("arm Cl removed",DECL),("all Cl removed",NAKED)):
    m=confs(smi)
    for lbl,fn in (("aryl ring rotation",tors_arm),("N-CH2 benzylic",tors_benz)):
        t=fn(m)
        if t is None: continue
        p=ens_scan(m,t)
        bar=max(p.values())
        amax=max(p,key=lambda k:p[k]); amin=min(p,key=lambda k:p[k])
        res[(name,lbl)]=bar
        print(f"{name:<18}{lbl:<22}{bar:7.2f} kc{bar/RT:8.1f}   max@{amax}deg min@{amin}deg")
    print()
print("Difference attributable to the halogens:")
for lbl in ("aryl ring rotation","N-CH2 benzylic"):
    a=res.get(("SR-17018 (3 Cl)",lbl)); b=res.get(("arm Cl removed",lbl)); c=res.get(("all Cl removed",lbl))
    if None in (a,b,c): continue
    print(f"  {lbl:<22} SR-17018 {a:.2f} | arm-Cl-off {b:.2f} | all-off {c:.2f}  -> spread {max(a,b,c)-min(a,b,c):.2f} kcal/mol")
print(f"\nMMFF94s barriers carry roughly +/-1-2 kcal/mol of error, so a spread")
print("below about 1 kcal/mol is not a real difference.")
