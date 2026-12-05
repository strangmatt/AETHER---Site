set -u
cd /home/MattStrang/dock
for d in SR-17018 fentanyl morphine PZM21 PZM21-indep FH210; do
  echo "### $d"
  obabel $d/rec.pdb -O $d/rec.pdbqt -xr -p 7.4 2>&1 | tail -1
  obabel $d/lig_xtal.pdb -O $d/lig.pdbqt -p 7.4 2>&1 | tail -1
  python3 -P - "$d" <<'PY'
import sys
d=sys.argv[1]
xs=[];ys=[];zs=[]
for L in open(f"{d}/lig_xtal.pdb"):
    if L.startswith("HETATM"):
        xs.append(float(L[30:38]));ys.append(float(L[38:46]));zs.append(float(L[46:54]))
cx=sum(xs)/len(xs);cy=sum(ys)/len(ys);cz=sum(zs)/len(zs)
open(f"{d}/box.txt","w").write(f"{cx:.3f} {cy:.3f} {cz:.3f}\n")
print(f"  box centre {cx:.2f} {cy:.2f} {cz:.2f}")
PY
  read CX CY CZ < $d/box.txt
  ./vina --receptor $d/rec.pdbqt --ligand $d/lig.pdbqt \
    --center_x $CX --center_y $CY --center_z $CZ \
    --size_x 24 --size_y 24 --size_z 24 \
    --exhaustiveness 32 --num_modes 9 --seed 20261205 --cpu 8 \
    --out $d/docked.pdbqt > $d/vina.log 2>&1
  echo "  exit=$? ; best score: $(grep -A3 '^   1' $d/vina.log | head -1 | awk '{print $2}')"
done
echo "ALL DONE"
