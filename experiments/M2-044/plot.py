"""Render paired observations to a standalone SVG using only the standard library."""
import csv
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent


def chart():
    pairs = {}
    with (ROOT / "shifts.csv").open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            key = row["model"], row["rep"], row["cell"]
            mask = int(row["mask"])
            group = pairs.setdefault(key, {})
            if mask in group:
                raise ValueError("Duplicate condition")
            group[mask] = float(row["shift3"])
    if len(pairs) != 48 or any(not 0 <= p[i] <= 80 for p in pairs.values() for i in (1, 2)):
        raise ValueError("Check the plot domain")
    wins = sum(p[1] < p[2] for p in pairs.values())
    v = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 448" role="img">',
         '<title>Distance from the original trajectory three seconds after pre-opening</title>',
         '<rect width="980" height="448" rx="18" fill="#0e1927"/>',
         '<g font-family="Arial, sans-serif" fill="#edf5ff">']

    def label(x, y, value, size=16, color="#b6c9da", anchor="start"):
        v.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}">{value}</text>')

    label(36, 44, "Pre-opening the gripper changed the arm path", 28, "#ffffff")
    label(36, 74, "Bullet simulation   /   2 checkpoints × 6 ball positions × 4 noise draws", 17)
    for n in range(0, 81, 20):
        x, y = 96 + 3.5*n, 378 - 3.5*n
        v.append(f'<path d="M96 {y} H376 M{x} 98 V378" stroke="#304357"/>')
        label(x, 400, n, 14, anchor="middle")
        label(83, y+5, n, 14, anchor="end")
    v.append('<path d="M96 378 L376 98" stroke="#9db1c8" stroke-dasharray="5 5"/>')
    label(236, 428, "Restore J6 state only (mm)", 16, anchor="middle")
    v.append('<text transform="translate(44 238) rotate(-90)" text-anchor="middle" fill="#b6c9da" font-size="16">Restore wrist view only (mm)</text>')
    for (model, rep, cell), p in sorted(pairs.items()):
        x, y = 96 + 3.5*p[1], 378 - 3.5*p[2]
        color = "#68e1c3" if p[1] < p[2] else "#ffbf66"
        v.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="{color}" fill-opacity=".8" stroke="#0e1927"><title>{model}, {cell}, draw {rep}: {p[1]:.2f} vs {p[2]:.2f} mm</title></circle>')
    label(435, 144, f"{wins} / {len(pairs)}", 42, "#68e1c3")
    label(435, 175, "matched runs stayed closer to the original path", 19, "#ffffff")
    label(435, 200, "when the policy saw the original J6 angle.", 19, "#ffffff")
    label(435, 245, "Median tool displacement at 3 s", 17)
    for i, (mask, title) in enumerate([(0,"Pre-open"),(2,"Restore wrist view"),(1,"Restore J6 state")]):
        y = 278 + i*33
        m = median(p[mask] for p in pairs.values())
        label(435, y, title, 16)
        color = "#68e1c3" if mask == 1 else "#93b6e3"
        v.append(f'<rect x="604" y="{y-12}" width="{m*4:.2f}" height="12" rx="3" fill="{color}"/>')
        label(940, y, f"{m:.2f} mm", 16, "#ffffff", "end")
    label(435, 389, "One exception   /   Round 6, position E, draw 2", 16, "#ffbf66")
    label(435, 416, "Smaller distances mean less drift. No run achieved a grasp.", 16)
    return "\n".join(v + ["</g></svg>", ""])


if __name__ == "__main__":
    (ROOT / "paired.svg").write_text(chart(), encoding="utf-8")
