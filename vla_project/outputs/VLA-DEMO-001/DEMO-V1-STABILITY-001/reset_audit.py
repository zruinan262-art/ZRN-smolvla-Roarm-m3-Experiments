"""Audit a completed Reset or scene switch from the archived ROS messages."""
import json
import math
from pathlib import Path
import sys
from moveit_msgs.msg import PlanningScene
from rclpy.serialization import deserialize_message

def audit(directory):
    before, after = (deserialize_message((directory/f"{name}.cdr").read_bytes(), PlanningScene)
                     for name in ("before", "after"))
    assert not after.robot_state.attached_collision_objects
    state = dict(zip(after.robot_state.joint_state.name, after.robot_state.joint_state.position))
    expected = dict(zip(("base_link_to_link1", "link1_to_link2", "link2_to_link3", "link3_to_link4",
                         "link4_to_link5", "link5_to_gripper_link"), (0, 0, 1.5708, 0, 0, 0)))
    delta = max(abs(state[joint]-value) for joint,value in expected.items())
    assert delta <= .001
    assert "status=4 MoveIt=1" in (directory/"action.log").read_text()
    positions = {item.id: [item.pose.position.x, item.pose.position.y, item.pose.position.z]
                 for item in after.world.collision_objects}
    assert set(positions) == {"table", "vision_01", "vision_02"}
    assert math.dist(positions["table"], (.3, 0, .1)) <= 1e-9
    sign = 1 if positions["vision_01"][1] > 0 else -1
    assert math.dist(positions["vision_01"], (.3, sign*.05, .175)) <= .003
    assert math.dist(positions["vision_02"], (.3, -sign*.05, .16)) <= .003
    return {"restored_scene": "01" if sign > 0 else "02", "object_xyz_m": positions, "reset": str(directory), "home_max_abs_rad": delta, "attachments_before":
            [item.object.id for item in before.robot_state.attached_collision_objects],
            "attachments_after": [], "world_ids": sorted(obj.id for obj in after.world.collision_objects)}

if __name__ == "__main__":
    records = [audit(Path(arg)) for arg in sys.argv[1:]]
    assert records
    print(json.dumps(records, indent=2))
