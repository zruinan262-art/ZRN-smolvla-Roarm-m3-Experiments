"""Independent momentum audit at interrupted geometric holds.

The only extra readings are taken after each existing servo step. We check
the time of the original interruption, with one tick to either side, and
never change the signals available for control or scoring.
"""
import argparse
import csv
import ctypes as ct
import json
from pathlib import Path
import subprocess
import tempfile

from manifold import trace_hash
from reproduce import (EXAMPLE, HERE, MESHES, PROFILES, check, geometry, mechanics,
                       np)
from evaluate import evaluate, longest

SEPARATIONS = HERE.parent / "M2-038" / "separation.csv"


class BalanceArm(mechanics.Sim):
    """Query solver points once the normal controller and logger have finished."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.after = self.lib.positiveImpulse
        self.after.argtypes = (ct.c_void_p, ct.c_void_p)
        self.after.restype = None
        self.extra = []

    def step(self, y, stage, grip=False, vmax=1.0):
        super().step(y, stage, grip, vmax)
        extra = np.zeros((2, 6), np.float64)
        self.after(self.obj, extra.ctypes.data)
        self.extra.append(extra)


def gaps():
    with SEPARATIONS.open(newline="") as f:
        return [row for row in csv.DictReader(f) if row["first_gap_ticks"]]


def run(config, scenes, entry):
    i = int(entry["scene"])
    variant = entry["profile"]
    height, friction, hz = PROFILES[variant]
    scene = scenes["trials"][i]
    assert int(scene["id"]) == i and hz == int(entry["hz"])
    mechanics.joints[2][2, 3] = height / 1000 - mechanics.joints[0][2, 3]
    settings = dict(config["settings"], seed=scene["seed"], pt=scene["pt"],
                    mu=friction, hz=hz)
    arm = BalanceArm("geometry", q=np.array(scenes["initial_q"]), **settings)
    geometry(arm)
    a = np.asarray(arm.log)
    drive = np.asarray(arm.drive)
    assert drive.shape == (len(a), 21)
    trace = dict(a=a, init=arm.initial, sub=np.asarray(arm.sub),
                 drive=drive, y=np.asarray(arm.control))
    metrics = evaluate(trace, hz, np.array(config["box_mm"][:2]), arm.torque)
    assert not check(metrics, i, variant, "geometry")

    bilateral = ((a[:, 12].astype(int) & 96) == 96) & (a[:, 36] > .001) & (a[:, 38] > .001)
    free = bilateral & (a[:, 8] * 1000 >= 42.5) & (a[:, 51] == 0)
    _, t = longest(free)
    assert abs(t / hz - float(entry["break_s"])) < 1.e-8
    assert np.flatnonzero(free[t:])[0] == int(entry["first_gap_ticks"])
    assert arm.hz == hz and 2 <= t < len(a) - 1
    indices = np.array([t - 1, t, t + 1])
    if arm.sub:
        assert not np.isin(indices, trace["sub"][:, 0]).any()
    assert not (a[indices, 12].astype(int) & 31).any()
    assert not (a[indices, 51] != 0).any()
    sha = trace_hash(a)
    rows = []
    for tick in indices:
        measured = (a[tick, 9:12] - a[tick - 1, 9:12]) * hz
        from_velocity = settings["mass"] * (measured - [0, 0, -9.81])
        recorded = drive[tick, -3:]
        probe = arm.extra[tick]
        additional = probe[:, 3:].sum(axis=0) * hz
        recorded_error = np.linalg.norm(from_velocity - recorded)
        remaining = np.linalg.norm(from_velocity - recorded - additional)
        output = dict(scene=i, profile=variant, hz=hz, trace_sha256=sha,
                      offset=int(tick - t), tick=int(tick), mass_kg=settings["mass"],
                      positive_normal_N=probe[:, 2].sum() * hz,
                      recorded_error_N=recorded_error, remaining_error_N=remaining)
        for label, xyz in (("prior_v", a[tick - 1, 9:12]), ("final_v", a[tick, 9:12]),
                           ("logged_F", recorded), ("additional_F", additional)):
            output.update({label + "_" + k: x for k, x in zip("xyz", xyz)})
        rows.append(output)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--include", type=Path, default=Path("/usr/include/bullet"))
    parser.add_argument("--meshes", type=Path, default=MESHES)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Specify a new output path")
    config = json.loads((EXAMPLE / "config.json").read_text())
    scenes = json.loads((HERE / "scenes.json").read_text())
    with tempfile.TemporaryDirectory() as folder:
        solver = Path(folder) / "observed.so"
        subprocess.run(["g++", "-O3", "-fPIC", "-shared", "-I" + str(args.include),
                        "-I" + str(EXAMPLE), str(HERE / "balance.cpp"), "-o", str(solver),
                        "-lBulletDynamics", "-lBulletCollision", "-lLinearMath"], check=True)
        mechanics.configure(config, args.meshes, solver)
        data = []
        for entry in gaps():
            run_rows = run(config, scenes, entry)
            data.extend(run_rows)
            sample = run_rows[1]
            print(sample["scene"], sample["profile"], "residual (N)",
                  sample["recorded_error_N"], sample["remaining_error_N"], flush=True)
        with args.out.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)


if __name__ == "__main__":
    main()
