#!/usr/bin/env python
"""Does the helix-2 contact persist across the trajectory?

This is the payload. Everything else is setup. For each frame it measures:

  * ligand heavy-atom RMSD to the experimental pose
  * the Asp3.32 salt-bridge distance (the anchor; if this breaks, the pose is gone)
  * contacts within 4.5 A per helix, and the helix-2 share
  * whether the halogenated ring specifically still touches the helix-2 shoulder

Then it reports the fraction of frames in which the helix-2 contact survives, which
is the number the static structures cannot give.
"""
import argparse, math, sys
import numpy as np

# helix cut points by residue index -- the SAME buckets used for the static census,
# so the numbers are directly comparable to the table on the page
def bucket(ri):
    for lim, name in ((100, "TM1"), (136, "TM2"), (176, "TM3"), (201, "TM4"),
                      (229, "ECL2"), (266, "TM5"), (311, "TM6")):
        if ri < lim:
            return name
    return "TM7"

ORDER = ["TM1", "TM2", "TM3", "TM4", "ECL2", "TM5", "TM6", "TM7"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dcd")
    ap.add_argument("topology", help="the _start.pdb written by run_md.py")
    ap.add_argument("--cutoff", type=float, default=4.5)
    ap.add_argument("--ligname", default="UNK", help="ligand residue name in the topology")
    ap.add_argument("--skip", type=int, default=0, help="frames to discard as equilibration")
    a = ap.parse_args()

    import mdtraj as md
    t = md.load(a.dcd, top=a.topology)
    if a.skip:
        t = t[a.skip:]
    print(f"{t.n_frames} frames, {t.n_atoms} atoms, {t.time[-1]-t.time[0]:.0f} ps span")

    top = t.topology
    # ligand = the residue that is not a standard amino acid / water
    prot = top.select("protein and not element H")
    lig = top.select("not protein and not water and not element H")
    if lig.size == 0:
        lig = top.select(f"resname {a.ligname} and not element H")
    if lig.size == 0:
        sys.exit("could not identify the ligand; pass --ligname")
    print(f"ligand heavy atoms: {len(lig)}   protein heavy atoms: {len(prot)}")

    # halogens, for the ring-specific question
    hal = np.array([i for i in lig if top.atom(i).element.symbol in ("Cl", "Br")])
    print(f"halogens on the ligand: {len(hal)}")

    # Asp3.32 located by geometry in frame 0, never by residue number
    xyz0 = t.xyz[0] * 10.0  # nm -> A
    asp_candidates = [at.index for at in top.atoms
                      if at.residue.name == "ASP" and at.name in ("OD1", "OD2")]
    if asp_candidates:
        d0 = np.linalg.norm(xyz0[asp_candidates][:, None, :] - xyz0[lig][None, :, :], axis=-1)
        best = asp_candidates[int(np.argmin(d0.min(axis=1)))]
        asp_resi = top.atom(best).residue.resSeq
        asp_atoms = np.array([at.index for at in top.atoms
                              if at.residue.resSeq == asp_resi and at.name in ("OD1", "OD2")])
        print(f"Asp3.32 identified by geometry as Asp{asp_resi} "
              f"(start distance {d0.min():.2f} A)")
    else:
        asp_atoms = np.array([], dtype=int)

    ref = xyz0[lig]
    rows = []
    for f in range(t.n_frames):
        X = t.xyz[f] * 10.0
        L = X[lig]
        rmsd = math.sqrt(((L - ref) ** 2).sum(axis=1).mean())
        salt = (np.linalg.norm(X[asp_atoms][:, None, :] - L[None, :, :], axis=-1).min()
                if asp_atoms.size else float("nan"))
        D = np.linalg.norm(X[prot][:, None, :] - L[None, :, :], axis=-1)
        close = D < a.cutoff
        counts = {b: 0 for b in ORDER}
        for pi in np.where(close.any(axis=1))[0]:
            ri = top.atom(prot[pi]).residue.resSeq
            counts[bucket(ri)] += int(close[pi].sum())
        tot = sum(counts.values())
        tm2 = 100.0 * counts["TM2"] / tot if tot else 0.0
        # does a halogen still touch TM2?
        halmatch = False
        if hal.size:
            Dh = np.linalg.norm(X[prot][:, None, :] - X[hal][None, :, :], axis=-1)
            for pi in np.where((Dh < a.cutoff).any(axis=1))[0]:
                if bucket(top.atom(prot[pi]).residue.resSeq) == "TM2":
                    halmatch = True
                    break
        rows.append((t.time[f], rmsd, salt, tot, counts["TM2"], tm2, halmatch))

    arr = np.array([(r[0], r[1], r[2], r[3], r[4], r[5], float(r[6])) for r in rows])
    hdr = ["time_ps", "lig_rmsd_A", "saltbridge_A", "contacts", "tm2_contacts",
           "tm2_pct", "halogen_on_tm2"]
    np.savetxt("analysis.csv", arr, delimiter=",", header=",".join(hdr), comments="")

    print("\n" + "=" * 72)
    print(f"{'quantity':<34}{'mean':>10}{'sd':>10}{'start':>9}{'end':>9}")
    print("-" * 72)
    for i, lbl in ((1, "ligand RMSD to experiment (A)"), (2, "Asp3.32 salt bridge (A)"),
                   (5, "helix-2 contact share (%)")):
        c = arr[:, i]
        print(f"{lbl:<34}{c.mean():10.2f}{c.std():10.2f}{c[0]:9.2f}{c[-1]:9.2f}")
    frac_tm2 = (arr[:, 4] > 0).mean() * 100
    frac_hal = arr[:, 6].mean() * 100
    frac_salt = (arr[:, 2] < 4.0).mean() * 100
    print("-" * 72)
    print(f"frames with ANY helix-2 contact      : {frac_tm2:5.1f} %")
    print(f"frames with a HALOGEN on helix 2     : {frac_hal:5.1f} %")
    print(f"frames with the salt bridge intact   : {frac_salt:5.1f} %  (< 4.0 A)")
    print("=" * 72)
    print("""
Reading this: the static structures put SR-17018's helix-2 share at 26-31 %. If that
contact is real, the share should stay in that region and the halogen should sit on
helix 2 in most frames. If it is an artefact of fitting one 3 A map, the ring should
leave and the share should fall towards fentanyl's 15-18 % or to zero -- while the
salt bridge stays intact, which is what shows the ligand has not simply fallen out.
A collapsed salt bridge means the whole pose failed and the helix-2 number is moot.

Compare SR-17018 against FH210 run identically. They are indistinguishable in the
static structures; if they are also indistinguishable here, helix-2 contact carries
no information about competition, which is what the pharmacology already suggests.
""")
    print("wrote analysis.csv")


if __name__ == "__main__":
    main()
