"""Launch only a local Mock installation with the private task execution routes."""
import sys
import os
import runpy
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import EmitEvent, ExecuteProcess, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch_ros.actions import Node


def generate_launch_description():
    root = Path(__file__).resolve().parent
    evidence_dir = Path(os.environ["ROARM_UI_EVIDENCE"])
    share = Path(get_package_share_directory("roarm_moveit_mtc_demo"))
    original = runpy.run_path(str(share / "launch" / "run.launch.py"))
    model = original["get_moveit_config"]("roarm_m3")
    config = model.moveit_config
    headless = os.getenv("ROARM_EXTENSION_HEADLESS") == "1" and bool(os.getenv("ROARM_EXTENSION_TEST"))
    controller_routes = [
        ("/hand_controller/follow_joint_trajectory", "/_roarm_control/hand"),
        ("/gripper_controller/gripper_cmd", "/_roarm_control/gripper"),
    ]
    action_routes = []
    for original, private in controller_routes + [
        ("/execute_task_solution", "/_roarm_control/execute_task_solution"),
        ("/execute_trajectory", "/_roarm_control/generic_trajectory")
    ]:
        action_routes.extend((original + suffix, private + suffix) for suffix in (
            "/_action/send_goal", "/_action/get_result", "/_action/cancel_goal",
            "/_action/status", "/_action/feedback",
        ))
    controller_actions = action_routes[:10]
    rsp = Node(package="robot_state_publisher", executable="robot_state_publisher",
               parameters=[config.robot_description])
    move_group = Node(
        package="moveit_ros_move_group", executable="move_group", output="screen",
        parameters=[config.to_dict(), {
            "publish_robot_description_semantic": True,
            "sensors": ["none"],
            "allow_trajectory_execution": True,
            "trajectory_execution.allowed_goal_duration_margin": 2.5,
            "trajectory_execution.execution_duration_monitoring": True,
            "publish_planning_scene": True,
            "publish_geometry_updates": True,
            "publish_state_updates": True,
            "publish_transforms_updates": True,
            "capabilities": "move_group/ExecuteTaskSolutionCapability",
            "disable_capabilities": (
                "move_group/MoveGroupMoveAction move_group/MoveGroupExecuteTrajectoryAction "
                "move_group/MoveGroupExecuteService"
            ),
        }], remappings=action_routes,
    )
    controller = Node(
        package="controller_manager", executable="ros2_control_node", output="screen",
        parameters=[model.ros2_controllers],
        remappings=[("/controller_manager/robot_description", "/robot_description"),
                    ("/hand_controller/joint_trajectory", "/_roarm_control/trajectory_topic"),
                    *controller_actions],
    )
    spawners = [
        Node(package="controller_manager", executable="spawner", arguments=[name], output="screen")
        for name in ("hand_controller", "gripper_controller", "joint_state_broadcaster")
    ]
    manager = Node(package="roarm_task_control", executable="task_manager", output="screen",
                   parameters=[config.to_dict(), str(root/"startup.yaml")])
    auditor = Node(package="roarm_task_control", executable="truth_auditor", output="screen",
                   parameters=[config.to_dict()])
    camera = ExecuteProcess(cmd=[sys.executable, str(root/"vision/mock_camera.py")], output="screen")
    detector, localizer = [ExecuteProcess(
        cmd=[sys.executable, str(root/"vision/node_main.py"), role], output="screen")
        for role in ("detector","localizer")]
    fontconfig = os.environ.get("ROARM_RVIZ_FONTCONFIG")
    rviz = Node(package="rviz2", executable="rviz2", output="screen",
                arguments=["-d", str(evidence_dir/"stability001.rviz")],
                additional_env={"FONTCONFIG_FILE": fontconfig} if fontconfig else {},
                parameters=[config.planning_pipelines, config.robot_description_kinematics, config.joint_limits])
    proxy = ExecuteProcess(cmd=[sys.executable, str(root/"plan_only.py")], output="screen")
    shutdown = [
        RegisterEventHandler(OnProcessExit(
            target_action=process,
            on_exit=[EmitEvent(event=Shutdown(reason=reason))],
        ))
        for process, reason in ((manager, "manager exited"), (proxy, "planning proxy exited"),
            (auditor, "audit exited"), (camera, "camera exited"), (detector, "detector exited"),
            (localizer, "localizer exited"))
    ]
    processes = [rsp, move_group, controller, *spawners, manager, auditor, camera, detector, localizer, proxy]
    if not headless:
        processes.append(rviz)
        shutdown.append(RegisterEventHandler(OnProcessExit(
            target_action=rviz, on_exit=[EmitEvent(event=Shutdown(reason="RViz closed"))])))
    if os.environ.get("ROARM_EXTENSION_TEST"):
        test = ExecuteProcess(cmd=[sys.executable, str(root / "verify.py"), os.environ["ROARM_EXTENSION_TEST"]], output="screen")
        shutdown.append(RegisterEventHandler(OnProcessExit(
            target_action=test,
            on_exit=[EmitEvent(event=Shutdown(reason="Multi-object development finished"))],
        )))
        processes.append(test)
    evidence = evidence_dir / "process-exits.tsv"

    def record_exit(event, context):
        with evidence.open("a") as stream:
            stream.write(f"{event.process_name}\t{event.pid}\t{event.returncode}\n")
        return []

    return LaunchDescription([RegisterEventHandler(OnProcessExit(on_exit=record_exit)),
                              *shutdown, *processes])
