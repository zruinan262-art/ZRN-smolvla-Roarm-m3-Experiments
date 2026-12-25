"""When did the simulated arm leave the range of familiar six-joint poses?

Recalculate the run and group statistics from distances, without disclosing
the physical demonstrations. Future candidate data do not change a trajectory.
"""
import csv
from pathlib import Path
from statistics import median

import numpy as np

ROOT = Path(__file__).resolve().parent
ORDER = ("R4C", "R4F", "A", "B", "C")
QUERIES = 121  # Initial posture plus 120 executed 5 Hz endpoints.


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def event(d):
    """Return sample indices for the first excursion and subsequent return."""
    starts = np.flatnonzero(np.convolve((d > 10).astype(int), np.ones(3, int), "valid") == 3)
    if not starts.size:
        return None, None
    first = int(starts[0])
    returned = np.flatnonzero(d[first + 3:] <= 5)
    return first, int(first + 3 + returned[0]) if returned.size else None


def summarize(rows, align, base):
    """One contribution per simulation. Each dictionary is scored separately."""
    slots = {(r["model"], int(r["scene"]), int(r["step"])): r for r in rows}
    assert len(slots) == len(rows) == len(ORDER) * 18 * QUERIES
    for model in ORDER:
        for kind in ("R2", "R2Q"):
            records = []
            for scene in range(18):
                key = (model, scene)
                trace = [slots[model, scene, i] for i in range(QUERIES)]
                dist = np.array([float(r[kind + "_deg"]) for r in trace])
                assert np.isfinite(dist).all() and dist.min() >= 0
                assert all(float(r["R2Q_deg"]) <= float(r["R2_deg"]) + 1e-8 for r in trace)
                first, back = event(dist)
                # Latest 5 Hz endpoint at or before the pre-contact closest tick.
                best = int(round(float(align[key]["nearest_s"]) * 240)) // 48
                assert 0 <= best < QUERIES
                if kind == "R2":
                    row = base[key]
                    assert abs(np.median(dist) - float(row["nn_median"])) < 1e-7
                    assert abs(np.mean(dist <= 5) - float(row["within5_fraction"])) < 1e-7
                    for index, name in ((first, "first_3slots_gt10deg"), (back, "first_return_5deg_s")):
                        assert row[name] == "" if index is None else abs(float(row[name]) - index / 5) < 1e-7
                records.append((first, back, best, dist, trace))
            times = [first / 5 for first, *_ in records if first is not None]
            leading = [row[first][kind + "_max_axis"] for first, _, _, _, row in records if first is not None]
            assert set(leading) <= set("J" + str(i) for i in range(1, 7))
            yield dict(
                model=model, dictionary=kind, scenes=len(records), excursions=len(times),
                median_first_s=median(times) if times else "",
                returned=sum(back is not None for _, back, *_ in records),
                onset_by_closest=sum(first is not None and first <= best for first, _, best, *_ in records),
                confirmed_by_closest=sum(first is not None and first + 2 <= best for first, _, best, *_ in records),
                median_at_closest_deg=median(d[j] for _, _, j, d, _ in records),
                closest_within_5=sum(int(d[j] <= 5) for _, _, j, d, _ in records),
                fraction_within_5=np.mean([np.mean(d <= 5) for _, _, _, d, _ in records]),
                **{f"J{i}_dominant": leading.count(f"J{i}") for i in range(1, 7)})


def paired_metadata():
    def table(name):
        rows = read(ROOT.parent / "M2-037" / name)
        return {(r["model"], int(r["scene"])): r for r in rows}
    return table("alignment.csv"), table("diagnostics.csv")


def main():
    assert event(np.array([1, 10, 11, 11, 5])) == (None, None)
    assert event(np.array([3, 12, 11, 11, 6, 5])) == (1, 5)
    assert event(np.array([11, 11, 11])) == (0, None)
    results = list(summarize(read(ROOT / "distances.csv"), *paired_metadata()))
    published = read(ROOT / "support.csv")
    assert len(results) == len(published) == 10
    for row, reference in zip(results, published):
        for k, v in row.items():
            if isinstance(v, str):
                assert v == reference[k]
            else:
                assert abs(v - float(reference[k])) < 1e-7
        print(row["model"], row["dictionary"], row["excursions"], "excursions,",
              row["returned"], "returns,", row["confirmed_by_closest"], "by closest approach")


if __name__ == "__main__":
    main()
