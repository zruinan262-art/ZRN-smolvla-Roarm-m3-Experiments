"""仅验收端持有世界真值，配对不使用待评估的颜色和形状。"""
import itertools
import numpy as np


def score(objects, estimates, occluded=False):
    truth = [obj for obj in objects if obj["color"] in ("red", "blue")]
    valid = [e for e in estimates if e.localization_status == "VALID"]
    if occluded:
        truth = [obj for obj in truth if obj["color"] != "red"]
        if not any(e.color == "red" and e.localization_status == "UNKNOWN_SHAPE" for e in estimates):
            raise AssertionError("Occluded red object must be UNKNOWN_SHAPE")
    assert len(truth) == len(valid), (len(truth), len(valid), [e.localization_status for e in estimates])
    positions = np.array([(e.estimated_x, e.estimated_y, e.estimated_z) for e in valid])
    centers = np.array([obj["center"] for obj in truth])
    order = min(itertools.permutations(range(len(valid))),
                key=lambda indices: np.linalg.norm(positions[list(indices), :2]-centers[:, :2], axis=1).sum())
    rows = []
    for i, index in enumerate(order):
        target, estimate = truth[i], valid[index]
        assert (target["color"], target["shape"]) == (estimate.color, estimate.shape)
        error = 1000*(positions[index]-centers[i])
        rows.append(dict(
            color=target["color"], shape=target["shape"], truth=centers[i].tolist(),
            estimate=positions[index].tolist(), error_mm=error.tolist(),
            xy_mm=float(np.linalg.norm(error[:2])), xyz_mm=float(np.linalg.norm(error)),
            pixel=[estimate.center_u, estimate.center_v]))
    return rows
