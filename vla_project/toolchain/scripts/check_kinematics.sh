#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
output=$(realpath "$1")
mkdir -p "$output"
source /opt/ros/humble/setup.bash
export AMENT_PREFIX_PATH="$(realpath ../../install/roarm_description):$AMENT_PREFIX_PATH"
export PYTHONDONTWRITEBYTECODE=1
/opt/ros/humble/bin/xacro ../../src/roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro -o "$output/roarm_m3.urdf"
envs/kinematics/bin/python -I -B scripts/check_kinematics.py "$output/roarm_m3.urdf" \
    ../outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/vision/feedback_fk.py \
    /mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-005-RECOVERY-002/wrist-fk-fixture.json "$output/pinocchio.json"
