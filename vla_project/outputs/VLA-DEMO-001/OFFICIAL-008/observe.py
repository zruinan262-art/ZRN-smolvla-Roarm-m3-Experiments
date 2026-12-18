"""只读采集场景、控制器 Action 结果及官方 MTC 解。"""

import json
import sys
import time
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatusArray
from control_msgs.action import FollowJointTrajectory, GripperCommand
from moveit_msgs.msg import PlanningScene
from moveit_task_constructor_msgs.action import ExecuteTaskSolution
from moveit_task_constructor_msgs.msg import TaskDescription, TaskStatistics
from moveit_task_constructor_msgs.srv import GetSolution
from rclpy.executors import ExternalShutdownException
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.serialization import serialize_message
from rosidl_runtime_py.convert import message_to_ordereddict
from sensor_msgs.msg import JointState


def fields(message):
    return message_to_ordereddict(message)


def log(kind, data):
    print(json.dumps([time.time(), kind, data], default=lambda b: int.from_bytes(b, "little")), flush=True)


rclpy.init()
node = rclpy.create_node("official_tabletop_observer")
output = Path(sys.argv[1])
transient = QoSProfile(depth=20, durability=DurabilityPolicy.TRANSIENT_LOCAL)
last = {}
pending = {}
requested = set()
requested_solutions = set()
stage_names = {}


def scene(message, topic):
    geometry = []
    for obj in message.world.collision_objects:
        geometry.append(fields(obj))
    attachments = [fields(item) for item in message.robot_state.attached_collision_objects]
    state = (message.is_diff, geometry, attachments)
    if state != last.get(topic) and (geometry or attachments):
        last[topic] = state
        log(topic, state)


def action_status(message, topic, action, client):
    state = [(bytes(goal.goal_info.goal_id.uuid).hex(), goal.status) for goal in message.status_list]
    if state != last.get(topic):
        last[topic] = state
        log(topic, state)
    if not client.service_is_ready():
        return
    for goal in message.status_list:
        identifier = bytes(goal.goal_info.goal_id.uuid).hex()
        key = topic, identifier
        if key in requested:
            continue
        requested.add(key)
        request = action.Impl.GetResultService.Request(goal_id=goal.goal_info.goal_id)
        future = client.call_async(request)
        pending[key] = future
        future.add_done_callback(
            lambda f, k=key: log("action_result", [*k, f.result().status, fields(f.result().result)])
        )


def description(message):
    stage_names.update({stage.id: stage.name for stage in message.stages})
    log("task_description", [message.task_id, stage_names])


def statistics(message):
    last["statistics"] = message
    log("task_statistics", fields(message))


def save_solution(future, solution_id):
    solution = future.result().solution
    if not solution.sub_trajectory or any(segment.info.cost == float("inf") for segment in solution.sub_trajectory):
        log("failed_solution", [solution_id, [part.info.comment for part in solution.sub_solution],
                               [part.info.comment for part in solution.sub_trajectory]])
        pending.pop(solution_id, None)
        return
    try:
        (output / f"solution_{solution_id}.cdr").write_bytes(serialize_message(solution))
        segments = []
        for segment in solution.sub_trajectory:
            trajectory = segment.trajectory.joint_trajectory
            segments.append([
                segment.info.stage_id,
                stage_names.get(segment.info.stage_id),
                len(trajectory.points),
                fields(trajectory.points[-1]) if trajectory.points else None,
            ])
        log("solution_saved", [solution_id, segments])
    except OSError as error:
        log("solution_save_error", str(error))
    pending.pop(solution_id, None)


def save_solutions():
    message = last.get("statistics")
    if message is None or not message.stages:
        return
    service = "/get_solution_" + message.task_id
    if service not in last:
        last[service] = node.create_client(GetSolution, service)
    client = last[service]
    if not client.service_is_ready():
        return
    identifiers = [*message.stages[0].solved]
    for stage in message.stages:
        if stage_names.get(stage.id) in ("grasp pose IK", "place pose IK", "approach object", "lower object"):
            identifiers.extend(stage.failed)
    for solution_id in identifiers:
        if solution_id in requested_solutions:
            continue
        requested_solutions.add(solution_id)
        future = client.call_async(GetSolution.Request(solution_id=solution_id))
        pending[solution_id] = future
        future.add_done_callback(lambda f, identifier=solution_id: save_solution(f, identifier))


def joints(message):
    now = time.monotonic()
    if now - last.get("joint_time", 0) >= 0.2:
        last["joint_time"] = now
        log("joint_states", dict(zip(message.name, message.position)))


for topic in ("/monitored_planning_scene", "/planning_scene"):
    node.create_subscription(PlanningScene, topic, lambda msg, name=topic: scene(msg, name), 20)

for topic, action in (
    ("/execute_task_solution", ExecuteTaskSolution),
    ("/hand_controller/follow_joint_trajectory", FollowJointTrajectory),
    ("/gripper_controller/gripper_cmd", GripperCommand),
):
    client = node.create_client(action.Impl.GetResultService, topic + "/_action/get_result")
    node.create_subscription(
        GoalStatusArray,
        topic + "/_action/status",
        lambda msg, name=topic, kind=action, result=client: action_status(msg, name, kind, result),
        transient,
    )

node.create_subscription(JointState, "/joint_states", joints, qos_profile_sensor_data)
node.create_subscription(TaskDescription, "/description", description, transient)
node.create_subscription(TaskStatistics, "/statistics", statistics, transient)
node.create_timer(0.5, save_solutions)
log("observer_ready", str(output))
try:
    rclpy.spin(node)
except (KeyboardInterrupt, ExternalShutdownException):
    pass
finally:
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
