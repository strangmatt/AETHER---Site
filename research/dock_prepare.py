import sys, os, subprocess
MOR="/tmp/claude-1000/-mnt-c-Users-user/f0d1b725-9e44-4db7-9e98-15d16e880bfa/scratchpad/mor"
SYS=[("SR-17018","8EFL","WH9","M"),("fentanyl","8EF5","7V7","M"),
     ("morphine","8EF6","MOI","M"),("PZM21","8EFO","8QY","M"),
     ("PZM21-indep","7SBF","8QY","R"),("FH210","7SCG","8RI","D")]
for lab,pdb,lig,ch in SYS:
    src=f"{MOR}/{pdb}.pdb"
    recL=[]; ligL=[]; ligser=set()
    for L in open(src):
        if L.startswith("ATOM  ") and L[21]==ch and L[17:20].strip() not in ("HOH",):
            recL.append(L)
        elif L.startswith("HETATM") and L[17:20].strip()==lig and L[21]==ch:
            ligL.append(L); ligser.add(L[6:11].strip())
    con=[]
    for L in open(src):
        if L.startswith("CONECT"):
            f=[L[6+5*i:11+5*i].strip() for i in range((len(L.rstrip())-6)//5)]
            if f and f[0] in ligser: con.append(L)
    d=f"{lab}"; os.makedirs(d,exist_ok=True)
    open(f"{d}/rec.pdb","w").writelines(recL+["END\n"])
    open(f"{d}/lig_xtal.pdb","w").writelines(ligL+con+["END\n"])
    print(f"{lab:<12} {pdb} chain {ch}: receptor {len(recL)} atoms, ligand {len(ligL)} atoms, {len(con)} CONECT")
