"""Audit the December 28 aggregate tables without hardware, model files or packages."""

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def clearance(records):
    """Windows can have several flags. Count each observed combination once."""
    totals = {}
    seen = set()
    for row in records:
        group = row["batch"]
        flags = tuple(int(row[key]) for key in (
            "outside_urdf", "tcp_nonpositive", "mesh_nonpositive", "bound_nonpositive"
        ))
        joint, tcp, mesh, bound = flags
        count = int(row["windows"])
        check(count > 0 and set(flags) <= {0, 1}, f"Invalid flag or count in {group}")
        check(mesh <= bound, f"Lower bound inconsistent with sampled mesh in {group}")
        check((group, flags) not in seen, f"Duplicate flag combination in {group}")
        seen.add((group, flags))
        # A TCP-only review misses a sampled intersection when all target TCPs are above.
        values = (1, joint, mesh, bound, mesh * (1 - tcp))
        sums = totals.setdefault(group, [0] * len(values))
        for i, value in enumerate(values):
            sums[i] += count * value
    return totals


def main():
    totals = clearance(rows(HERE / "clearance.csv"))
    labels = {
        "reference14": "Reference predictions",
        "prediction67": "EP-067 predictions",
        "demo67": "EP-067 demonstration",
        "demo20": "EP-020 demonstration",
        "demo21": "EP-021 demonstration",
        "demo23": "EP-023 demonstration",
    }
    check(totals.keys() == labels.keys(), "Unexpected clearance batches")
    report = (HERE / "README.md").read_text(encoding="utf-8").splitlines()
    for group, label in labels.items():
        line = "| " + " | ".join([label, *map(str, totals[group])]) + " |"
        check(line in report, f"Report disagrees with {group}")
        print(line)
    n = sum(values[0] for values in totals.values())
    check(n == 1907, "Incomplete window inventory")
    _, _, sampled, lower, missed = totals["prediction67"]
    print(f"{n:,} windows. EP-067 predictions: {missed}/{sampled} missed by TCP alone,"
          f" {lower - sampled} additional windows unresolved by the bound.")

    trials = rows(HERE.parent / "M2-039" / "scenes.csv")
    r6 = [r for r in trials if r["model"] == "R6"]
    check(sorted(r["cell"] for r in r6) == list("ABCDEF"), "Missing or duplicate scene")
    near = sorted(r["cell"] for r in r6 if float(r["min_mm"]) <= 50)
    check(near == ["B", "E"] and all(r["touched"] == "0" for r in r6), "Scene mismatch")
    print("Archived Bullet trials: B and E within 50 mm, no contact across six scenes.")

    data = rows(HERE.parent / "M2-041" / "benchmark.csv")
    runs = {r["run"]: r for r in data}
    check(len(data) == len(runs) == 7, "Missing or duplicate benchmark")
    for key in ("A", "B", "C", "D", "BG2", "CG2", "CG2Long"):
        r = runs[key]
        calls = int(r["calls"])
        check(calls == (100 if key == "CG2Long" else 30), f"Wrong run length in {key}")
        check(0 <= int(r["below_200_ms"]) <= calls, f"Invalid timing count in {key}")
        check(0 < float(r["median_ms"]) <= float(r["p95_ms"]), f"Bad percentiles in {key}")
    cg = float(runs["CG2"]["mean_ms"])
    for key in ("A", "C"):
        ratio = float(runs[key]["mean_ms"]) / cg
        print(f"{key} / CG2 mean latency: {ratio:.2f}x")
    for key in ("CG2", "CG2Long"):
        r = runs[key]
        print(f"{key}: {r['below_200_ms']}/{r['calls']} calls below 200 ms, P95 {r['p95_ms']} ms.")


if __name__ == "__main__":
    main()
