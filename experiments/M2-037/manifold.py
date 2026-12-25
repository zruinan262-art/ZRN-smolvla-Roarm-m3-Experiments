"""Check which ball–finger impulses reach the controller's contact log.

Use the original solver, the same targets and a read-only call after each
solver step including free-flight substeps. No changes to the contact rule, feedback, score or solver.
"""
import argparse
import csv
import ctypes as ct
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from reproduce import (EXAMPLE, HERE, MESHES, PROFILES, check, geometry, mechanics,
                       np, read_commands, replay)
from evaluate import evaluate, longest


class ObservedArm(mechanics.Sim):
    """Read every solver call and return its original status unchanged."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.observe = self.lib.sampleManifolds
        self.observe.argtypes = [ct.c_void_p, ct.c_void_p]
        self.observe.restype = None
        self.observations = []
        self.sizes = []

    def step(self, y, stage, grip=False, vmax=1.0):
        tick = self.lib.tick
        start = len(self.observations)

        def record_after_tick(*args):
            result = tick(*args)
            view = np.zeros((2, 2, 6), np.float64)
            self.observe(self.obj, view.ctypes.data)
            self.observations.append(view)
            return result

        self.lib.tick = record_after_tick
        try:
            super().step(y, stage, grip, vmax)
        finally:
            self.lib.tick = tick
        self.sizes.append(len(self.observations) - start)


def trace_hash(a):
    return hashlib.sha256(np.asarray(a, dtype="<f8", order="C").tobytes()).hexdigest()


def summarize(arm, model, case, profile, config, raw):
    """Report finger impulses by gap sign. Tick indices start at zero."""
    a = np.asarray(arm.log)
    hz = arm.hz
    all_steps = np.stack(arm.observations)
    sizes = np.asarray(arm.sizes)
    assert len(sizes) == len(a) and (sizes >= 1).all()
    assert all_steps.shape == (sizes.sum(), 2, 2, 6)
    assert np.isfinite(all_steps).all()
    first = sizes.cumsum() - sizes
    v = all_steps[first + sizes - 1]
    # Servo log contains the final substep reading. Compare it with the
    # corresponding contact impulse divided by that substep's own duration.
    included = v[:, :, 0, 2]
    other = v[:, :, 1, 2]
    np.testing.assert_allclose(included * hz * sizes[:, None], a[:, [36, 38]],
                               rtol=2e-6, atol=1e-8)
    geometry_bits = a[:, 12].astype(int)[:, None] & np.array([32, 64])
    np.testing.assert_array_equal(v[:, :, 0, 0] > 0, geometry_bits > 0)
    trace = dict(a=a, init=arm.initial, sub=np.asarray(arm.sub),
                 drive=np.asarray(arm.drive), y=np.asarray(arm.control))
    if raw is not None:
        trace["raw"] = raw
    result = evaluate(trace, hz, np.asarray(config["box_mm"][:2]), arm.torque)
    if model == "geometry" or profile == "nominal":
        mismatch = check(result, case, profile, model)
        assert not mismatch, (model, case, profile, mismatch)

    # Integrate impulses once per solver step. Audit all refinement records
    # separately, without counting the last substep again as a servo impulse.
    ticks = np.repeat(np.arange(len(a)), sizes)
    refined = sizes[ticks] > 1
    sub = trace["sub"]
    assert refined.sum() == len(sub)
    if len(sub):
        np.testing.assert_array_equal(sub[:, 0], ticks[refined])
        forces = all_steps[refined, :, 0, 2] * hz * sizes[ticks[refined], None]
        np.testing.assert_allclose(forces, sub[:, [32, 34]], rtol=2e-6, atol=1e-8)
    extra = np.add.reduceat(all_steps[:, :, 1, 2].sum(axis=1), first)
    row = dict(model=model, scene=case, profile=profile, hz=hz,
               observed_ticks=len(a), trace_sha256=trace_hash(a),
               log_impulse_Ns=all_steps[:, :, 0, 2].sum(), positive_gap_Ns=extra.sum(),
               refined_samples=len(sub),
               refined_contact_samples=int((all_steps[refined, :, 0, 2].sum(axis=1) > 0).sum()),
               positive_gap_1mN_ticks=int((extra * hz > 0.001).sum()),
               max_gap_with_impulse_mm=all_steps[:, :, 1, 3].max() * 1000,
               pad_shape_Ns=all_steps[..., 4].sum(), inner_material_Ns=all_steps[..., 5].sum(),
               strict_pick=int(result["pick"]), strict_place=int(result["placed"]),
               break_index="", missing_link="", missing_min_gap_mm="",
               missing_positive_N="", next_bilateral="")
    if model == "geometry":
        bilateral = ((geometry_bits > 0) & (a[:, [36, 38]] > .001)).all(axis=1)
        free = bilateral & (a[:, 8] * 1000 >= 42.5) & (a[:, 51] == 0)
        _, t = longest(free)
        assert t + 1 < len(a)
        row["break_index"] = t
        row["next_bilateral"] = int(bilateral[t + 1])
        missing = np.flatnonzero(included[t] * hz <= .001)
        if len(missing) == 1:
            j = int(missing[0])
            row["missing_link"] = j + 5
            active = v[t, j, :, 0] > 0
            if active.any():
                row["missing_min_gap_mm"] = v[t, j, active, 1].min() * 1000
            row["missing_positive_N"] = other[t, j] * hz * sizes[t]
    return row


def selected():
    """Nominal geometry and the two solver rates for every nominal policy touch."""
    with (HERE / "trials.csv").open(newline="") as stream:
        for r in csv.DictReader(stream):
            if r["profile"] != "nominal":
                continue
            if r["model"] == "geometry":
                yield "geometry", int(r["scene"]), "nominal"
            elif int(r["touched"]):
                for variant in ("nominal", "time_step"):
                    yield r["model"], int(r["scene"]), variant


def run(config, scenes, model, case, profile):
    height, friction, hz = PROFILES[profile]
    scene = scenes["trials"][case]
    assert scene["id"] == case
    mechanics.joints[2][2, 3] = height / 1000 - mechanics.joints[0][2, 3]
    settings = dict(config["settings"], seed=scene["seed"], pt=scene["pt"],
                    mu=friction, hz=hz)
    arm = ObservedArm(model, q=np.asarray(scenes["initial_q"]), **settings)
    raw = None
    if model == "geometry":
        geometry(arm)
    else:
        raw = read_commands(model, case)
        replay(arm, raw)
    return summarize(arm, model, case, profile, config, raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--include", type=Path, default=Path("/usr/include/bullet"))
    parser.add_argument("--meshes", type=Path, default=MESHES)
    parser.add_argument("--sample", action="store_true",
                        help="Inspect only geometry scene 02 and policy B scene 10")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Specify a new output path")
    config = json.loads((EXAMPLE / "config.json").read_text())
    scenes = json.loads((HERE / "scenes.json").read_text())
    with tempfile.TemporaryDirectory() as folder:
        solver = Path(folder) / "monitored.so"
        subprocess.run(["g++", "-O3", "-fPIC", "-shared", "-I" + str(args.include),
                        "-I" + str(EXAMPLE), str(HERE / "manifold.cpp"), "-o", str(solver),
                        "-lBulletDynamics", "-lBulletCollision", "-lLinearMath"], check=True)
        mechanics.configure(config, args.meshes, solver)
        with args.out.open("x", newline="") as stream:
            writer = None
            for model, case, profile in selected():
                if args.sample and (model, case) not in {("geometry", 2), ("B", 10)}:
                    continue
                row = run(config, scenes, model, case, profile)
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
                stream.flush()
                print(model, case, profile, "positive-gap N s", row["positive_gap_Ns"], flush=True)


if __name__ == "__main__":
    main()
