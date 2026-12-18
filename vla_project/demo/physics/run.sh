#!/usr/bin/env bash
set -euo pipefail
demo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
sim="$HOME/gazebo_learning/roarm_m3_sim"
out=${1:?new output directory}
scene=${2:?scene}
slot=${3:?left, right or settle}
period=${4:?closure duration}
shift 4
mkdir "$out"
out=$(realpath "$out")
ROARM_SIM_PORT=$(/usr/bin/python3 -B -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
export ROARM_SIM_DOMAIN="$((130 + RANDOM % 90))" ROARM_SIM_PORT ROS_LOG_DIR="$out/ros"
export ROS_LOCALHOST_ONLY=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$sim/scripts${PYTHONPATH:+:$PYTHONPATH}"
exec > >(tee "$out/command.log") 2>&1
set -x
printf "ROS_DOMAIN_ID=%s GAZEBO_MASTER_PORT=%s\n" "$ROARM_SIM_DOMAIN" "$ROARM_SIM_PORT"
/usr/bin/python3 -B "$demo/scene.py" "$out" "$scene" "$@"
if [[ $slot == bench ]]; then
    setsid "$sim/scripts/sim.sh" exec gzserver --verbose -s libgazebo_ros_init.so "$out/scene.world" > "$out/launch.log" 2>&1 &
else
    setsid "$sim/scripts/sim.sh" "controllers:=$out/controllers.yaml" "world:=$out/scene.world" "model:=$out/model.urdf" > "$out/launch.log" 2>&1 &
fi
pid=$!
cleanup() {
    local code=$?
    [[ -e "$out/status.txt" ]] || printf "Exit Code: %s\n" "$code" > "$out/status.txt"
    kill -TERM "$pid" 2>/dev/null || true
    for _ in $(seq 1 80); do
        if ! kill -0 -- "-$pid" 2>/dev/null; then break; fi
        sleep .1
    done
    if kill -0 -- "-$pid" 2>/dev/null; then
        printf 'Cleanup: forced exit of owned session group %s\n' "$pid" >> "$out/status.txt"
        kill -KILL -- "-$pid" 2>/dev/null || true
    fi
    wait "$pid" || true
}
trap cleanup EXIT
status=0
if [[ $slot == bench ]]; then
    probe=("$demo/bench_probe.py" "$out")
else
    ready=0
    for _ in $(seq 1 40); do
        kill -0 "$pid"
        if rg -q 'Configured and activated.*gripper_controller' "$out/launch.log"; then ready=1; break; fi
        sleep 1
    done
    [[ $ready == 1 ]]
    probe=("$demo/trial.py" "$out" "$slot" "$period")
fi
"$sim/scripts/sim.sh" exec /usr/bin/time -v -o "$out/resources.log" timeout 75 /usr/bin/python3 -B "${probe[@]}" > "$out/trace.jsonl" 2> "$out/trial.err" || status=$?
ps -o pid,ppid,comm,%cpu,rss -p "$pid" --ppid "$pid" > "$out/processes.log" || true
printf 'Exit Code: %s\n' "$status" > "$out/status.txt"
exit "$status"
