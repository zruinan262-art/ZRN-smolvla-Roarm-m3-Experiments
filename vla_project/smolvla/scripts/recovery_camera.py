"""Test wrist camera attachment with two synthetic joint-state snapshots, no commands."""
import importlib.util
import json

import numpy as np
from PIL import Image, ImageDraw

from offline import ROOT
from sim_adapter import DESCRIPTION, WORKSPACE, joint_audit
from sim_camera import CAMERAS, render


def main(out=None):
    source = (WORKSPACE / "vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/"
              "vision/feedback_fk.py")
    spec = importlib.util.spec_from_file_location("roarm_fk_read_only", source)
    fk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fk)
    chain = fk.chain_from_urdf(DESCRIPTION, "link5")
    names = [item["candidate_joint"] for item in joint_audit()]
    home = np.array([0, 0, 1.5708, 0, 0, 0])
    fixture = home + np.array([.12, -.08, .1, -.05, .1, 0])
    def pose(q):
        return fk.fk(chain, dict(zip(names, q, strict=True)))

    initial = pose(home)
    if out is None:
        out = ROOT / "outputs/SMOL-005-RECOVERY-001-camera"
        out.mkdir(exist_ok=False)
    settings = CAMERAS["wrist"]
    grid = Image.new("RGB", (1280, 1016), (29, 29, 29))
    draw = ImageDraw.Draw(grid)
    frames = []
    for i, state in enumerate([home, fixture]):
        camera_delta = pose(state) @ np.linalg.inv(initial)
        config = {"eye": (camera_delta @ [*settings["eye"], 1])[:3].tolist(),
                  "target": (camera_delta @ [*settings["target"], 1])[:3].tolist(),
                  "up": (camera_delta[:3, :3] @ [0, 0, 1]).tolist(),
                  "focal_px": settings["focal_px"]}
        front, wrist = render("front"), render("wrist", config)
        frames.append((front, wrist, config))
        for j, (name, image) in enumerate([("Front", front), ("Wrist", wrist)]):
            x, y = j * 640, i * 508
            draw.text((x + 10, y + 7), f"Joint-state fixture {i} / {name} / no actuation", fill="white")
            grid.paste(image, (x, y+28))
    front_changes, wrist_changes = [
        int(np.count_nonzero(np.any(np.asarray(frames[0][i]) != np.asarray(frames[1][i]), axis=2)))
        for i in range(2)]
    if front_changes or not wrist_changes:
        raise ValueError("Unexpected camera response to joint-state fixture")
    grid.save(out / "wrist-fk-fixture.png")
    displacement = np.linalg.norm(np.array(frames[0][2]["eye"]) - frames[1][2]["eye"])
    (out / "wrist-fk-fixture.json").write_text(json.dumps(
        {"labels": "SYNTHETIC_JOINT_STATE_FIXTURES / STATIC_SCENE_GEOMETRY / NO_ACTUATION",
         "source_fk": str(source), "camera_mount": "link5", "fixture_joint_names": names,
         "joint_states_rad": [home.tolist(), fixture.tolist()], "camera_poses": [f[2] for f in frames],
         "wrist_eye_translation_m": float(displacement), "front_changed_pixels": front_changes,
         "wrist_changed_pixels": wrist_changes, "controller_commands": 0}, indent=2) + "\n")
    print(front_changes, wrist_changes, displacement)


if __name__ == "__main__":
    main()
