#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
sim=${ROARM_SIM_ROOT:-$HOME/gazebo_learning/roarm_m3_sim}
out=${1:?新的证据目录}
mkdir -p "$(dirname "$out")"
mkdir "$out"
out=$(realpath "$out")
export ROARM_SIM_DOMAIN=${ROARM_SIM_DOMAIN:-166} ROARM_SIM_PORT=${ROARM_SIM_PORT:-11486}
export ROS_LOG_DIR="$out/ros" LIBGL_ALWAYS_SOFTWARE=1
"$sim/scripts/sim.sh" "controllers:=$sim/config/ros2_controllers_sim009.yaml" "world:=$sim/worlds/roarm_sim009.world" > "$out/launch.log" 2>&1 &
pid=$!
trap 'kill -TERM "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
for _ in $(seq 1 65); do
    kill -0 "$pid" || exit 2
    if grep -q 'Configured and activated.*gripper_controller' "$out/launch.log"; then break; fi
    sleep 1
done
status=0
"$sim/scripts/sim.sh" exec timeout 100 /usr/bin/python3 -B -m scripts.route_c_gazebo "$sim" > "$out/loop.jsonl" 2> "$out/loop.err" || status=$?
printf 'route_c=%s\n' "$status" | tee "$out/status.txt"
exit "$status"
