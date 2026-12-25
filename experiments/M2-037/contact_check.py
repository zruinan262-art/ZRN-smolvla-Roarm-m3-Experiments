"""Validate the paired contact records and optionally draw the solver comparison."""
import argparse
import csv
import importlib.util
import math
from pathlib import Path

from plant_summary import verify

ROOT = Path(__file__).resolve().parent


def momentum():
    """Calculate the vector force residual from both velocity samples in SI units."""
    ref = ROOT.parent / "M2-038" / "separation.csv"
    with ref.open(newline="") as stream:
        cases = {(int(r["scene"]), r["profile"]): r for r in csv.DictReader(stream)
                 if r["first_gap_ticks"]}
    found = {}
    with (ROOT / "balance.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = int(row["scene"]), row["profile"]
            offset = int(row["offset"])
            rate = int(row["hz"])
            assert rate == int(cases[key]["hz"]) and float(row["mass_kg"]) == .025
            assert int(row["tick"]) - offset == round(float(cases[key]["break_s"]) * rate)
            assert (key, offset) not in found
            found[key, offset] = row
            error = []
            remaining = []
            for axis, gravity in zip("xyz", [0, 0, -9.81]):
                delta = float(row["final_v_" + axis]) - float(row["prior_v_" + axis])
                net = .025 * (rate * delta - gravity) - float(row["logged_F_" + axis])
                error.append(net)
                remaining.append(net - float(row["additional_F_" + axis]))
            for vector, field in [(error, "recorded_error_N"), (remaining, "remaining_error_N")]:
                assert math.isclose(math.hypot(*vector), float(row[field]), abs_tol=1.e-9)
    assert set(found) == {(k, j) for k in cases for j in (-1, 0, 1)}
    for key in cases:
        assert len({found[key, j]["trace_sha256"] for j in (-1, 0, 1)}) == 1
    print(len(cases), "interrupted holds, verified vector balance at", len(found), "ticks")
    return found


def check():
    tests = verify()
    with (ROOT / "manifolds.csv").open(newline="") as stream:
        panel = list(csv.DictReader(stream))
    with (ROOT / "trials.csv").open(newline="") as stream:
        nominal = {(r["model"], int(r["scene"])): r for r in csv.DictReader(stream)
                   if r["profile"] == "nominal"}
    keys = sorted(k for k, block in tests.items() if int(block["nominal"]["touched"]))
    observed = {}
    for r in panel:
        key = (r["model"], int(r["scene"]))
        profile = r["profile"]
        assert (key, profile) not in observed
        hz = int(r["hz"])
        assert hz == (240 if profile == "nominal" else 480)
        assert len(bytes.fromhex(r["trace_sha256"])) == 32
        impulse = float(r["log_impulse_Ns"])
        extra = float(r["positive_gap_Ns"])
        inner = float(r["inner_material_Ns"])
        patch = float(r["pad_shape_Ns"])
        assert 0 <= inner <= patch + 1.e-8 and patch <= impulse + extra + 1.e-8
        assert 0 <= int(r["positive_gap_1mN_ticks"]) <= int(r["observed_ticks"])
        if key[0] != "geometry":
            trial = tests[key][profile]
            assert math.isclose(float(trial["normal_impulse_Ns"]), impulse,
                                rel_tol=2.e-6, abs_tol=1.e-8)
        else:
            trial = nominal[key]
            assert profile == "nominal" and 0 < int(r["break_index"]) < int(r["observed_ticks"])
        assert trial["pick"] == r["strict_pick"] and trial["placed"] == r["strict_place"]
        observed[key, profile] = r
    assert set(observed) == (
        {(k, p) for k in keys for p in ("nominal", "time_step")} |
        {(k, "nominal") for k in nominal if k[0] == "geometry"})
    print(len(keys), "nominal touching command sequences")
    for p in ["nominal", "time_step"]:
        group = [observed[k, p] for k in keys]
        print(p, "positive-distance impulse above 1 mN equivalent in",
              sum(int(r["positive_gap_1mN_ticks"]) > 0 for r in group), "sequences")
    for k in sorted(nominal):
        if k[0] == "geometry" and nominal[k]["settled"] == "1" and nominal[k]["placed"] == "0":
            r = observed[k, "nominal"]
            print("settled but rejected", k[1], "gap mm", r["missing_min_gap_mm"],
                  "positive-gap force (N)", r["missing_positive_N"])
    for ((scene, profile), offset), row in momentum().items():
        if profile == "nominal":
            event = observed[("geometry", scene), profile]
            assert row["trace_sha256"] == event["trace_sha256"]
            assert int(event["break_index"]) + offset == int(row["tick"])
    return tests, keys, observed


def plot(tests, keys, observed):
    source = ROOT.parent / "M2-036" / "figures.py"
    spec = importlib.util.spec_from_file_location("portfolio_style", source)
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    fig, (a, b) = style.plot_pair(
        "How much does the recorded force depend on the solver rate?",
        "M2-037   /   The eight policy–scene pairs with a recorded touch at 240 Hz   /   Fixed target sequences",
        (11.8, 5.5))
    fig.subplots_adjust(wspace=.28, bottom=.24, top=.69)
    labels = [f"{g}{i:02d}" for g, i in keys]
    for i, (profile, label, color) in enumerate([
        ("nominal", "240 Hz", style.COLORS["A"]),
        ("time_step", "480 Hz", style.COLORS["C"]),
    ]):
        x = [j + (i - .5) * .41 for j in range(len(keys))]
        a.bar(x, [float(tests[k][profile]["sum_peak_N"]) for k in keys],
              color=color, width=.36, label=label)
        included = [float(observed[k, profile]["log_impulse_Ns"]) for k in keys]
        other = [float(observed[k, profile]["positive_gap_Ns"]) for k in keys]
        b.bar(x, included, color=color, width=.36)
        b.bar(x, other, bottom=included, color="white", edgecolor=color, hatch="////", width=.36,
              label="Positive separation" if i == 0 else None)
    for ax, title in [(a, "Recorded peak force (N)"), (b, "Summed normal impulse (N s)")]:
        ax.set_xticks(range(len(keys)), labels)
        ax.set_title(title, loc="left", fontsize=11, weight="bold", pad=10)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.18)
        ax.legend(loc="upper left", frameon=False, ncol=2, fontsize=9.2)
    style.save(fig, "contacts",
               "Letters indicate policy and numbers indicate scene. Solid marks use the original contact rule. Hatching is diagnostic only.",
               ROOT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    results = check()
    if args.plot:
        plot(*results)
