#!/bin/bash
# 独立构建和运行 MoveIt 碰撞检查。只展开本地模型，不启动 ROS 节点。
set -eo pipefail
repo=$(cd "$(dirname -- "$0")/../../.." && pwd)
source /opt/ros/humble/setup.bash
export AMENT_PREFIX_PATH="$repo/install/roarm_description:$AMENT_PREFIX_PATH"
build=${M3S_SCENE_BUILD_DIR:-/tmp/m3s-offline-scene-build}
source_dir="$repo/vla_project/m3s/offline"
cmake -S "$source_dir" -B "$build" >/dev/null
cmake --build "$build" -j2 >/dev/null
model="$repo/src/roarm_main"
xacro "$model/roarm_description/urdf/roarm_m3/roarm_m3.xacro" -o "$build/roarm_m3.urdf"
"$build/scene_check" "$build/roarm_m3.urdf" "$model/roarm_moveit/config/roarm_m3/roarm_m3.srdf" "$source_dir/workspace.json" "$@"
