"""复核 VLA-M3S-V1.4 的归档数值与文件校验和，只读，不加载策略或机械臂驱动。"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_geometry(folder):
    """分别检查三种目标假设、归档轨迹维数和两个应当失败的交叉检验。"""
    counts = []
    for case in ("candidate", "recentered-A", "recentered-B"):
        report = read(folder / (case + ".json"))
        screen = report["world_screen"]
        require(report["actuator_commands"] == 0 and not report["hardware_approved"], case)
        require(report["geometric_pass"] and not screen["reject"], case)
        for key in ("outside_sample_count", "tcp_outside_samples", "above_ceiling_samples",
                    "segments_with_scene_contact", "segments_with_strict_self_contact"):
            require(not screen[key], (case, key))
        with np.load(folder / (case + ".npz"), allow_pickle=False) as path:
            n = screen["sample_count"]
            q = path["model_samples_rad"]
            require(q.shape == (n, 6) and np.isfinite(q).all(), case)
            require(np.allclose(q[0], q[-1]) and np.allclose(q[0], report["start_model_rad"]), case)
            require(np.abs(np.diff(q, axis=0)).max() <= 0.005 + 1e-10, case)
            tcp = path["tcp_mm"]
            require(tcp.shape == (n, 3) and np.isfinite(tcp).all(), case)
            require(np.all(tcp >= [100, -250, 0]) and np.all(tcp <= [450, 250, 450]), case)
            require(screen["highest_mesh_z_m"] <= 0.450 and path["moving_mesh_low_mm"].min() > 0, case)
            require(np.isclose(path["moving_mesh_low_mm"].min(), report["min_nonbase_table_mm"]), case)
            for stage, row in screen["stages"].items():
                require(row["max_rate"] <= 0.1 and row["nominal_s"] > 0, stage)
            counts.append(n)
    gaps = read(folder / "sensitivity.json")["candidate"]["18"]
    require(not gaps["mid"]["early_contact"] and gaps["mid"]["dual_geometric_contact"], "mid")
    require(all(gaps[x]["early_contact"] for x in ("A", "B")), "position sensitivity")
    control = read(folder / "uncertainty.json")["basket_negative_control"]
    require(control["rejected"] == 1 and any("white_left" in pair for pair in control["scene_pairs"]),
            "left basket control")
    return counts


def verify_vision(folder):
    """由每个 50×6 动作块独立重算 MAE，检查各条件配对的相机、状态与随机种子。"""
    plan = read(folder / "plan.json")
    report = read(folder / "camera-summary.json")
    conditions = ["both", "front", "other-front", "swap-front", "swap-wrist"]
    means = {}
    for phase in ("early", "near"):
        errors = []
        for episode in range(0, 72, 2):
            key = f"{phase}-{episode:02d}"
            row = plan[key]
            ref = np.array(row["reference"])
            donor = plan[row["donor"]]
            require(row["episode"] == episode and donor["episode"] != episode, key)
            require(ref.shape == (50, 6) and np.isfinite(ref).all(), key)
            mae = []
            for name in conditions:
                data = read(folder / "chunks" / f"{key}-{name}.json")
                require(data["state"] == row["state"] and data["task"] == row["task"], key)
                require(data["seed"] == 20261216 + episode and data["actuator_commands"] == 0, key)
                front = donor if name in ("other-front", "swap-front") else row
                images = {"front": front["front"]["sha256"]}
                if name not in ("front", "other-front"):
                    wrist = donor if name == "swap-wrist" else row
                    images["wrist"] = wrist["wrist"]["sha256"]
                require(data["image_sha256"] == images, (key, name))
                pred = np.array(data["actions"])
                require(pred.shape == ref.shape and np.isfinite(pred).all(), key)
                mae.append(np.abs(pred - ref).mean())
            errors.append(mae)
        require(report[phase]["n"] == len(errors), phase)
        means[phase] = dict(zip(conditions, np.mean(errors, axis=0)))
        for name, value in means[phase].items():
            require(np.isclose(value, report[phase]["results"][name]["mae"]["mean"]), (phase, name))
    require(len(read(folder / "cross-summary.json")) == 6, "cross")
    for view in ("original", "cw90"):
        require(len(read(folder / "shift-summary.json")[view]) == 6, view)
        require(len(read(folder / "live-summary.json")[view]["pairs"]) == 15, view)
    return means


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("/mnt/f/VLA_Resources"))
    args = parser.parse_args()
    root = args.root.resolve()
    manifest = Path(__file__).resolve().parents[1] / "records" / "VLA-M3S-V1.4.sha256"
    files = manifest.read_text().splitlines()
    require(files, "empty manifest")
    # 仅核对归档目录中的相对路径，拒绝越界或无效文件。
    for line in files:
        digest, name = line.split("  ", 1)
        path = (root / name).resolve()
        require(path.is_relative_to(root) and path.is_file(), name)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, name)
    counts = verify_geometry(root / "RoArm-M3-S/Offline/M3S-002.1-BALL-002")
    means = verify_vision(root / "SmolVLA/outputs/VLA-M3S-V1.4")
    print(json.dumps(dict(files=len(files), geometry_samples=counts, camera_mae=means), indent=2))


if __name__ == "__main__":
    main()
