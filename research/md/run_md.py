#!/usr/bin/env python
"""Implicit-solvent, backbone-restrained MD of one ligand in the mu-opioid receptor.

Question: does the ligand hold its experimental pose, and specifically its helix-2
shoulder contact, when it is free to move?

Protocol: whole receptor chain, amber14 + GBn2 implicit solvent, protein backbone
harmonically restrained, ligand entirely free. Runs on CPU in hours. See README.md
for what this does and does not establish.
"""
import argparse, sys, time
from openmm import app, unit, LangevinMiddleIntegrator, CustomExternalForce, Platform
import openmm as mm


def ligand_forcefield(ff, sdf):
    """Attach a residue template generator for the small molecule.

    openmmforcefields is conda-only; this is the dependency that makes an
    environment file necessary. OpenFF is preferred over GAFF.
    """
    from openff.toolkit import Molecule
    mol = Molecule.from_file(sdf)
    # the SDF is written protonated and charged by prep_ligand.py; keep that
    if mol.total_charge.m != 0:
        print(f"  ligand formal charge {mol.total_charge.m:+.0f} (expected, the amine is protonated)")
    else:
        print("  WARNING: ligand is neutral. The Asp3.32 salt bridge will not form.")
        print("           Re-run prep_ligand.py -- do not trust this simulation.")
    try:
        from openmmforcefields.generators import SMIRNOFFTemplateGenerator
        gen = SMIRNOFFTemplateGenerator(molecules=mol)
        print(f"  ligand parameters: {gen.forcefield}")
    except Exception as e:
        from openmmforcefields.generators import GAFFTemplateGenerator
        gen = GAFFTemplateGenerator(molecules=mol)
        print(f"  OpenFF unavailable ({type(e).__name__}); falling back to {gen.forcefield}")
    ff.registerTemplateGenerator(gen.generator)
    return mol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--receptor", required=True, help="PDB, one chain, OXT already added")
    ap.add_argument("--ligand", required=True, help="SDF from prep_ligand.py (protonated)")
    ap.add_argument("--ns", type=float, default=20.0, help="production length in ns")
    ap.add_argument("--equil-ps", type=float, default=200.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--k", type=float, default=10.0,
                    help="backbone restraint, kcal/mol/A^2")
    ap.add_argument("--out", required=True, help="output prefix")
    ap.add_argument("--platform", default="CPU")
    ap.add_argument("--frame-ps", type=float, default=10.0)
    a = ap.parse_args()

    print("building system")
    pdb = app.PDBFile(a.receptor)
    ff = app.ForceField("amber14-all.xml", "implicit/gbn2.xml")
    mol = ligand_forcefield(ff, a.ligand)

    # merge receptor and ligand into one topology
    lig_top = mol.to_topology().to_openmm()
    lig_pos = mol.conformers[0].to_openmm()
    mod = app.Modeller(pdb.topology, pdb.positions)
    mod.add(lig_top, lig_pos)
    print(f"  heavy/all atoms before hydrogens: {mod.topology.getNumAtoms()}")
    mod.addHydrogens(ff, pH=7.4)
    print(f"  atoms after hydrogens: {mod.topology.getNumAtoms()}")

    system = ff.createSystem(mod.topology,
                             nonbondedMethod=app.CutoffNonPeriodic,
                             nonbondedCutoff=1.6 * unit.nanometer,
                             constraints=app.HBonds,
                             soluteDielectric=1.0, solventDielectric=78.5)

    # restrain protein backbone only; the ligand is never restrained
    rest = CustomExternalForce("0.5*k*((x-x0)^2+(y-y0)^2+(z-z0)^2)")
    rest.addGlobalParameter("k", a.k * unit.kilocalories_per_mole / unit.angstrom**2)
    for p in ("x0", "y0", "z0"):
        rest.addPerParticleParameter(p)
    protein_res = set(app.PDBFile.__dict__.get("_standardResidues", [])) or None
    n = 0
    for at in mod.topology.atoms():
        if at.name in ("N", "CA", "C", "O", "OXT") and at.residue.chain.index == 0:
            rest.addParticle(at.index,
                             mod.positions[at.index].value_in_unit(unit.nanometer))
            n += 1
    system.addForce(rest)
    print(f"  restrained backbone atoms: {n} (k = {a.k} kcal/mol/A^2)")

    integ = LangevinMiddleIntegrator(310 * unit.kelvin, 1 / unit.picosecond,
                                     0.002 * unit.picoseconds)
    integ.setRandomNumberSeed(a.seed)
    sim = app.Simulation(mod.topology, system, integ,
                         Platform.getPlatformByName(a.platform))
    sim.context.setPositions(mod.positions)

    e0 = sim.context.getState(getEnergy=True).getPotentialEnergy()
    print(f"minimising (E = {e0})")
    sim.minimizeEnergy(maxIterations=5000)
    e1 = sim.context.getState(getEnergy=True).getPotentialEnergy()
    print(f"  minimised  (E = {e1})")

    app.PDBFile.writeFile(sim.topology,
                          sim.context.getState(getPositions=True).getPositions(),
                          open(f"{a.out}_start.pdb", "w"))

    sim.context.setVelocitiesToTemperature(310 * unit.kelvin, a.seed)
    neq = int(a.equil_ps / 0.002)
    print(f"equilibrating {a.equil_ps} ps ({neq} steps)")
    sim.step(neq)

    every = int(a.frame_ps / 0.002)
    nprod = int(a.ns * 1000 / 0.002)
    sim.reporters.append(app.DCDReporter(f"{a.out}.dcd", every))
    sim.reporters.append(app.StateDataReporter(
        f"{a.out}.csv", every, step=True, time=True, potentialEnergy=True,
        temperature=True, speed=True))
    sim.reporters.append(app.StateDataReporter(
        sys.stdout, every * 20, step=True, time=True, temperature=True, speed=True))
    print(f"production {a.ns} ns ({nprod} steps), frame every {a.frame_ps} ps")
    t0 = time.time()
    sim.step(nprod)
    dt = time.time() - t0
    print(f"done in {dt/3600:.2f} h -> {(a.ns)/(dt/86400):.1f} ns/day")
    print(f"wrote {a.out}.dcd, {a.out}.csv, {a.out}_start.pdb")


if __name__ == "__main__":
    main()
