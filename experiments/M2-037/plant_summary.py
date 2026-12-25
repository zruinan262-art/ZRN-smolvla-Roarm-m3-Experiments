"""Validate matched command streams and summarize plant-only perturbations.

The source is a set of 90 simulated command sequences, each integrated four
ways. The three variants are dependent interventions on the same sequence.
"""
import argparse
from collections import defaultdict, Counter
import csv
import hashlib
import math
from pathlib import Path
from statistics import median
import struct

ROOT = Path(__file__).resolve().parent
PROFILES = {"nominal": (136, 1, 240), "friction": (136, .8, 240),
            "lower_shoulder": (126.059, 1, 240), "time_step": (136, 1, 480)}
GROUPS = ("R4C", "R4F", "A", "B", "C")
FLAGS = ("near", "touched", "both", "stable", "lift", "physical_grasp", "pick", "placed", "table")


def rows(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def key(r):
    return r["model"], int(r["scene"])


def commands():
    digests = defaultdict(hashlib.sha256)
    counts = Counter()
    for r in rows("simulated_commands.csv"):
        k = key(r)
        assert counts[k] == int(r["index"])
        counts[k] += 1
        values = [float(r[f"J{i}"]) for i in range(1, 7)]
        assert all(math.isfinite(v) for v in values)
        digests[k].update(struct.pack("<6d", *values))
    assert set(counts.values()) == {120} and len(digests) == 90
    return {k: v.hexdigest() for k, v in digests.items()}


def verify():
    hashes = commands()
    nominal = {key(r): r for r in rows("trials.csv")
               if r["profile"] == "nominal" and r["model"] in GROUPS}
    diag = {key(r): r for r in rows("diagnostics.csv")}
    assert set(hashes) == set(nominal) == set(diag)
    records = defaultdict(dict)
    for r in rows("plant.csv"):
        k, profile = key(r), r["profile"]
        assert r["targets_sha256"] == hashes[k]
        assert r["cell"] == nominal[k]["cell"]
        assert profile not in records[k]
        height, mu, hz = PROFILES[profile]
        assert (float(r["height_mm"]), float(r["friction"]), int(r["hz"])) == (height, mu, hz)
        assert all(int(r[x]) in (0, 1) for x in FLAGS)
        assert not int(r["pick"]) or int(r["physical_grasp"]) and not r["veto"]
        assert not int(r["placed"]) or int(r["pick"])
        assert float(r["sum_peak_N"]) >= max(float(r[x]) for x in ("fixed_peak_N", "moving_peak_N"))
        assert math.isclose(float(r["guard_s"]), int(r["guard_ticks"]) / hz, abs_tol=1e-10)
        if profile == "nominal":
            assert all(r[x] == nominal[k][x] for x in (*FLAGS, "veto"))
            assert int(r["guard_ticks"]) == int(nominal[k]["table_ticks"])
            for x in ("min_mm", "peak_mm", "depth_mm"):
                assert abs(float(r[x]) - float(nominal[k][x])) < .01
            assert abs(float(r["sum_peak_N"]) - float(diag[k]["normal_peak_N"])) <= .05
        records[k][profile] = r
    assert set(records) == set(nominal)
    assert all(set(case) == set(PROFILES) for case in records.values())
    return records


def report(records):
    for model in GROUPS:
        series = [records[model, i] for i in range(18)]
        for profile in PROFILES:
            block = [r[profile] for r in series]
            results = {k: sum(int(r[k]) for r in block) for k in FLAGS}
            force = [float(r["sum_peak_N"]) for r in block]
            counts = Counter(code for r in block for code in r["veto"].split("|") if code)
            yield {
                "model": model, "profile": profile, "n": len(series), **results,
                "touch_gained": sum(r[profile]["touched"] > r["nominal"]["touched"] for r in series),
                "touch_lost": sum(r[profile]["touched"] < r["nominal"]["touched"] for r in series),
                "peak_normal_N": max(force),
                "median_min_mm": median(float(r["min_mm"]) for r in block),
                "median_guard_s": median(float(r["guard_s"]) for r in block),
                "torque_veto": counts["torque"], "penetration_veto": counts["penetration"],
            }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    destination = parser.parse_args().out
    result = verify()
    table = list(report(result))
    for r in table:
        print(r["model"], r["profile"], "touches", r["touched"], "picks", r["pick"],
              "max N", round(r["peak_normal_N"], 3))
    if destination:
        with destination.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(table)
