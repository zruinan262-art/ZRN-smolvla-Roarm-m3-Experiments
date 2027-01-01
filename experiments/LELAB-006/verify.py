"""Recompute the public January update from derived tables. Python 3.9+, no device I/O."""
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def flag(row, field):
    check(row[field] in {"True", "False"}, f"Invalid {field}")
    return row[field] == "True"


def paired_opening():
    pairs = rows("M2-042/pairs.csv")
    check(len(pairs) == len({r["pair"] for r in pairs}) == 37, "Pair count")
    for model, expected in [("R6", (15, 7, 8, 31)), ("R7", (14, 7, 7, 31))]:
        values = [(float(r[model + "_open"]), float(r[model + "_hold"])) for r in pairs]
        check(all(math.isfinite(x) for v in values for x in v), "Nonfinite angle")
        counts = (sum(a > 5 for a, b in values), sum(b > 5 for a, b in values),
                  sum(a > 5 >= b for a, b in values), sum(a > b for a, b in values))
        check(counts == expected, model + " opening counts")
        print(model, "open, false open, pair correct, ordered", counts)


def gains():
    groups = defaultdict(list)
    labels = dict(A0="1.0", A1="1.5", A2="2.0", A3="3.0", A4="4.0", Oracle="")
    for r in rows("M2-043/gains.csv"):
        check(r["alpha"] == labels[r["group"]], "Gain")
        groups[r["model"], r["group"]].append(r)
        check(not flag(r, "pick") and not flag(r, "place"), "Gain outcome")
    check(len(groups) == 12, "Gain groups")
    for model, expected in [("R6", [1, 5, 4, 6, 6]), ("R7", [2, 1, 3, 5, 5])]:
        openings = []
        for label in labels:
            group = groups[model, label]
            check(sorted(r["cell"] for r in group) == list("ABCDEF"), "Scene coverage")
            close = sorted(r["cell"] for r in group if flag(r, "near"))
            check(close == ([] if label == "Oracle" else ["B", "E"]), "Approach")
            if label != "Oracle":
                openings.append(sum(flag(r, "open") for r in group))
        check(openings == expected, "Active opening")
        print(model, "active openings per gain", openings)


def trajectory():
    # Match on all three fields. A repeated position is not a new independent site.
    groups = defaultdict(dict)
    for r in rows("M2-044/shifts.csv"):
        key = (r["model"], int(r["rep"]), r["cell"])
        mask = int(r["mask"])
        check(mask not in groups[key], "Duplicate run")
        shift = float(r["shift3"])
        check(math.isfinite(shift) and shift >= 0, "Invalid distance")
        groups[key][mask] = shift
        check(not flag(r, "pick") and not flag(r, "place"), "Pick outcome")
    check(set(groups) == {(m, n, c) for m in ["R6", "R7"]
                          for n in range(4) for c in "ABCDEF"}, "Pair keys")
    for (_, rep, _), group in groups.items():
        masks = {-1, 0, 1, 2, 7, 9}
        check(set(group) == (masks | {3, 4, 5, 6} if rep == 0 else masks), "Mask coverage")
        check(group[-1] == 0, "Reference shift")
    check(sum(map(len, groups.values())) == 336, "Run count")
    for mask, expected in [(-1, 93.24), (0, 108.73), (1, 103.57), (2, 109.10), (7, 92.73), (9, 99.03)]:
        distances = [float(r["min_mm"]) for r in rows("M2-044/shifts.csv") if int(r["mask"]) == mask]
        check(round(median(distances), 2) == expected, "Closest approach")
    wins = sum(g[1] < g[2] for g in groups.values())
    check(wins == 47, "Paired comparison")
    print("State-only closer than wrist-only", wins, "/", len(groups))
    for mask, expected in [(0, 52.95), (1, 6.07), (2, 41.28), (7, 0), (9, 6.07)]:
        value = median(g[mask] for g in groups.values())
        check(round(value, 2) == expected, "Median shift")
        print("Mask", mask, "median at 3 s", f"{value:.2f} mm")


def timing():
    [t] = rows("CAL-001/timing.csv")
    counts = tuple(int(t[k]) for k in ("queries", "decoded", "paired"))
    check(counts == (300, 300, 177), "Timing totals")
    print("Dual-camera host-time criterion", f"{counts[2]/counts[1]:.1%}")


if __name__ == "__main__":
    paired_opening()
    gains()
    trajectory()
    timing()
