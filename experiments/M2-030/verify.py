"""Check the published summaries without loading robot or policy modules."""
import csv
from pathlib import Path
from statistics import median


def read(name):
    with Path(__file__).with_name(name).open(encoding="utf-8") as source:
        return list(csv.DictReader(source))


def main():
    episodes = read("episodes.csv")
    assert len({row["episode"] for row in episodes}) == len(episodes) == 12
    keys = ("slots", "paired", "labels_027", "labels_028", "w5", "w10")
    assert [sum(int(r[k]) for r in episodes) for k in keys] == [
        6928, 6826, 5492, 5706, 4020, 2642
    ]
    for h, depth in [(123.059, 15.67), (126.059, 12.67), (136, 2.73)]:
        values = [max(0, 136 - h - float(r["min_fixed_z_mm"])) for r in episodes]
        assert round(median(values), 2) == depth
    rows = read("trials.csv")
    trials = {r["name"]: r for r in rows if r["eligible"] == "True"}
    assert (len(rows), len(trials)) == (305, 297)
    assert sum(r["pick"] == "True" for r in trials.values()) == 116
    assert sum(r["placed"] == "True" for r in trials.values()) == 62
    for prefix, count in [("DA", 0), ("DB", 0), ("DC", 0), ("lift", 3)]:
        group = [trials[prefix + r["episode"][-3:]] for r in episodes]
        assert sum(r["pick"] == "True" for r in group) == count
    for controller in ("V16", "V18"):
        assert trials[controller + "pure"]["pick"] == "False"
        assert trials[controller + "hybrid"]["placed"] == "True"
    for name in ("skin1", "skin4", "check0", "check1", "check2", "sameStart"):
        assert trials[name]["placed"] == "True"
    for i, passes in enumerate([0, 0, 1, 3, 3, 3, 3, 3]):
        names = [f"friction{i}_{j}" for j in range(3)]
        if i == 4:
            names[0] = "skin1"
        assert sum(trials[n]["placed"] == "True" for n in names) == passes
    print("Episode, geometry, replay, controller and friction checks passed.")


if __name__ == "__main__":
    main()
