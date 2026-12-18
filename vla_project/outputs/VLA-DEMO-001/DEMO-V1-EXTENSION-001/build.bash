#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source /opt/ros/humble/setup.bash
source "$PWD/../../../.."/install/setup.bash
export CMAKE_BUILD_PARALLEL_LEVEL=1
cd workspace
colcon build --executor sequential --packages-select roarm_vision_interfaces roarm_task_control \
  --cmake-args -DCMAKE_BUILD_TYPE=Release
