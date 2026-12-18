"""Inspect the local DDS graph without using the ROS daemon."""
import os
import sys
import time

import rclpy
from rclpy.action.graph import get_action_names_and_types


def main():
    rclpy.init(args=[])
    node = rclpy.create_node("roarm_multi_graph_probe")
    try:
        deadline = time.monotonic() + 2.5
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
        names = sorted(node.get_node_names_and_namespaces())
        nodes = [entry for entry in names if entry != (node.get_name(), node.get_namespace())]
        actions = sorted(get_action_names_and_types(node))
        private_actions = [entry for entry in actions if entry[0].startswith("/_roarm_control/")]
        services = sorted(node.get_service_names_and_types())
        foreign_services = [
            entry for entry in services if not entry[0].startswith("/" + node.get_name() + "/")
        ]
        print("domain:", os.environ.get("ROS_DOMAIN_ID"), "nodes:", nodes)
        print("actions:", actions)
        print("services:", foreign_services)
        if sys.argv[1] == "empty":
            return int(bool(nodes or actions or foreign_services))
        if sys.argv[1] == "active":
            expected_actions = {"/_roarm_control/hand", "/_roarm_control/gripper",
                                "/_roarm_control/execute_task_solution"}
            expected_services = {"/controller_manager/list_controllers", "/get_planning_scene"}
            expected_services.update("/roarm_task/" + name for name in
                                     ("exp_1", "exp_2", "exp_3", "scene_03", "task_command", "plan", "check", "start", "stop", "reset", "select_0", "select_1", "select_2", "select_3", "scene_01", "scene_02"))
            expected_nodes = ("move_group", "controller_manager", "roarm_task_manager",
                              "hand_controller", "gripper_controller", "joint_state_broadcaster",
                              "robot_state_publisher", "roarm_plan_only", "rviz", "synthetic_rgb_camera",
                              "opencv_detector", "plane_localizer", "independent_truth_auditor")
            channels_ok = (
                expected_actions.issubset({name for name, _ in private_actions})
                and expected_services.issubset({name for name, _ in foreign_services})
                and all(nodes.count((name, "/")) == 1 for name in expected_nodes)
            )
            return int(not channels_ok)
        return 0
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
