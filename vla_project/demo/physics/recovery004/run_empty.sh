#!/usr/bin/env bash
set -euo pipefail
code=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
sim="$HOME/gazebo_learning/roarm_m3_sim"
root="$HOME/roarm_ws/vla_project/outputs/VLA-DEMO-001"
out=$1
mode=seed
trial=$2
mkdir "$out"
out=$(realpath "$out")
REC="$root/PHASE-02-RECOVERY-002"
previous="$code/../recovery002"
export ROARM_SIM_DOMAIN="$((130+RANDOM%90))" ROS_LOG_DIR="$out/ros"
ROARM_SIM_PORT=$(/usr/bin/python3 -B -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
export ROARM_SIM_PORT PYTHONPATH="$sim/scripts" PYTHONDONTWRITEBYTECODE=1 LIBGL_ALWAYS_SOFTWARE=1
exec > "$out/command.log" 2>&1
set -x
printf 'GAZEBO_MASTER_PORT=%s\n' "$ROARM_SIM_PORT"
status=0
pid=
cleanup() {
  local result=$?
  printf 'Exit Code: %s\n' "$result" > "$out/status.txt"
  [[ -n $pid ]] || return 0
  kill -TERM "$pid" 2>/dev/null || true
  for _ in $(seq 1 50); do
    kill -0 -- "-$pid" 2>/dev/null || break
    sleep .1
  done
  kill -KILL -- "-$pid" 2>/dev/null || true
  wait "$pid" || true
}
trap cleanup EXIT
/usr/bin/python3 -B "$previous/prepare.py" "$out" "$root/PHASE-02-RECOVERY-001/001.4.3-R-F" "$REC/native.so" "$mode"
cmp "$out/controllers.yaml" "$REC/001.4.3-R.7-flat-001/controllers.yaml"
cmp "$out/model.urdf" "$REC/001.4.3-R.7-flat-001/model.urdf"
/usr/bin/python3 -B "$code/configure.py" "$trial" "$out"
export AMENT_PREFIX_PATH="$REC/overlay:${AMENT_PREFIX_PATH:-/opt/ros/humble}"
export LD_LIBRARY_PATH="$REC/overlay/lib:${LD_LIBRARY_PATH:-}"
setsid "$sim/scripts/sim.sh" "world:=$out/scene.world" "model:=$out/model.urdf" "controllers:=$out/controllers.yaml" > "$out/launch.log" 2>&1 &
pid=$!
touch "$out/launch.log"
"$sim/scripts/sim.sh" exec timeout 40 /usr/bin/python3 -B "$previous/observe.py" "$out" "$mode" > "$out/trace.jsonl" 2> "$out/observer.err"
"$sim/scripts/sim.sh" exec timeout --signal=INT --kill-after=5 160 /usr/bin/python3 -B "$code/empty.py" "$out" > "$out/physical.jsonl" 2> "$out/physical.err"
