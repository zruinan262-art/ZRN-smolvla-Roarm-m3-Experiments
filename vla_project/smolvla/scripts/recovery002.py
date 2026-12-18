"""Compare uncapped mapping hypotheses and collect generic M3 model diagnostics."""
import hashlib
import json
import sys
from xml.etree import ElementTree

import numpy as np
import pyarrow.parquet as pq

from offline import DATA, ROOT
from recovery_camera import main as camera_evidence
from recovery_stats import check_limits, summary
from sim_adapter import DESCRIPTION, FEATURES, MOVEIT, joint_audit


def main(out):
    inputs = pq.read_table(DATA / "data/chunk-000/file-000.parquet",
                           columns=["episode_index", "action", "observation.state"])
    if len(inputs) != 27418 or len(set(inputs["episode_index"].to_pylist())) != 72:
        raise ValueError("Unexpected dataset revision")
    joints = joint_audit()
    limits = np.array([row["limits_rad"] for row in joints])
    tick = 2 * np.pi / 4096
    firmware_limits = np.array([[-np.pi,np.pi], [-np.pi/2,np.pi/2], [0,2047*tick],
                                [-np.pi/2,np.pi/2], [-np.pi,np.pi], [700*tick,3396*tick]])
    hypotheses = {
        "identity_dataset_rad": ([1]*6, [0]*6),
        "extra_elbow_minus_pi_over_2_unverified": ([1]*6, [0,0,-np.pi/2,0,0,0]),
        "gripper_sdk_wire_pi_minus_q_not_urdf": ([1,1,1,1,1,-1], [0,0,0,0,0,np.pi]),
    }
    stats = {}
    for feature in ("observation.state", "action"):
        raw = np.array(inputs[feature].to_pylist())
        if raw.shape != (27418,6) or not np.isfinite(raw).all():
            raise ValueError("Invalid data")
        stats[feature] = {"raw": summary(raw), "candidates": {}}
        for name, (sign, offset) in hypotheses.items():
            candidate = raw * sign + offset
            recovered = (candidate - offset) / sign
            error = float(np.abs(recovered-raw).max())
            if error > 1e-12:
                raise ValueError("Affine candidate round trip failed")
            stats[feature]["candidates"][name] = {
                "stats": summary(candidate), "round_trip_max_abs_error": error,
                "generic_urdf": check_limits(candidate, limits),
                "firmware_0_84_if_treated_as_wire_target": check_limits(candidate, firmware_limits),
            }
    robot = ElementTree.parse(DESCRIPTION).getroot()
    meshes = {}
    for shape in robot.findall(".//mesh"):
        uri = shape.attrib["filename"]
        relative = uri.removeprefix("file://$(find roarm_description)/")
        relative = relative.removeprefix("package://roarm_description/")
        if relative == uri:
            raise ValueError(f"Unexpected mesh URI {uri}")
        path = DESCRIPTION.parents[2] / relative
        meshes[uri] = hashlib.sha256(path.read_bytes()).hexdigest()
    evidence = {
        "status": "STATIC_CANDIDATES_ONLY", "frames": len(inputs), "episodes": 72,
        "fields": FEATURES, "joints": joints, "urdf_position_limits_rad": limits.tolist(),
        "firmware_wire_pre_saturation_ranges_rad": firmware_limits.tolist(),
        "firmware_source_sha256": "a28247fee0bbb65cc034ff206031b8700d2b1ec8e3a1fa4b1a5a7365c55f1a57",
        "generic_description_sha256": hashlib.sha256(DESCRIPTION.read_bytes()).hexdigest(),
        "generic_srdf_sha256": hashlib.sha256((MOVEIT/"roarm_m3.srdf").read_bytes()).hexdigest(),
        "meshes_sha256": meshes, "stats": stats, "controller_commands": 0,
    }
    (out / "mapping-candidates.json").write_text(json.dumps(evidence, indent=2, allow_nan=False)+"\n")
    for feature, data in stats.items():
        for name, candidate in data["candidates"].items():
            print(feature, name, candidate["generic_urdf"]["frames_any"],
                  candidate["firmware_0_84_if_treated_as_wire_target"]["frames_any"],
                  candidate["round_trip_max_abs_error"])
    camera_evidence(out)


if __name__ == "__main__":
    from pathlib import Path
    output = Path(sys.argv[1])
    if output != ROOT / "outputs/SMOL-005-RECOVERY-002":
        raise ValueError("Unexpected output path")
    main(output)
