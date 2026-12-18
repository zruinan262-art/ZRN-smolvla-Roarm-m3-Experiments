"""使用官方模型参数和可执行文件，加载本项目保存的桌面场景 YAML。"""

import os
import runpy
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """复用官方 run.launch.py 的 MoveIt 配置函数及参数顺序。"""
    share = Path(get_package_share_directory("roarm_moveit_mtc_demo"))
    official = runpy.run_path(str(share / "launch" / "run.launch.py"))
    config = official["get_moveit_config"](os.environ["ROARM_MODEL"]).moveit_config

    scene_arg = DeclareLaunchArgument(
        "scene_config",
        default_value=str(Path(__file__).with_name("tabletop_z150.yaml")),
        description="项目自有场景 YAML 的绝对路径",
    )
    pick_place = Node(
        package="roarm_moveit_mtc_demo",
        executable="pick_place",
        output="screen",
        parameters=[
            config.robot_description,
            config.robot_description_semantic,
            config.robot_description_kinematics,
            config.joint_limits,
            config.planning_pipelines,
            LaunchConfiguration("scene_config"),
        ],
    )
    return LaunchDescription([scene_arg, pick_place])
