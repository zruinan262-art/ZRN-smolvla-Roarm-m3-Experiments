"""仅评估端读取渲染场景并计算目标投影。"""
from itertools import permutations
from math import hypot

from render import project, scene


def score(case, detections):
    truth = []
    for item in scene(case):
        if item["color"] in ("red", "blue"):
            shape = item["shape"]
            if (case == "V10" and item["color"] == "red") or shape == "box":
                shape = "UNKNOWN"
            truth.append((item["color"], shape, project(item["center"])))
    pairs = []
    if truth and detections:
        # 小规模最小总代价配对，配对过程不使用待评估的颜色或形状。
        distances = {(i, j): hypot(det.center_u-u, det.center_v-v)
                     for i, (_, _, (u, v)) in enumerate(truth) for j, det in enumerate(detections)}
        k = min(len(truth), len(detections))
        pairs = min((list(zip(t, d)) for t in permutations(range(len(truth)), k)
                     for d in permutations(range(len(detections)), k)),
                    key=lambda rows: sum(distances[row] for row in rows))
        pairs = [(i, j, distances[i, j]) for i, j in pairs if distances[i, j] <= 16.]
    rows = []
    for i, j, error in pairs:
        color, shape, _ = truth[i]
        det = detections[j]
        rows.append(dict(expected_color=color, expected_shape=shape, color=det.color, shape=det.shape,
                         error_px=error, status=det.detection_status))
    return rows, len(truth)-len(pairs), len(detections)-len(pairs)
