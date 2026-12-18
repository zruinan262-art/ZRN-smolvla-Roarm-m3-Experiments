"""Reconstruct OFFICIAL-014 release transforms using frozen observations."""
import json
from pathlib import Path
import numpy as np
from vision.feedback_fk import chain_from_urdf, fk, pose_matrix, rotation, transform
from moveit_task_constructor_msgs.msg import Solution, TaskDescription
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.convert import message_to_ordereddict

BASE = Path(__file__).resolve().parent.parent / "OFFICIAL-014"
chain = chain_from_urdf(BASE / "fk-model.urdf")

def primitive(obj):
    return pose_matrix(obj["pose"]) @ pose_matrix(obj["primitive_poses"][0])

def audit(case):
    task = BASE / case["run"] / case["task"]
    measurements = json.loads((task / "runtime-fk.json").read_text())
    rows = [json.loads(line) for line in (task / "observe.jsonl").read_text().splitlines()
            if line.startswith("[")]
    joint = [(t, data) for t, kind, data in rows if kind == "joint_states"]
    milestones = [t for t, kind, data in rows if kind == "action_result"
                  and data[0] == "/hand_controller/follow_joint_trajectory" and data[2] == 4]
    def sample(stamp):
        t, positions = min(joint, key=lambda row: abs(row[0] - stamp))
        assert abs(t - stamp) <= .03
        return fk(chain, positions), positions, (t - stamp) * 1000
    history = [(t, data) for t, kind, data in rows if kind == "/monitored_planning_scene" and not data[0]]
    attached_at, attached = next((t, body) for t, data in history for body in data[2]
                                if body["object"]["id"] == case["target"])
    assert attached["link_name"] == "hand_tcp"
    offset = primitive(attached["object"])
    released = next(primitive(obj) for t, data in history if t > attached_at and not data[2]
                    for obj in data[1] if obj["id"] == case["target"])
    grasp, grasp_joints, grasp_age = sample(milestones[1])
    lower, lower_joints, lower_age = sample(milestones[4])
    gripper_release = [t for t, kind, data in rows if kind == "action_result"
                        and data[0] == "/gripper_controller/gripper_cmd" and data[2] == 4][2]
    release_tcp, release_joints, release_age = sample(gripper_release)
    nominal = np.array(measurements["nominal_place"])
    grasp_offset = transform([-.030, 0, -.015 if case["target"] == "vision_02" else 0.], np.eye(3))
    old_ik = lower @ grasp_offset
    displacement = lower[:3, :3] @ (offset[:3, 3] - grasp_offset[:3, 3])
    solution = deserialize_message((task / "selected.cdr").read_bytes(), Solution)
    names = {stage.id: stage.name for stage in
             deserialize_message((task / "stages.cdr").read_bytes(), TaskDescription).stages}
    stages = {names[stage.info.stage_id]: stage for stage in solution.sub_trajectory}
    plan_attach = primitive(message_to_ordereddict(
        stages["attach object"].scene_diff.robot_state.attached_collision_objects[0].object))
    trajectory = stages["lower object"].trajectory.joint_trajectory
    planned = fk(chain, dict(zip(trajectory.joint_names, trajectory.points[-1].positions)))
    markers = [marker.pose.position for marker in stages["place pose IK"].info.markers
               if marker.ns == "target frame"]
    origin, axis_end = markers[2], markers[0]
    yaw = np.arctan2(axis_end.y - origin.y, axis_end.x - origin.x)
    generated = transform([origin.x, origin.y, axis_end.z], rotation([0, 0, 1], yaw))

    def residual(expected, actual):
        angle = np.arccos(np.clip((np.trace(expected[:3, :3].T @ actual[:3, :3])-1)/2, -1., 1.))
        return {"xyz_mm": ((actual[:3, 3] - expected[:3, 3])*1000).tolist(),
                "angle_deg": float(np.degrees(angle))}

    result = {
        "MTC_generated_world": generated.tolist(),
        "MTC_old_TCP_desired": (generated @ np.linalg.inv(grasp_offset)).tolist(),
        "TCP_object_planned": plan_attach.tolist(),
        "lower_planned_TCP": planned.tolist(),
        "placement_generation_residual": residual(transform(nominal, generated[:3,:3]), generated),
        "attachment_residual": residual(plan_attach, offset),
        "IK_residual": residual(generated, planned @ grasp_offset),
        "tracking_residual": residual(planned, lower),
        "release_timing_residual": residual(lower, release_tcp),
        "release_scene_residual": residual(release_tcp @ offset, released),
        "case": case["case"], "run": case["run"], "task": case["task"],
        "estimate_world_m": case["target_start"], "truth_world_m": case["truth_start"],
        "grasp_W_TCP": grasp.tolist(), "grasp_feedback_joints_rad": grasp_joints,
        "TCP_object": offset.tolist(), "mock_TCP_object": offset.tolist(),
        "nominal_world_m": nominal.tolist(), "lower_W_TCP": lower.tolist(),
        "lower_feedback_joints_rad": lower_joints, "release_W_TCP": release_tcp.tolist(),
        "release_feedback_joints_rad": release_joints, "release_W_object_scene": released.tolist(),
        "release_W_object_render_m": case["rendered_release"],
        "feedback_sample_delta_ms": [grasp_age, lower_age, release_age],
        "vision_xyz_mm": ((np.array(case["target_start"]) - case["truth_start"]) * 1000).tolist(),
        "old_IK_frame_xyz_error_mm": ((old_ik[:3, 3] - nominal) * 1000).tolist(),
        "wrong_IK_frame_predicted_xyz_mm": (displacement * 1000).tolist(),
        "release_xyz_error_mm": ((released[:3, 3] - nominal) * 1000).tolist(),
        "release_FK_minus_scene_xyz_mm": (((release_tcp @ offset)[:3, 3] - released[:3, 3]) * 1000).tolist(),
        "render_minus_scene_xyz_mm": ((np.array(case["rendered_release"]) - released[:3, 3]) * 1000).tolist(),
    }
    return result

if __name__ == "__main__":
    data = json.loads((BASE / "matrix-results.json").read_text())
    print(json.dumps([audit(case) for case in data["cases"]], indent=2))
