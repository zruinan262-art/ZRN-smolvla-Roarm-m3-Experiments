#!/usr/bin/env bash
# 每次使用独立域和新的 scene/controller 进程，保留所有退出码。
set -euo pipefail
trial_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
evidence="$trial_dir/$1"
domain=$2
mkdir "$evidence"
# ROS Humble 的 setup 脚本会读取尚未声明的环境变量。
set +u
source /opt/ros/humble/setup.bash
source "$HOME/roarm_ws/install/setup.bash"
source "$trial_dir/workspace/install/local_setup.bash"
set -u
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID="$domain"
export ROS_LOG_DIR="$evidence/ros" OFFICIAL009_EVIDENCE="$evidence"
export OFFICIAL009_EXECUTE=1 PYTHONDONTWRITEBYTECODE=1
demo= observer=
cleanup() {
    if [[ -n $observer ]]; then
        kill -TERM "$observer" 2>/dev/null || true
        wait "$observer" || true
    fi
    if [[ -n $demo ]]; then
        kill -TERM "$demo" 2>/dev/null || true
        local status=0
        wait "$demo" || status=$?
        printf 'demo launch exit=%s\n' "$status" >> "$evidence/exit-codes.log"
    fi
}
trap cleanup EXIT
ros2 launch "$trial_dir/mock_environment.launch.py" > "$evidence/demo.log" 2>&1 &
demo=$!
for _ in {1..100}; do
    if [[ $(rg -c 'Configured and activated' "$evidence/demo.log" || true) == 3 ]]; then break; fi
    if ! kill -0 "$demo" 2>/dev/null; then exit 10; fi
    sleep 0.2
done
[[ $(rg -c 'Configured and activated' "$evidence/demo.log" || true) == 3 ]]
python3 "$trial_dir/observe.py" "$evidence" > "$evidence/observe.jsonl" 2>&1 &
observer=$!
for _ in {1..30}; do
    if rg -q 'joint_states' "$evidence/observe.jsonl"; then break; fi
    if ! kill -0 "$observer" 2>/dev/null; then exit 11; fi
    sleep 0.2
done
rg -q 'joint_states' "$evidence/observe.jsonl"
status=0
ros2 launch "$trial_dir/safe_cylinder.launch.py" scene_config:="$trial_dir/cylinder.yaml" > "$evidence/task.log" 2>&1 || status=$?
printf 'task launch exit=%s\n' "$status" > "$evidence/exit-codes.log"
sleep 1
window=$(xwininfo -root -tree | awk '/mtc.rviz.* - RViz/ && /1920x1043/ {print $1; exit}')
if [[ -n $window ]]; then
    python3 "$trial_dir/screenshot.py" "$window" "$evidence/final.png" || true
fi
test "$status" = 0
rg -q 'MTC_RESULT 1' "$evidence/task.log"
python3 "$trial_dir/runtime_measure.py" "$trial_dir/fk-model.urdf" "$evidence/observe.jsonl" > "$evidence/runtime-fk.json"
