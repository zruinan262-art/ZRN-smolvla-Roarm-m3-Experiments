#!/usr/bin/env bash
set -euo pipefail
code=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
sim="$HOME/gazebo_learning/roarm_m3_sim"
out=$1
mode=$2
plugin=$3
mkdir "$out"
out=$(realpath "$out")
export ROARM_SIM_DOMAIN="$((130+RANDOM%90))" ROS_LOG_DIR="$out/ros"
ROARM_SIM_PORT=$(/usr/bin/python3 -B -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
export ROARM_SIM_PORT PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$sim/scripts" LIBGL_ALWAYS_SOFTWARE=1
exec > "$out/command.log" 2>&1
set -x
printf 'GAZEBO_MASTER_PORT=%s\n' "$ROARM_SIM_PORT"
/usr/bin/python3 -B "$code/compare.py" "$out" "$mode" "$plugin"
launch="$sim/launch/roarm_gazebo.launch.py"
[[ $mode != C ]] || launch="$out/staged.launch.py"
setsid "$sim/scripts/sim.sh" exec ros2 launch "$launch" "world:=$out/scene.world" "model:=$out/model.urdf" "controllers:=$out/controllers.yaml" > "$out/launch.log" 2>&1 &
pid=$!
cleanup() {
  local status=$?
  printf 'Exit Code: %s\n' "$status" > "$out/status.txt"
  kill -TERM "$pid" 2>/dev/null || true
  for _ in $(seq 1 50); do
    kill -0 -- "-$pid" 2>/dev/null || break
    sleep .1
  done
  kill -KILL -- "-$pid" 2>/dev/null || true
  wait "$pid" || true
}
trap cleanup EXIT
"$sim/scripts/sim.sh" exec timeout 25 /usr/bin/python3 -B "$code/observe.py" > "$out/trace.jsonl" 2> "$out/observer.err"
