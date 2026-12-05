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
SYS={'SR-17018':('8EFL.pdb','WH9'),'fentanyl':('8EF5.pdb','7V7'),'morphine':('8EF6.pdb','MOI')}
def peratom(lab,ch,cut=4.5):
    fn,lig=SYS[lab]; A=load(f"{D}/{fn}")
    Lg=[a for a in A if a[2]==lig and a[3]==ch]
    pr=[a for a in A if a[0]=='ATOM' and a[3]==ch and a[2] not in ('HOH','CLR')]
    P=np.array([a[5:8] for a in pr]); t=cKDTree(P)
    out=[]
    for a in Lg:
        d={}
        for j in t.query_ball_point(np.array(a[5:8]),cut):
            b=bucket(pr[j][4]); d[b]=d.get(b,0)+1
        out.append(d)
    return out

rng=np.random.default_rng(20261205)
def share(pa,hx):
    num=sum(d.get(hx,0) for d in pa); den=sum(sum(d.values()) for d in pa)
    return 100*num/den if den else 0.0
def boot(pa,hx,B=40000):
    num=np.array([d.get(hx,0) for d in pa],float)
    den=np.array([sum(d.values()) for d in pa],float)
    k=len(pa); idx=rng.integers(0,k,size=(B,k))
    s=100*num[idx].sum(1)/np.maximum(den[idx].sum(1),1)
    return np.percentile(s,[2.5,97.5])

PA={(l,c):peratom(l,c) for l in SYS for c in ('M','R')}

print("TM2 and TM7 share with bootstrap 95% CI, cutoff 4.5 A, BOTH copies")
print("="*78)
print(f"{'compound':<11}{'ch':<4}{'TM2':>7} {'TM2 95% CI':>18}   {'TM7':>7} {'TM7 95% CI':>18}")
print("-"*78)
for l in ('SR-17018','fentanyl','morphine'):
    for c in ('M','R'):
        pa=PA[(l,c)]
        l2,h2=boot(pa,'TM2'); l7,h7=boot(pa,'TM7')
        print(f"{l:<11}{c:<4}{share(pa,'TM2'):6.1f}% [{l2:6.1f}%,{h2:6.1f}%]   {share(pa,'TM7'):6.1f}% [{l7:6.1f}%,{h7:6.1f}%]")

print("\n\nPERMUTATION TEST on the difference in helix share, SAME CHAIN only")
print("(shuffle atom labels between the two compounds, 50000 perms, two-sided)")
print("="*78)
def perm(paA,paB,hx,B=50000):
    a_n=np.array([d.get(hx,0) for d in paA],float); a_d=np.array([sum(d.values()) for d in paA],float)
    b_n=np.array([d.get(hx,0) for d in paB],float); b_d=np.array([sum(d.values()) for d in paB],float)
    obs=100*a_n.sum()/a_d.sum() - 100*b_n.sum()/b_d.sum()
    N=np.concatenate([a_n,b_n]); Dn=np.concatenate([a_d,b_d]); na=len(a_n); k=len(N)
    cnt=0
    for _ in range(B):
        p=rng.permutation(k); ia,ib=p[:na],p[na:]
        st=100*N[ia].sum()/max(Dn[ia].sum(),1) - 100*N[ib].sum()/max(Dn[ib].sum(),1)
        if abs(st)>=abs(obs): cnt+=1
    return obs,(cnt+1)/(B+1)

for hx in ('TM2','TM7'):
    print(f"\n--- {hx} ---")
    for c in ('M','R'):
        for A,B_ in (('SR-17018','fentanyl'),('SR-17018','morphine'),('fentanyl','morphine')):
            obs,p=perm(PA[(A,c)],PA[(B_,c)],hx)
            sig='**' if p<0.01 else ('*' if p<0.05 else 'ns')
            print(f"  chain {c}: {A:<9} - {B_:<9} = {obs:+7.1f} pp   p={p:.4f}  {sig}")

print("\n\nARE THE TWO COPIES INDEPENDENT REPLICATES?")
print("="*78)
for l in ('SR-17018','fentanyl','morphine'):
    m=PA[(l,'M')]; r=PA[(l,'R')]
    tm=sum(sum(d.values()) for d in m); tr=sum(sum(d.values()) for d in r)
    ident = (tm==tr) and all(sorted(x.items())==sorted(y.items()) for x,y in zip(m,r))
    print(f"{l:<11} contacts M={tm:4d} R={tr:4d}   per-atom identical: {ident}")
print("\nIdentical copies mean NCS-restrained refinement: NOT independent observations.")
