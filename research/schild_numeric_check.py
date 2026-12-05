import math
# Independent numerical check that the two Lean models behave as the theorems claim.
def f(a,b):    return a/(1+a+b)
def fN(q,a,b): return (1-q)*f(a,b)

def ec50(curve, b, emax):
    """Agonist conc giving half of THAT curve's own maximum, by bisection in log space."""
    lo,hi=1e-12,1e12
    for _ in range(500):
        mid=math.sqrt(lo*hi)
        if curve(mid,b) < emax/2: lo=mid
        else: hi=mid
    return math.sqrt(lo*hi)

def slope(xs,ys):
    n=len(xs); mx=sum(xs)/n; my=sum(ys)/n
    return sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)

bs=[0.3,1,3,10,30,100,300]
q=0.35           # antagonist removes 35% of the receptor pool
A_big=1e10       # stand-in for "saturating agonist"

cC=lambda a,b: f(a,b)
cN=lambda a,b: fN(q,a,b)

rC=[];rN=[]
print(f"{'b':>7} | {'C Emax':>8} {'C r-1':>10} | {'N Emax':>8} {'N r-1':>10}")
print("-"*54)
for b in bs:
    dC=ec50(cC,b,cC(A_big,b))/ec50(cC,0,cC(A_big,0))
    dN=ec50(cN,b,cN(A_big,b))/ec50(cN,0,cN(A_big,0))
    rC.append(dC-1); rN.append(dN-1)
    print(f"{b:7.1f} | {cC(A_big,b):8.4f} {dC-1:10.4f} | {cN(A_big,b):8.4f} {dN-1:10.4f}")

lb=[math.log10(b) for b in bs]
print(f"\nSchild slope, model C (competitive)            = {slope(lb,[math.log10(r) for r in rC]):.6f}")
print(f"Schild slope, model N (competition + depletion) = {slope(lb,[math.log10(r) for r in rN]):.6f}")
print(f"\nEmax model C, b=0 -> b=300 : {cC(A_big,0):.4f} -> {cC(A_big,300):.4f}   UNCHANGED")
print(f"Emax model N, b=0 -> b=300 : {cN(A_big,0):.4f} -> {cN(A_big,300):.4f}   DEPRESSED to 1-q = {1-q}")
print("\n=> Slope 1 together with a depressed ceiling is exactly what model N predicts.")
print("   It is not a contradiction, and it does not indicate competition.")
