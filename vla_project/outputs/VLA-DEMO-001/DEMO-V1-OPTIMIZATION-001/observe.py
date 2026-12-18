"""只读采集场景、控制器 Action 结果及官方 MTC 解。"""

import ctypes
import os
import signal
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
from rclpy.signals import SignalHandlerOptions
from rosidl_runtime_py.convert import message_to_ordereddict
from sensor_msgs.msg import JointState


def fields(message):
    return message_to_ordereddict(message)


def log(kind, data):
    print(json.dumps([time.time(), kind, data], default=lambda b: int.from_bytes(b, "little")), flush=True)


if len(sys.argv) > 2:
    manager_pid = int(sys.argv[2])
    linux = ctypes.CDLL(None, use_errno=True)
    if linux.prctl(1, signal.SIGTERM, 0, 0, 0) != 0 or os.getppid() != manager_pid:
        raise SystemExit("Cannot bind recorder lifecycle to the task manager")

stopping = False


def stop_recorder(_signal, _frame):
    global stopping
    stopping = True


signal.signal(signal.SIGTERM, stop_recorder)
signal.signal(signal.SIGINT, stop_recorder)
rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
node = rclpy.create_node("official_tabletop_observer")
started_ns = node.get_clock().now().nanoseconds

def current_goals(message):
    # Action status has transient-local QoS and can contain earlier task/reset goals.
    return [goal for goal in message.status_list
            if goal.goal_info.stamp.sec * 1_000_000_000 + goal.goal_info.stamp.nanosec >= started_ns]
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
    state = [(bytes(goal.goal_info.goal_id.uuid).hex(), goal.status) for goal in current_goals(message)]
    if state != last.get(topic):
        last[topic] = state
        log(topic, state)
        log("action_clock", {"action": topic, "monotonic_ns": time.monotonic_ns(),
                             "system_ns": time.time_ns(), "ros_ns": node.get_clock().now().nanoseconds,
                             "server_goal_stamp_ns": {
                                 bytes(goal.goal_info.goal_id.uuid).hex():
                                     goal.goal_info.stamp.sec * 1_000_000_000 + goal.goal_info.stamp.nanosec
                                 for goal in current_goals(message)}})
    if not client.service_is_ready():
        return
    for goal in current_goals(message):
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


def action_feedback(message, topic):
    now = time.monotonic()
    key = ("feedback", topic)
    if now - last.get(key, 0.0) < 0.1:
        return
    last[key] = now
    log("action_feedback", [topic, bytes(message.goal_id.uuid).hex(), fields(message.feedback)])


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
    if now - last.get("joint_time", 0) >= 0.005:
        last["joint_time"] = now
        log("joint_states", dict(zip(message.name, message.position)))


for topic in ("/monitored_planning_scene", "/planning_scene"):
    node.create_subscription(PlanningScene, topic, lambda msg, name=topic: scene(msg, name), 20)

for topic, action in (
    ("/execute_task_solution", ExecuteTaskSolution),
    ("/hand_controller/follow_joint_trajectory", FollowJointTrajectory),
    ("/gripper_controller/gripper_cmd", GripperCommand),
):
    endpoint = {
        "/execute_task_solution": "/_roarm_control/execute_task_solution",
        "/hand_controller/follow_joint_trajectory": "/_roarm_control/hand",
        "/gripper_controller/gripper_cmd": "/_roarm_control/gripper",
    }[topic]
    client = node.create_client(action.Impl.GetResultService, endpoint + "/_action/get_result")
    node.create_subscription(
        GoalStatusArray,
        endpoint + "/_action/status",
        lambda msg, name=topic, kind=action, result=client: action_status(msg, name, kind, result),
        transient,
    )

    node.create_subscription(action.Impl.FeedbackMessage, endpoint + "/_action/feedback",
                             lambda msg, name=topic: action_feedback(msg, name), 10)

node.create_subscription(JointState, "/joint_states", joints, qos_profile_sensor_data)
node.create_subscription(TaskDescription, "/description", description, transient)
node.create_subscription(TaskStatistics, "/statistics", statistics, transient)
log("observer_ready", str(output))
try:
    while not stopping and rclpy.ok():
        rclpy.spin_once(node, timeout_sec=.1)
except (KeyboardInterrupt, ExternalShutdownException):
    pass
finally:
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
