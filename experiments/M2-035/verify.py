"""Audit consistency of the released tables and exercise cutoff edge cases.

Run directly using Python 3.10 or later. Raw media are outside the public release.
"""
import csv
from dataclasses import replace
from pathlib import Path
from statistics import mean

from causal import MS, Feedback, Frame, choose, edge, starts, target_window

HERE = Path(__file__).resolve().parent


def records(name):
    with (HERE / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def total(rows, field):
    return sum(int(r[field]) for r in rows)


def test_cutoff():
    # Boundary fixtures only. They never contribute to an experimental statistic.
    q = (0.,) * 6
    limits = [(-1., 1.)] * 6
    first = Feedback("a", 0, 97 * MS, 100 * MS, q)
    a = Frame(0, 50 * MS, "x")
    b = Frame(0, 61 * MS, "y")
    pair = choose(first, [a], [b], None)
    assert pair and pair.front == a
    assert choose(None, [a], [b], None) is None
    assert choose(first, [a], [a], None) is None
    assert choose(first, [a], [b], None, require_receipt=True) is None
    assert choose(first, [replace(a, available=90 * MS)],
                  [replace(b, available=100 * MS)], None, require_receipt=True)
    for invalid in [replace(a, stamp=a.stamp - 1), replace(a, stamp=100 * MS + 1),
                    replace(a, available=100 * MS + 1), replace(a, repeat=True),
                    replace(a, slot=1)]:
        assert choose(first, [invalid], [b], None) is None

    second = Feedback("a", 1, 312 * MS, 315 * MS, q)
    c = Frame(1, 282 * MS, "u")
    d = Frame(1, 315 * MS, "v")
    e = Frame(1, 309 * MS, "w")
    right = choose(second, [d, c], [e], pair)
    assert right.front == c and edge(pair, right, limits)
    assert not edge(pair, choose(second, [d], [e], pair), limits)
    assert not edge(pair, None, limits)
    assert not edge(pair, replace(right, state=replace(second, episode="b")), limits)
    assert not edge(pair, replace(right, state=replace(second, q=(.21,) * 6)), limits)
    future = [Feedback("a", j, (97 + j * 200) * MS, (100 + j * 200) * MS, q)
              for j in range(1, 6)]
    assert target_window(pair, future, limits) == (q,) * 5
    assert target_window(pair, [None] + future[1:], limits) is None
    assert target_window(pair, future[1:] + [None], limits) is None
    assert target_window(pair, future[:4] + [replace(future[-1], episode="b")], limits) is None
    assert list(starts([True] * 5 + [False] + [True] * 6, 5)) == [0, 6, 7]


def verify():
    rows = records("screening")
    assert len({r["row"] for r in rows}) == len(rows) == 36
    assert sum(int(r["suitable5"]) > 0 for r in rows) == 35
    pairs = {(r["cohort"], r["version"]): r for r in records("pairing")}
    assert len(pairs) == 21
    for (name, version), counts in pairs.items():
        split = "validation" if name == "valid" else name
        sub = [r for r in rows if r["split"] == split or r["cohort"] == name]
        if name in ("h6", "n18"):
            parent = "h12" if name == "h6" else "n24"
            sub = [r for r in rows if r["cohort"] == parent and r["split"] == "train"]
        assert int(counts["n"]) == len(sub)
        for field in ("valid", "w1", "w5", "w10"):
            assert total(sub, version + "_" + field) == int(counts[field])
        for field in ("slots", "feedback"):
            assert total(sub, field) == int(counts[field])
        assert int(counts["valid"]) == (int(pairs[name, "R0"]["valid"])
                                        + int(counts["rescued"]) - int(counts["lost"]))
        if version == "R2":
            assert total(sub, "suitable5") == int(counts["keep_5"])
            assert int(counts["above_rx"]) == 0

    for name in ["h12", "n24"]:
        sub = [r for r in rows if r["cohort"] == name]
        print(name, "mean recording (s)", round(mean(float(r["duration_s"]) for r in sub), 2))
    changes = records("changes")
    for version in ("R1", "R2"):
        for k in ("1", "5", "10"):
            delta = sum(int(r["n"]) * (1 if r["change"] == "gain" else -1)
                        for r in changes if (r["version"], r["length"]) == (version, k))
            assert int(pairs["n24", version]["w" + k]) == int(pairs["n24", "R0"]["w" + k]) + delta
            print(version, "change in", k, "step windows relative to R0", delta)

    grid = records("grid")
    retries = records("retries")
    assert len(retries) == 24
    for r in retries:
        assert int(r["first_scored_success"]) == (int(r["failures"]) == 0)
        assert int(r["first_record_success"]) == (int(r["first_scored_success"]) == 1
                                                   and int(r["camera_interruptions"]) == 0)
    for i, expected in enumerate([10, 6, 3, 2], start=1):
        part = [r for r in retries if int(r["block"]) == i]
        assert sorted(r["cell"] for r in part) == list("ABCDEF")
        assert sorted(int(r["order"]) for r in part) == list(range(1, 7))
        assert total(part, "failures") == expected
    for cell in grid:
        part = [r for r in retries if r["cell"] == cell["cell"]]
        assert total(part, "failures") == int(cell["fail"])
        assert total(part, "camera_interruptions") == int(cell["interrupt"])
    assert [total(grid, k) for k in ("success", "fail", "interrupt")] == [24, 21, 3]
    for r in grid:
        assert sum(int(n) for k, n in r.items() if k not in ("cell", "success", "fail", "interrupt")) == int(r["fail"])
    coverage = {r["reference"]: r for r in records("coverage")}
    for group, name, version, key in [("h6", "h6", "R0", "w1"), ("merged", "train", "R0", "w1"),
                                        ("train_seen", "train", "R2", "keep_5")]:
        item = coverage[group]
        assert item["starts"] == pairs[name, version][key]
        assert item["queries"] == pairs["test", "R0"]["w1"]
        assert int(item["two_episodes_within5"]) <= int(item["within5"]) <= int(item["queries"])
    assert all(int(x["pool"]) == int(pairs["h6", "R0"]["w5"]) for x in records("round4"))
    print("Verified 36 screening rows, 21 pairing totals, grid counts and denominators.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the checks execute.")
    test_cutoff()
    verify()
