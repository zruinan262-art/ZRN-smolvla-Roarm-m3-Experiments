#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
source /opt/ros/humble/setup.bash
cd workspace
colcon build --executor sequential --packages-select roarm_vision_interfaces
