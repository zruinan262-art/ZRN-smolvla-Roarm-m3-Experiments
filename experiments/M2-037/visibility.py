"""Count ball-dependent pixels in simulated policy inputs.

Each row in visibility.csv is a single actual policy query. It gives the
number of pixels changed by at least 8/255 in one or more RGB channels in
an offline color contrast. This script recomputes the trial statistics,
not the private rendering pass. All times are seconds from simulated start.
"""
import argparse
import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODELS = ("R4C", "R4F", "A", "B", "C")
HZ = 240
TICKS_PER_QUERY = 240
DURATION = 24


def read(name):
    with (ROOT / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def query(time):
    """The decision that drove the tick ending at time, including integer endpoints."""
    ticks = round(float(time) * HZ)
    assert 0 < ticks <= DURATION * HZ
    return (ticks - 1) // TICKS_PER_QUERY


def panel():
    cases = {(m, i): {} for m in MODELS for i in range(18)}
    poses = read("alignment.csv")
    anchors = {(r["model"], int(r["scene"])): r for r in poses if r["model"] in MODELS}
    assert set(cases) == set(anchors)
    for r in read("visibility.csv"):
        identity = r["model"], int(r["scene"])
        decision = int(r["decision_s"])
        assert decision not in cases[identity]
        counts = tuple(int(r[k]) for k in ("global_pixels", "wrist_pixels"))
        assert all(0 <= v <= 256 * 256 for v in counts)
        cases[identity][decision] = counts
    for pair, states in cases.items():
        assert set(states) == set(range(DURATION))
        anchor = anchors[pair]
        last = query(anchor["touch_s"]) if anchor["touch_s"] else DURATION - 1
        chosen = query(anchor["nearest_s"])
        assert chosen <= last
        yield pair, states, chosen, last, bool(anchor["touch_s"])


def summarize(records, threshold):
    """A pre-contact trial includes all queries up to the one that drove first contact."""
    for (model, scene), states, chosen, end, hit in records:
        visible = [(states[i][0] >= threshold, states[i][1] >= threshold)
                   for i in range(end + 1)]
        g, w = visible[chosen]
        yield dict(model=model, scene=scene, window=chosen,
                   initial_global=visible[0][0], initial_wrist=visible[0][1],
                   ever_global=any(g for g, w in visible), ever_wrist=any(w for g, w in visible),
                   global_only=g and not w, wrist_only=w and not g,
                   both=g and w, neither=not (g or w), nearest_global=g, nearest_wrist=w,
                   contact=hit, last_global=hit and visible[-1][0], last_wrist=hit and visible[-1][1])


def count(items, model, name):
    return sum(item[name] for item in items if item["model"] == model)


def plot(items):
    spec = importlib.util.spec_from_file_location("style", ROOT.parent / "M2-036/figures.py")
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    fig, (a, b) = style.plot_pair(
        "Which camera showed the ball during approach?",
        "M2-037   /   18 simulated trials per policy   /   One observation pair per second   /   At least 12 ball-dependent pixels",
        (11.8, 5.55))
    fig.subplots_adjust(left=.078, right=.97, bottom=.227, top=.68, wspace=.22)
    xs = list(range(len(MODELS)))
    for ax in (a, b):
        ax.set_xticks(xs, MODELS)
        ax.set_ylim(0, 19)
        ax.set_yticks([0, 3, 6, 9, 12, 15, 18])
        ax.grid(axis="y", lw=.65, color="#dce6ec")
        ax.set_axisbelow(True)
    a.set_ylabel("Trials")
    a.set_title("Wrist view before first touch or timeout", size=11, pad=13)
    for shift, name, color, title in [
            (-.18, "ever_wrist", "#315f9e", "At least once"),
            (.18, "nearest_wrist", "#007a72", "At closest approach")]:
        y = [count(items, m, name) for m in MODELS]
        bars = a.bar([v+shift for v in xs], y, .33, color=color, label=title)
        a.bar_label(bars, padding=1, fontsize=9)
    a.legend(loc="upper center", bbox_to_anchor=(.5, -.122), frameon=False, ncol=2, fontsize=9)
    b.set_title("Inputs driving closest approach", size=11, pad=13)
    base = [0]*len(xs)
    for key, label, color in [
            ("global_only", "Front", "#315f9e"), ("wrist_only", "Wrist", "#b75124"),
            ("both", "Both", "#007a72"), ("neither", "Neither", "#65798a")]:
        amounts = [count(items, m, key) for m in MODELS]
        bars = b.bar(xs, amounts, bottom=base, width=.65, color=color, label=label)
        b.bar_label(bars, labels=[str(v) if v else "" for v in amounts],
                    label_type="center", color="white", fontsize=8.5)
        base = [x+y for x, y in zip(base, amounts)]
    assert all(v == 18 for v in base)
    b.legend(loc="upper center", bbox_to_anchor=(.5, -.122), ncol=4, fontsize=9,
             columnspacing=1, handlelength=1, frameon=False)
    style.save(fig, "visibility",
               "The reference is closest before contact. Counts refer to the image driving that motion. Visibility alone cannot establish use by the policy.",
               ROOT)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--plot", action="store_true")
    args = cli.parse_args()
    assert query(1) == 0 and query(1 + 1/HZ) == 1 and query(24) == 23
    records = list(panel())
    assert len(records) == 90
    for limit in (1, 12, 48):
        data = list(summarize(records, limit))
        print("pixels", limit, "initial (G, W) / wrist ever / closest (G only, W only, both, neither) / touches (all, G, W)")
        for name in MODELS:
            columns = ("initial_global", "initial_wrist", "ever_wrist", "global_only",
                       "wrist_only", "both", "neither", "contact", "last_global", "last_wrist")
            print(name, *[count(data, name, k) for k in columns])
        if args.plot and limit == 12:
            plot(data)


if __name__ == "__main__":
    main()
