import sys, numpy as np
from scipy.spatial import cKDTree
D=sys.argv[1]
def load(f):
    A=[]
    for L in open(f):
        if L.startswith(('ATOM  ','HETATM')) and L[76:78].strip().upper()!='H':
            A.append((L[:6].strip(),L[12:16].strip(),L[17:20].strip(),L[21],
                      int(L[22:26]),float(L[30:38]),float(L[38:46]),float(L[46:54])))
    return A
def bucket(ri):
    for lim,name in ((100,'TM1'),(136,'TM2'),(176,'TM3'),(201,'TM4'),
                     (229,'ECL2'),(266,'TM5'),(311,'TM6')):
        if ri<lim: return name
    return 'TM7'
ORDER=['TM1','TM2','TM3','TM4','ECL2','TM5','TM6','TM7']
# (label, file, ligand, receptor chain, provenance note)
OBS=[('SR-17018','8EFL.pdb','WH9','M','8EFL copy M'),
     ('SR-17018','8EFL.pdb','WH9','R','8EFL copy R'),
     ('fentanyl','8EF5.pdb','7V7','M','8EF5 copy M'),
     ('fentanyl','8EF5.pdb','7V7','R','8EF5 copy R'),
     ('morphine','8EF6.pdb','MOI','M','8EF6 copy M'),
     ('morphine','8EF6.pdb','MOI','R','8EF6 copy R'),
     ('PZM21','8EFO.pdb','8QY','M','8EFO copy M'),
     ('PZM21','8EFO.pdb','8QY','R','8EFO copy R'),
     ('PZM21','7SBF.pdb','8QY','R','7SBF  INDEPENDENT deposition'),
     ('FH210','7SCG.pdb','8RI','D','7SCG only copy')]
def peratom(fn,lig,ch,cut):
    A=load(f"{D}/{fn}")
    Lg=[a for a in A if a[2]==lig and a[3]==ch]
    pr=[a for a in A if a[0]=='ATOM' and a[3]==ch and a[2] not in ('HOH','CLR','OLC')]
    if not Lg or not pr: return None
    P=np.array([a[5:8] for a in pr]); t=cKDTree(P)
    out=[]
    for a in Lg:
        d={}
        for j in t.query_ball_point(np.array(a[5:8]),cut):
            b=bucket(pr[j][4]); d[b]=d.get(b,0)+1
        out.append(d)
    return out
def share(pa,hx):
    num=sum(d.get(hx,0) for d in pa); den=sum(sum(d.values()) for d in pa)
    return 100*num/den if den else 0.0
rng=np.random.default_rng(20261205)
def boot(pa,hx,B=40000):
    num=np.array([d.get(hx,0) for d in pa],float); den=np.array([sum(d.values()) for d in pa],float)
    k=len(pa); idx=rng.integers(0,k,size=(B,k))
    return np.percentile(100*num[idx].sum(1)/np.maximum(den[idx].sum(1),1),[2.5,97.5])

print("FULL CONTACT CENSUS at 4.5 A — five compounds, every available copy")
print("="*104)
print(f"{'compound':<10}{'provenance':<30}"+"".join(f"{b:>7}" for b in ORDER)+f"{'N':>7}{'atoms':>7}")
print("-"*104)
PA={}
for lab,fn,lig,ch,note in OBS:
    pa=peratom(fn,lig,ch,4.5)
    if pa is None: print(f"{lab:<10}{note:<30} FAILED"); continue
    PA[(lab,note)]=pa
    n=sum(sum(d.values()) for d in pa)
    print(f"{lab:<10}{note:<30}"+"".join(f"{share(pa,b):6.1f}%" for b in ORDER)+f"{n:>7}{len(pa):>7}")

print("\n\nHELIX 2 and HELIX 7 with bootstrap 95% CI")
print("="*104)
print(f"{'compound':<10}{'provenance':<30}{'TM2':>7} {'TM2 95% CI':>18}  {'TM7':>7} {'TM7 95% CI':>18}")
print("-"*104)
for lab,fn,lig,ch,note in OBS:
    if (lab,note) not in PA: continue
    pa=PA[(lab,note)]
    l2,h2=boot(pa,'TM2'); l7,h7=boot(pa,'TM7')
    print(f"{lab:<10}{note:<30}{share(pa,'TM2'):6.1f}% [{l2:6.1f}%,{h2:6.1f}%] {share(pa,'TM7'):6.1f}% [{l7:6.1f}%,{h7:6.1f}%]")

print("\n\nREPRODUCIBILITY TEST: PZM21 across two INDEPENDENT depositions")
print("="*104)
a=PA[('PZM21','8EFO copy R')]; b=PA[('PZM21','7SBF  INDEPENDENT deposition')]
print(f"{'helix':<8}{'8EFO/R':>10}{'7SBF/R':>10}{'diff (pp)':>12}")
print("-"*40)
for h in ORDER:
    print(f"{h:<8}{share(a,h):9.1f}%{share(b,h):9.1f}%{share(a,h)-share(b,h):+11.1f}")
md=max(abs(share(a,h)-share(b,h)) for h in ORDER)
print(f"\nLargest disagreement between independent structures of the SAME ligand: {md:.1f} pp")
print("This is the real error bar on any single-structure contact percentage.")

print("\n\nCUTOFF SWEEP for the two new compounds (TM2 / TM7)")
print("="*104)
print(f"{'compound':<10}{'provenance':<30}"+"".join(f"{c:>12}" for c in (3.5,4.0,4.5,5.0,5.5,6.0)))
print("-"*104)
for lab,fn,lig,ch,note in OBS:
    if lab not in ('PZM21','FH210'): continue
    cells=[]
    for cut in (3.5,4.0,4.5,5.0,5.5,6.0):
        pa=peratom(fn,lig,ch,cut)
        cells.append(f"{share(pa,'TM2'):4.0f}/{share(pa,'TM7'):<4.0f}")
    print(f"{lab:<10}{note:<30}"+"".join(f"{c:>12}" for c in cells))
print("\n(values are TM2/TM7 percent)")
