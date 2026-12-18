"""独立 Gazebo Classic 控制链，无真实驱动和额外 controller_manager。"""
from pathlib import Path
import xml.etree.ElementTree as ET

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, ExecuteProcess, OpaqueFunction, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

ROOT = Path(__file__).resolve().parents[1]


def configure(context):
    root = ET.parse(LaunchConfiguration("model").perform(context)).getroot()
    root.find("./gazebo/plugin/parameters").text = str(Path(LaunchConfiguration("controllers").perform(context)).resolve())
    description = ET.tostring(root, encoding="unicode")
    world = LaunchConfiguration("world").perform(context)
    passive = LaunchConfiguration("passive_gripper").perform(context) == "true"
    plugins = ["-s", "libgazebo_ros_init.so", "-s", "libgazebo_ros_factory.so"]
    if passive:
        plugins.extend(["-s", "libgazebo_ros_force_system.so"])
    server = ExecuteProcess(cmd=["gzserver", "--verbose", *plugins, world], output="screen")
    publisher = Node(package="robot_state_publisher", executable="robot_state_publisher",
                     parameters=[{"robot_description": description, "use_sim_time": True}], output="screen")
    spawn = Node(package="gazebo_ros", executable="spawn_entity.py",
                 arguments=["-entity", "roarm_m3", "-topic", "robot_description", "-timeout", "35"], output="screen")
    controllers = ["joint_state_broadcaster", "hand_controller"]
    controllers = ["joint_state_broadcaster"]

    def after_spawn(event, _context):
        if event.returncode:
            return [EmitEvent(event=Shutdown(reason="Gazebo spawn failed"))]
        return [Node(package="controller_manager", executable="spawner",
                     arguments=[*controllers,
                                "--controller-manager", "/controller_manager",
                                "--controller-manager-timeout", "30"], output="screen")]

    return [RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=after_spawn)),
            RegisterEventHandler(OnProcessExit(target_action=server,
                                              on_exit=[EmitEvent(event=Shutdown(reason="Gazebo server exited"))])),
            server, publisher, spawn]


def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument("world", default_value=str(ROOT / "worlds/roarm_control.world")),
                              DeclareLaunchArgument("model", default_value=str(ROOT / "urdf/roarm_m3_sim.urdf")),
                              DeclareLaunchArgument("controllers", default_value=str(ROOT / "config/ros2_controllers.yaml")),
                              DeclareLaunchArgument("passive_gripper", choices=["true", "false"],
                                                    default_value="false"),
                              OpaqueFunction(function=configure)])
