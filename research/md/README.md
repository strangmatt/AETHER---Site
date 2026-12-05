# Does the helix-2 contact survive a simulation?

## Why this exists

The page's helix-2 explanation rests on static structures, and three separate checks
have now weakened it:

* the helix-2 shoulder is the least well-ordered part of the binding site in 7/7
  structures (`../bfactor_reliability.py`);
* two independent PZM21 depositions disagree by 10.3 pp on exactly that helix
  (`../census_all_compounds.py`);
* **FH210 has SR-17018's contact profile and competes normally**, so the pattern does
  not predict the behaviour it was invoked to explain.

A simulation answers the one question those cannot: with the receptor free to move and
the ligand free to leave, **does the dichlorophenyl ring stay on the helix-2 shoulder,
or was that contact an artefact of how one 3 Å map was fitted?**

SR-17018 against FH210 is the critical pair, because they are indistinguishable in the
static structures and opposite in the pharmacology.

## What this protocol is and is not

Whole receptor, **implicit solvent (GBn2)**, protein backbone harmonically restrained,
ligand completely free. Chosen so it runs on CPU in hours rather than GPU-days.

It tests **local pose stability**: does the ligand hold its experimental position and
its helix-2 contact. It is *not* a membrane simulation. There is no bilayer, no
explicit water, and the backbone cannot rearrange. A ligand that stays put here has
passed a weak test; a ligand that leaves has failed a generous one. Treat a positive
as suggestive and a negative as informative — the asymmetry is the point.

The proper second tier is a POPC bilayer, explicit TIP3P, unrestrained, 3x100 ns on a
GPU. This is not that.

## Running it

```bash
micromamba create -y -f environment.yml -p ./env
micromamba run -p ./env python prep_ligand.py          # verified ligand SDFs
micromamba run -p ./env python add_oxt.py rec.pdb rec_fix.pdb
micromamba run -p ./env python run_md.py --receptor rec_fix.pdb \
        --ligand lig_SR-17018.sdf --ns 20 --seed 1 --out sr17018_s1
micromamba run -p ./env python analyze.py sr17018_s1.dcd rec_fix.pdb lig_SR-17018.sdf
```

## Two traps already hit, do not hit them again

1. **The ligand must be protonated.** RDKit hands back the neutral molecule. The
   piperidine nitrogen is charged at pH 7.4 and that cation *is* the Asp3.32 salt
   bridge. `prep_ligand.py` protonates it and then verifies the protonated nitrogen is
   the closest nitrogen to the Asp carboxylate (SR-17018 3.22 Å, FH210 3.30 Å).
2. **Do not hardcode the Asp residue number.** It is Asp149 in 8EFL and **Asp147** in
   7SCG. The script locates it by geometry.

Also: the C-terminal residue has no OXT (truncated construct), which OpenMM rejects.
`add_oxt.py` adds it at 1.25 Å and 119.5°.

## Measured speed: this does NOT run usefully on CPU

The protein-only half of the protocol was validated end to end on 8 CPU cores:
system built (4713 atoms after hydrogens, 1148 restrained backbone atoms),
minimisation converged (-33273 -> -36702 kJ/mol), dynamics stable.

**0.6 ns/day.**

That is one 20 ns run in 33 days, or 200 days for the full two-compound,
three-seed comparison. CPU is not a viable venue, and that is a hardware
limit rather than anything wrong with the protocol.

Compounding speedups could reach roughly 12 ns/day -- a 1.0 nm cutoff (~2.5x),
truncating to the pocket (~4x), and a 4 fs step via hydrogen mass
repartitioning (~2x) -- which is 10 days for the full set, and truncation
costs you some of the result's meaning. A single RTX-class GPU does this
system at roughly 150 ns/day: the whole experiment inside a day. **Run it on a
GPU.**

## Status

`prep_ligand.py` and `add_oxt.py` are tested and verified. `run_md.py` and
`analyze.py` are **untested** — the environment above could not be created locally
(installing a package manager is blocked in this sandbox), so the ligand path has
never been executed. The protein-only half of the protocol was validated separately.
