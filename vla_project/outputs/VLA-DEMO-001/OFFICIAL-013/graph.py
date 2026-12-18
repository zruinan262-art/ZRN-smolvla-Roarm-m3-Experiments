"""探测实际 DDS 图，避免复用正在使用的域。"""
import os
import time
import rclpy
from rclpy.action.graph import get_action_names_and_types

rclpy.init()
node = rclpy.create_node("vision_preflight")
try:
    end = time.monotonic()+1.6
    while time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=.08)
    nodes = [pair for pair in node.get_node_names_and_namespaces() if pair != ("vision_preflight", "/")]
    actions = get_action_names_and_types(node)
    print("domain", os.environ["ROS_DOMAIN_ID"], "nodes", nodes, "actions", actions)
    raise SystemExit(bool(nodes or actions))
finally:
    node.destroy_node()
    rclpy.shutdown()
