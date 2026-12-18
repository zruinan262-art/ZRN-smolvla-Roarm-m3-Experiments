"""复用官方 Mock 环境，并由同一个 MoveGroup 处理场景和 MTC Action。"""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    moveit = Path(get_package_share_directory("roarm_moveit"))
    demo = Path(get_package_share_directory("roarm_moveit_mtc_demo"))
    return LaunchDescription([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(moveit / "launch" / "roarm_moveit.launch.py")),
            launch_arguments={
                "capabilities": "move_group/ExecuteTaskSolutionCapability",
                "rviz_config": str(demo / "rviz" / "mtc.rviz"),
            }.items(),
        ),
    ])
