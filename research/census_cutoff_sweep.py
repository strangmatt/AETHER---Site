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
CUTS=[3.5,4.0,4.5,5.0,5.5,6.0]
SYS=[('8EFL.pdb','WH9','SR-17018'),('8EF5.pdb','7V7','fentanyl'),('8EF6.pdb','MOI','morphine')]

def census(fn,lig,ch,cut):
    A=load(f"{D}/{fn}")
    Lg=[a for a in A if a[2]==lig and a[3]==ch]
    pr=[a for a in A if a[0]=='ATOM' and a[3]==ch and a[2] not in ('HOH','CLR')]
    if not Lg or not pr: return None,None
    P=np.array([a[5:8] for a in pr]); Q=np.array([a[5:8] for a in Lg])
    t=cKDTree(P)
    per_atom=[]   # list of Counter-like dict per ligand atom, for bootstrap
    tot={b:0 for b in ORDER}
    for qi,q in enumerate(Q):
        d={b:0 for b in ORDER}
        for j in t.query_ball_point(q,cut):
            d[bucket(pr[j][4])]+=1
        per_atom.append(d)
        for b in ORDER: tot[b]+=d[b]
    n=sum(tot.values())
    return (tot,n),per_atom

print("CONTACT CENSUS — both receptor copies, cutoff swept")
print("="*96)
hdr=f"{'compound':<11}{'ch':<4}{'cut':>5}  "+"".join(f"{b:>7}" for b in ORDER)+f"{'Ncont':>8}"
rows={}
for fn,lig,lab in SYS:
    for ch in ('M','R'):
        for cut in CUTS:
            res,pa=census(fn,lig,ch,cut)
            if res is None: continue
            tot,n=res
            rows[(lab,ch,cut)]=(tot,n,pa)
print(hdr); print("-"*96)
for fn,lig,lab in SYS:
    for ch in ('M','R'):
        for cut in CUTS:
            if (lab,ch,cut) not in rows: continue
            tot,n,_=rows[(lab,ch,cut)]
            print(f"{lab:<11}{ch:<4}{cut:>5.1f}  "+"".join(f"{100*tot[b]/n:6.1f}%" for b in ORDER)+f"{n:>8}")
        print()

print("\n\nIS THE TM2 ORDERING STABLE?  (the headline claim)")
print("="*96)
print(f"{'cut':>5} | {'SR-17018 M':>11} {'SR-17018 R':>11} | {'fent M':>8} {'fent R':>8} | {'morph M':>8} {'morph R':>8} | ordering holds?")
print("-"*96)
allhold=True
for cut in CUTS:
    v={}
    for lab in ('SR-17018','fentanyl','morphine'):
        for ch in ('M','R'):
            tot,n,_=rows[(lab,ch,cut)]
            v[(lab,ch)]=100*tot['TM2']/n
    srmin=min(v[('SR-17018','M')],v[('SR-17018','R')])
    fmax=max(v[('fentanyl','M')],v[('fentanyl','R')])
    mmax=max(v[('morphine','M')],v[('morphine','R')])
    hold = srmin>fmax and fmax>=mmax
    allhold &= hold
    print(f"{cut:>5.1f} | {v[('SR-17018','M')]:10.1f}% {v[('SR-17018','R')]:10.1f}% | "
          f"{v[('fentanyl','M')]:7.1f}% {v[('fentanyl','R')]:7.1f}% | "
          f"{v[('morphine','M')]:7.1f}% {v[('morphine','R')]:7.1f}% | {'YES' if hold else 'NO'}")
print(f"\nSR-17018 TM2 > fentanyl TM2 > morphine TM2 at EVERY cutoff and in BOTH copies: {allhold}")

print("\n\nBOOTSTRAP 95% CI on TM2 share (resampling ligand atoms, 20000 draws)")
print("="*96)
rng=np.random.default_rng(20261205)
print(f"{'compound':<11}{'ch':<4}{'cut':>5}  {'TM2 share':>10}  {'95% CI':>18}  {'n atoms':>8}")
print("-"*96)
for lab in ('SR-17018','fentanyl','morphine'):
    for ch in ('M','R'):
        for cut in (4.5,):
            tot,n,pa=rows[(lab,ch,cut)]
            tm2=np.array([d['TM2'] for d in pa],float)
            alln=np.array([sum(d.values()) for d in pa],float)
            k=len(pa); idx=rng.integers(0,k,size=(20000,k))
            num=tm2[idx].sum(1); den=alln[idx].sum(1)
            sh=100*num/np.maximum(den,1)
            lo,hi=np.percentile(sh,[2.5,97.5])
            print(f"{lab:<11}{ch:<4}{cut:>5.1f}  {100*tot['TM2']/n:9.1f}%  [{lo:6.1f}%,{hi:6.1f}%]  {k:>8}")
