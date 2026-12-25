"""Verify paired changes in trial length and the number of targets per query.

The network operated in feedback in the original simulated experiment. This
public check uses logged target sequences to reconstruct the physical response.
The 60 s trials share a 24 s prefix, while more frequent queries change the path.
"""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from reproduce import (EXAMPLE, HERE, MESHES, PROFILES, evaluate, mechanics,
                       read_commands, replay, solver_context)

PRIMARY_TICKS = 24 * 240
PRIMARY_TARGETS = 24 * 5
KEYS = {(model, i) for model in ("R4C", "C") for i in range(6)}


def rows(filename):
    with (HERE / filename).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def key(row):
    return row["model"], int(row["scene"])


def verify_commands():
    prefix = {key(r): r for r in rows("prefix.csv")}
    primary = {key(r): r for r in rows("diagnostics.csv")}
    extended = {key(r): r for r in rows("extensions.csv")
                if r["horizon_s"] == "60" and r["actions"] == "5"}
    assert set(prefix) == KEYS == set(extended) and KEYS <= set(primary)
    assert len(prefix) == len(rows("prefix.csv"))
    suffix = defaultdict(list)
    for row in rows("extended_commands.csv"):
        k = key(row)
        assert int(row["index"]) == len(suffix[k]) + PRIMARY_TARGETS
        suffix[k].append([float(row[f"J{i}"]) for i in range(1, 7)])
    assert set(suffix) == KEYS
    for model, scene in sorted(KEYS):
        case = model, scene
        record, start, end = prefix[case], primary[case], extended[case]
        first = read_commands(model, scene)
        more = np.asarray(suffix[case], dtype=float)
        assert first.shape == (120, 6) and np.isfinite(more).all()
        assert start["cell"] == end["cell"] == record["cell"]
        assert start["seed"] == end["seed"] and start["checkpoint"] == end["checkpoint"]
        assert end["horizon_s"] == record["horizon"] == "60"
        assert len(more) == int(record["added_queries"]) * 5
        assert int(end["n_cmd"]) == len(first) + len(more) == 5 * int(end["n_queries"])
        assert int(end["n_queries"]) <= 60
        assert int(end["table_ticks"]) - int(start["table_ticks"]) == int(record["added_table_ticks"])
        assert float(start["min_mm"]) == float(record["first_min_mm"])
        assert float(end["min_mm"]) == float(record["final_min_mm"])
        assert np.isclose(float(start["min_mm"]) - float(end["min_mm"]), float(record["improvement_mm"]))
        assert float(record["improvement_mm"]) >= -1e-8
        for size, part in ((24, "prefix"), (int(end["n_queries"]), "complete")):
            all_commands = np.vstack([first, more])[:size * 5].astype("<f4")
            seeds = (5601000 + 1000 * scene + 5 * np.arange(size)).astype("<i8")
            assert sha256(all_commands.tobytes()).hexdigest() == record[f"raw_{part}_sha256"]
            assert sha256(seeds.tobytes()).hexdigest() == record[f"flow_seeds_{part}_sha256"]
        yield model, scene, more, record, end


def replanning_cases():
    """Check 24 s, three-target execution against the same six primary scenes."""
    baseline = {key(r): r for r in rows("diagnostics.csv")}
    variants = {key(r): r for r in rows("extensions.csv") if r["actions"] == "3"}
    summary = rows("replanning.csv")
    cases = {(r["actions"], key(r)): r for r in summary}
    commands = defaultdict(list)
    for row in rows("three-step-commands.csv"):
        k = key(row)
        assert int(row["index"]) == len(commands[k])
        commands[k].append([float(row[f"J{i}"]) for i in range(1, 7)])
    assert set(commands) == set(variants) == {("C", i) for i in range(6)}
    assert len(cases) == len(summary) == 12
    for k in sorted(variants):
        model, scene = k
        initial = read_commands(model, scene)
        alternative = np.asarray(commands[k], dtype=float)
        assert initial.shape == alternative.shape == (120, 6)
        assert np.allclose(initial[:3], alternative[:3], rtol=0, atol=1e-8)
        assert np.isfinite(alternative).all()
        for length, table, targets in [(5, baseline, initial), (3, variants, alternative)]:
            check = cases[str(length), k]
            result = table[k]
            assert int(result["n_queries"]) * length == 120
            for field in ("cell", "seed", "near", "touched", "both", "pick", "placed", "table_ticks"):
                assert check[field] == result[field]
            assert float(check["min_mm"]) == float(result["min_mm"])
            assert sha256(targets.astype("<f4").tobytes()).hexdigest() == check["raw_cmd_sha256"]
        yield model, scene, alternative, cases["3", k], variants[k]


def verify_physics(config, scenes, model, scene, targets, record, row):
    def audit(trace, hz):
        assert hz == 240
        a = trace["a"]
        assert len(a) == int(row["n_cmd"]) * 48
        if row["actions"] == "3":
            assert len(a) == PRIMARY_TICKS
            assert sha256(a.astype("<f8").tobytes()).hexdigest() == record["result_sha256"]
            return
        assert int(((a[PRIMARY_TICKS:, 63].astype(int) & 1) > 0).sum()) == int(record["added_table_ticks"])
        for name in ("a", "drive"):
            for part, data in (("prefix", trace[name][:PRIMARY_TICKS]), ("complete", trace[name])):
                actual = sha256(data.astype("<f8").tobytes()).hexdigest()
                if actual != record[f"{name}_{part}_sha256"]:
                    raise ValueError(f"{model} {scene} {name} {part} differs. Check the build and solver.")
    height, friction, hz = PROFILES["nominal"]
    item = scenes["trials"][scene]
    assert item["id"] == scene and item["seed"] == int(row["seed"])
    mechanics.joints[2][2, 3] = height / 1000 - mechanics.joints[0][2, 3]
    settings = dict(config["settings"], seed=item["seed"], pt=item["pt"], mu=friction, hz=hz)
    arm = mechanics.Sim(model, q=np.array(scenes["initial_q"]), **settings)
    full = targets if row["actions"] == "3" else np.vstack([read_commands(model, scene), targets])
    replay(arm, full)
    trace = dict(a=np.asarray(arm.log), init=arm.initial, sub=np.asarray(arm.sub),
                 drive=np.asarray(arm.drive), y=np.asarray(arm.control), raw=full)
    audit(trace, hz)
    scores = evaluate(trace, hz, np.array(config["box_mm"][:2]), arm.torque)
    for name in ("near", "touched", "both", "stable", "lift", "physical_grasp", "pick", "placed"):
        assert int(scores[name]) == int(row[name]), (model, scene, name)
    assert scores["veto"] == row["strict"]
    assert abs(scores["min_mm"] - float(row["min_mm"])) < .01


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integrate", action="store_true", help="Rebuild long-horizon and three-target trials with the CPU solver")
    parser.add_argument("--meshes", type=Path, default=MESHES)
    parser.add_argument("--include", type=Path, default=Path("/usr/include/bullet"))
    args = parser.parse_args()
    records = list(verify_commands())
    print(len(records), "extensions,", sum(len(item[2]) for item in records), "new simulated targets")
    updates = list(replanning_cases())
    print(len(updates), "replanning trials with 40 queries each")
    if args.integrate:
        config = json.loads((EXAMPLE / "config.json").read_text())
        scenes = json.loads((HERE / "scenes.json").read_text())
        with solver_context(config, args.meshes, args.include):
            for item in records + updates:
                verify_physics(config, scenes, *item)
                print(item[0], item[1], "targets per query", item[-1]["actions"], "trajectory verified", flush=True)


if __name__ == "__main__":
    main()
