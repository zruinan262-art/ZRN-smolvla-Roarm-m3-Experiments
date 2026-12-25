"""Reconcile release predicates, thresholds and paired controller settings."""
import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILES = ["nominal", "lower_shoulder", "friction", "time_step"]
NAMES = ["Nominal", "126.059 mm", "Friction 0.8", "480 Hz"]


def read(path):
    with (HERE / path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def geometry():
    trials = {(r["profile"], r["scene"]): r for r in read("../M2-037/trials.csv")
              if r["model"] == "geometry"}
    rows = read("separation.csv")
    assert len(trials) == len(rows) == len({(r["profile"], r["scene"]) for r in rows}) == 72
    for row in rows:
        matched = trials[row["profile"], row["scene"]]
        assert all(row[k] == matched[k] for k in ("cell", "seed", "released", "settled", "placed"))
        assert matched["pick"] == "1" and not matched["veto"]
        rule = all(int(row[k]) for k in ["time", "no_retouch", "no_final_contact",
                                         "opens_by_3deg", "opens_on_break"])
        assert rule == bool(int(row["released"]))
        placed = rule and all(int(row[k]) for k in ["carried", "legacy_gate", "settled"])
        assert placed == bool(int(row["placed"]))

    results = []
    for profile in PROFILES:
        group = [r for r in rows if r["profile"] == profile]
        assert {int(r["scene"]) for r in group} == set(range(18))
        difference = []
        for r in group:
            ref = trials["nominal", r["scene"]]
            assert ref["seed"] == r["seed"] and ref["cell"] == r["cell"]
            difference.append(int(r["placed"]) - int(ref["placed"]))
        passed = sum(int(r["placed"]) for r in group)
        settled = sum(int(r["settled"]) for r in group)
        early = [r for r in group if float(r["break_vs_release_ms"]) < 0
                 and not int(r["released"]) and float(r["later_bilateral_s"]) > 0]
        if profile == "nominal":
            assert all(int(r["first_gap_ticks"]) == 1 and int(r["settled"]) for r in early)
            motion = [float(r["gap_change_mm"]) for r in early]
            print(f"Nominal early gaps {len(early)}, relative motion {min(motion):.3f} to {max(motion):.3f} mm")
        results.append(dict(profile=profile, n=len(group), settled=settled, placed=passed,
                            gained=difference.count(1), lost=difference.count(-1),
                            same=difference.count(0), early=len(early)))
    return results


def policy_sweep():
    """Check the independent trajectory counts against the intervention log."""
    rows = read("policy-clearance.csv")
    trials = read("../M2-037/diagnostics.csv")
    assert len(rows) == 70 and len(trials) == 90
    for model in ("R4C", "R4F", "A", "B", "C"):
        base = [entry for entry in trials if entry["model"] == model]
        assert sorted(int(x["scene"]) for x in base) == list(range(18))
        counts = {k: sum(int(x[k]) for x in base) for k in
                  ("both", "stable", "lift", "pick", "placed", "table_ticks")}
        for domain in ("attempted", "executed"):
            data = [entry for entry in rows if entry["model"] == model and entry["domain"] == domain]
            data.sort(key=lambda entry: float(entry["mm"]))
            assert [float(r["mm"]) for r in data] == [i / 2 for i in range(7)]
            intersects = [int(r["over_frames"]) for r in data]
            assert intersects == sorted(intersects, reverse=True)
            for r in data:
                assert int(r["n"]) == 18 and int(r["frames"]) == 18 * 24 * 240
                assert int(r["over_frames"]) + int(r["waived_geometry_only"]) == int(r["all_intersect"])
                assert int(r["over_frames"]) >= int(r["other_intersect"])
                assert int(r["applied_guard_ticks"]) == counts["table_ticks"]
                for key in ("both", "stable", "lift", "pick", "placed"):
                    assert int(r[key]) == counts[key]
            if domain == "executed":
                assert max(intersects) == 0
            print(model, domain, intersects)


def sweep():
    policy_sweep()
    rows = read("thresholds.csv")
    assert len(rows) == 42
    for shoulder in ["136", "126.059"]:
        for domain in ["raw_FK", "attempted", "executed"]:
            group = [r for r in rows if r["domain"] == domain and r["shoulder_mm"] == shoulder]
            group.sort(key=lambda r: float(r["mm"]))
            assert [float(r["mm"]) for r in group] == [i / 2 for i in range(7)]
            assert len({(r["n"], r["frames"], r["applied_guard_ticks"], r["pick"], r["placed"])
                        for r in group}) == 1
            for r in group:
                assert int(r["all_intersect"]) == int(r["waived_geometry_only"]) + int(r["over_frames"])
                assert int(r["over_frames"]) >= int(r["other_intersect"])
                if domain == "executed":
                    assert int(r["all_intersect"]) == 0
            counts = [int(r["over_frames"]) for r in group]
            assert counts == sorted(counts, reverse=True)
            print(shoulder, domain, counts)
    legacy, grid, pooled, alternate = read("replay.csv")
    for key in ("n", "L1", "L2", "L3", "L4", "L5", "L6", "L7", "physical_grasp", "table", "guard_ticks", "veto_runs"):
        assert int(pooled[key]) == int(legacy[key]) + int(grid[key])
    for item in (pooled, alternate):
        assert int(item["n"]) == 36
        assert float(item["floor_min"]) > 0 > float(item["worst_attempt"])
        for row in rows:
            if row["domain"] != "raw_FK" and item["shoulder_mm"] == row["shoulder_mm"]:
                assert row["applied_guard_ticks"] == item["guard_ticks"]
                assert row["pick"] == item["L6"] and row["placed"] == item["L7"]
    return rows


def availability():
    rows = read("target-counts.csv")
    for split, total in [("train", 1515), ("validation", 604)]:
        base = [r for r in rows if r["split"] == split and r["reserve_ms"] == "0"]
        for r in base:
            assert int(r["windows"]) == sum(int(r[k]) for k in
                                             ("already_regular", "missing_later_pair", "irregular_later_image"))
        for rule in ["R2", "R2Q"]:
            group = [r for r in base if r["rule"] == rule]
            whole = next(r for r in group if r["stage"] == "all")
            assert int(whole["already_regular"]) == total
            assert int(whole["windows"]) == sum(int(r["windows"]) for r in group if r["stage"] != "all")
            print(split, rule, whole["windows"], "five-step windows")


def figure(results, thresholds):
    import sys
    sys.path.insert(0, str(HERE.parent / "M2-035"))
    from figures import pair, COLORS, GREY, plt
    from matplotlib.ticker import MaxNLocator

    fig, (ax, bx) = pair("What changed when the contact settings varied?",
                        "M2-038   /   geometric feedback, 18 matched scenes per setting   /   all four settings passed 18 grasp checks")
    for offset, field, color, label in [(-.17, "settled", GREY, "Settled in basket"),
                                         (.17, "placed", COLORS[2], "Accepted placement")]:
        bars = ax.bar([i + offset for i in range(len(results))],
                      [r[field] for r in results], width=.31, color=color, label=label)
        ax.bar_label(bars, padding=3, fontsize=9)
    ax.set_xticks(range(4), ["Nominal", "126.059\nmm", "Friction\n0.8", "480 Hz"])
    ax.set_ylabel("Scenes")
    ax.set_ylim(0, 21)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1), frameon=False, fontsize=9, ncol=2)
    for j, field in enumerate(("gained", "lost")):
        counts = [r[field] for r in results[1:]]
        bars = bx.bar([i + (-.18 if j == 0 else .18) for i in range(3)], counts, width=.32,
                      color=COLORS[2-j], label=field.title())
        bx.bar_label(bars, padding=3, fontsize=9)
    bx.set_xticks(range(3), NAMES[1:])
    bx.set_ylabel("Placements changed vs. nominal")
    bx.set_ylim(0, 9.4)
    bx.legend(loc="lower center", bbox_to_anchor=(.5, 1), frameon=False, fontsize=9, ncol=2)
    note = "The planner kept the 136 mm reference. The 480 Hz variant changes both integration and servo rates. The ball is simulated."
    save(fig, "release", note)
    fig, axes = pair("Changing a score leaves the executed motion unchanged",
                     "M2-037   /   36 feedback replays at the 136 mm setting   /   only the distal 10 mm of each finger is eligible")
    for ax, keys, title in zip(axes, [["raw_FK"], ["attempted", "executed"]],
                               ["Recorded poses · 5 Hz", "Servo updates · 240 Hz"]):
        for i, key in enumerate(keys):
            group = [r for r in thresholds if r["shoulder_mm"] == "136" and r["domain"] == key]
            x = [float(r["mm"]) for r in group]
            y = [int(r["over_frames"]) for r in group]
            ax.plot(x, y, "o-", lw=2, markersize=5, color=COLORS[i * 2],
                    label={"raw_FK": "Geometric projection", "attempted": "Proposed", "executed": "Executed"}[key])
            for j in [0, 6]:
                ax.annotate(f"{y[j]:,}", (x[j], y[j]), xytext=(0, 7), textcoords="offset points",
                            ha="center", color=COLORS[i * 2], fontsize=9)
        ax.legend(loc="center", frameon=False)
        ax.set_ylim(-.04 * ax.get_ylim()[1], 600 if len(keys) == 1 else 23000)
        ax.set_title(title, fontsize=11, pad=10)
        ax.set_xticks(x)
        ax.set_xlabel("Tip-only threshold (mm)")
        ax.set_ylabel("Violating samples")
    save(fig, "thresholds", "The safety controller remained active. Rejected proposals cannot be used to estimate actual table contact forces.")
    plt.close("all")


def save(fig, name, note):
    target = HERE / "figures"
    target.mkdir(exist_ok=True)
    fig.text(.04, .047, note, fontsize=9, color="#607486")
    for ext in ["png", "svg"]:
        fig.savefig(target / f"{name}.{ext}", dpi=210, metadata={"Date": None} if ext == "svg" else {})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O so the checks execute.")
    summary = geometry()
    for item in summary:
        print(item)
    table = sweep()
    availability()
    if args.plot:
        figure(summary, table)
