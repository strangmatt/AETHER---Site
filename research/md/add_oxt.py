import sys, math
inp,out=sys.argv[1],sys.argv[2]
L=[l for l in open(inp) if l.startswith("ATOM  ")]
last=max(int(l[22:26]) for l in L)
res=[l for l in L if int(l[22:26])==last]
g=lambda n:[ (float(l[30:38]),float(l[38:46]),float(l[46:54])) for l in res if l[12:16].strip()==n]
if any(l[12:16].strip()=="OXT" for l in res):
    print("OXT already present"); open(out,"w").writelines(L+["END\n"]); sys.exit()
CA,C,O=g("CA")[0],g("C")[0],g("O")[0]
def sub(a,b): return tuple(a[i]-b[i] for i in range(3))
def nrm(v):
    n=math.sqrt(sum(x*x for x in v)); return tuple(x/n for x in v)
v1=nrm(sub(CA,C)); v2=nrm(sub(O,C))
d=nrm(tuple(-(v1[i]+v2[i]) for i in range(3)))
OXT=tuple(C[i]+1.25*d[i] for i in range(3))
tmpl=[l for l in res if l[12:16].strip()=="O"][0]
ser=max(int(l[6:11]) for l in L)+1
newl=(tmpl[:6]+f"{ser:5d}"+tmpl[11:12]+" OXT"+tmpl[16:30]
      +f"{OXT[0]:8.3f}{OXT[1]:8.3f}{OXT[2]:8.3f}"+tmpl[54:])
# insert right after the last residue's atoms
idx=max(i for i,l in enumerate(L) if int(l[22:26])==last)
L.insert(idx+1,newl)
open(out,"w").writelines(L+["END\n"])
print(f"added OXT to residue {last} at {OXT[0]:.2f} {OXT[1]:.2f} {OXT[2]:.2f}")
print(f"  C-OXT distance {math.dist(C,OXT):.2f} A, O-C-OXT angle "
      f"{math.degrees(math.acos(sum(nrm(sub(O,C))[i]*nrm(sub(OXT,C))[i] for i in range(3)))):.1f} deg")
