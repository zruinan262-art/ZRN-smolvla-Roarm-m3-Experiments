import json, os, time
from pathlib import Path
import rclpy
from rclpy.action.graph import get_action_names_and_types
from rclpy.qos import DurabilityPolicy, QoSProfile
from action_msgs.msg import GoalStatusArray

rclpy.init(args=[])
node=rclpy.create_node("pm_close_readonly_probe")
try:
    end=time.monotonic()+2.5
    while time.monotonic()<end:
        rclpy.spin_once(node, timeout_sec=.1)
    nodes=[x for x in node.get_node_names_and_namespaces() if x!=("pm_close_readonly_probe","/")]
    topics=node.get_topic_names_and_types()
    services=[x for x in node.get_service_names_and_types() if not x[0].startswith("/pm_close_readonly_probe/")]
    actions=get_action_names_and_types(node)
    routes={name for name,_ in actions}
    routes.update(name.removesuffix("/_action/status") for name,types in topics if
                  name.endswith("/_action/status") and "action_msgs/msg/GoalStatusArray" in types)
    observed={}
    for route in sorted(routes):
        node.create_subscription(GoalStatusArray,route+"/_action/status",
            lambda msg,key=route: observed.update({key:[(bytes(g.goal_info.goal_id.uuid).hex(),g.status)
                                                        for g in msg.status_list]}),
            QoSProfile(depth=10,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    if routes:
        end=time.monotonic()+2.
        while time.monotonic()<end:
            rclpy.spin_once(node, timeout_sec=.1)
    status={key:observed.get(key,"UNKNOWN") for key in sorted(routes)} if routes else "UNKNOWN"
    print(json.dumps(dict(domain=os.environ["ROS_DOMAIN_ID"], nodes=nodes,
        topics=topics, services=services, actions=actions, goal_status=status)))
finally:
    node.destroy_node()
    rclpy.shutdown()
