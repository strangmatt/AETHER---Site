import sys, math, statistics as st
D=sys.argv[1]
def load(f):
    A=[]
    for L in open(f):
        if L.startswith(('ATOM  ','HETATM')) and L[76:78].strip().upper()!='H':
            A.append(dict(rec=L[:6].strip(),name=L[12:16].strip(),res=L[17:20].strip(),ch=L[21],
                ri=int(L[22:26]),x=float(L[30:38]),y=float(L[38:46]),z=float(L[46:54]),
                b=float(L[60:66]),el=L[76:78].strip().upper()))
    return A
SYS=[('SR-17018','8EFL.pdb','WH9','M'),('SR-17018','8EFL.pdb','WH9','R'),
     ('fentanyl','8EF5.pdb','7V7','M'),('fentanyl','8EF5.pdb','7V7','R'),
     ('morphine','8EF6.pdb','MOI','M'),('PZM21','8EFO.pdb','8QY','M'),
     ('PZM21-indep','7SBF.pdb','8QY','R'),('FH210','7SCG.pdb','8RI','D')]
print("1) Do the LIGANDS have per-atom B-factors at all?")
print("="*86)
for lab,fn,lig,ch in SYS:
    A=load(f"{D}/{fn}"); Lg=[a for a in A if a['res']==lig and a['ch']==ch]
    if not Lg: continue
    bs=[a['b'] for a in Lg]; u=len(set(bs))
    print(f"  {lab:<12}{ch:<3} {len(Lg):>3} atoms, {u:>3} distinct B values, "
          f"range {min(bs):.1f}-{max(bs):.1f}   -> {'GROUPED (no per-atom info)' if u<=2 else 'per-atom'}")

print("\n2) The named helix-2 shoulder residues vs the Asp149 anchor (within-structure)")
print("="*86)
SHOULDER={122:'Thr122',126:'Gln126',129:'Asn129',135:'Trp135',145:'Val145',219:'Cys219'}
print(f"{'compound':<12}{'ch':<3}"+"".join(f"{n:>9}" for n in SHOULDER.values())+f"{'Asp149':>9}{'struct mean':>12}")
print("-"*86)
for lab,fn,lig,ch in SYS:
    A=load(f"{D}/{fn}")
    pr=[a for a in A if a['rec']=='ATOM' and a['ch']==ch and a['res'] not in ('HOH','CLR','OLC')]
    if not pr: continue
    def rb(ri):
        v=[a['b'] for a in pr if a['ri']==ri]
        return st.mean(v) if v else float('nan')
    row="".join(f"{rb(ri):9.1f}" for ri in SHOULDER)
    print(f"{lab:<12}{ch:<3}{row}{rb(149):9.1f}{st.mean([a['b'] for a in pr]):12.1f}")

print("\n3) Normalised: contact-residue B as a ratio to that structure's own mean B")
print("="*86)
def bucket(ri):
    for lim,n in ((100,'TM1'),(136,'TM2'),(176,'TM3'),(201,'TM4'),(229,'ECL2'),(266,'TM5'),(311,'TM6')):
        if ri<lim: return n
    return 'TM7'
def dd(a,b): return math.dist((a['x'],a['y'],a['z']),(b['x'],b['y'],b['z']))
print(f"{'compound':<12}{'ch':<3}{'TM2/mean':>10}{'TM3/mean':>10}{'ECL2/mean':>11}{'TM2>TM3?':>10}")
print("-"*86)
pos=0; tot=0
for lab,fn,lig,ch in SYS:
    A=load(f"{D}/{fn}")
    Lg=[a for a in A if a['res']==lig and a['ch']==ch]
    pr=[a for a in A if a['rec']=='ATOM' and a['ch']==ch and a['res'] not in ('HOH','CLR','OLC')]
    if not Lg or not pr: continue
    m=st.mean([a['b'] for a in pr]); c={}
    for p in pr:
        if min(dd(p,l) for l in Lg)<4.5: c.setdefault(bucket(p['ri']),[]).append(p['b'])
    g=lambda k: st.mean(c[k])/m if c.get(k) else float('nan')
    t2,t3=g('TM2'),g('TM3')
    ok = (t2>t3) if (t2==t2 and t3==t3) else None
    if ok is not None:
        tot+=1; pos+= 1 if ok else 0
    print(f"{lab:<12}{ch:<3}{t2:10.2f}{t3:10.2f}{g('ECL2'):11.2f}{('YES' if ok else ('NO' if ok is not None else '-')):>10}")
print(f"\nTM2 contacts less ordered than TM3 contacts in {pos}/{tot} structures.")
print("Two-sided sign test p =", 2*sum(math.comb(tot,k) for k in range(pos,tot+1))/2**tot if tot else "n/a")
