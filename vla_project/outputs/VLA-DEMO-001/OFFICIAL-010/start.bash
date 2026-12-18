#!/usr/bin/env bash
set -eo pipefail
cd ~/roarm_ws
out="$PWD/vla_project/outputs/VLA-DEMO-001"
root="$out/OFFICIAL-010"
source "$root/preflight.bash"
require_commands bash dirname python3 mktemp tee timeout grep flock
source /opt/ros/humble/setup.bash
source install/setup.bash
require_file "$root/workspace/install/local_setup.bash"
source "$root/workspace/install/local_setup.bash"
require_commands ros2
check_python_environment task
check_ros_package roarm_task_control
: "${DISPLAY:?需要本机 RViz 图形终端}"
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=${ROARM_UI_DOMAIN_ID:-97}
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
# 在所选域检查冲突，用户旧会话由其自行退出。
[[ "$ROS_DOMAIN_ID" =~ ^[0-9]+$ ]] || { printf '本机 ROS 域必须是数字。\n' >&2; exit 2; }
exec 9>"/tmp/roarm-task-control-${UID}-${ROS_DOMAIN_ID}.lock"
flock -n 9 || { printf '该域已有本工具实例。\n' >&2; exit 2; }
if ! graph=$(python3 "$root/graph.py" empty); then
  printf '%s\n' "$graph"
  printf 'ROS 域 %s 已有实验节点。请从原终端退出旧会话。\n' "$ROS_DOMAIN_ID" >&2
  exit 2
fi
export ROARM_UI_ROOT="$root" ROARM_UI_BASELINE="$root"
export ROARM_UI_EVIDENCE="$(mktemp -d "$root/run-XXXXXX")"
export ROS_LOG_DIR="$ROARM_UI_EVIDENCE/ros"
printf '%s\n' "$graph" > "$ROARM_UI_EVIDENCE/graph-before.log"
cp "$root/startup.yaml" "$ROARM_UI_EVIDENCE/startup.yaml"
cp "$root/control.launch.py" "$root/multi.rviz" "$ROARM_UI_EVIDENCE/"
cp "$root/control.launch.py" "$root/multi.rviz" "$ROARM_UI_EVIDENCE/"
printf 'Evidence Directory: %s\n' "$ROARM_UI_EVIDENCE"
trap ':' INT
status=0
ros2 launch "$root/control.launch.py" |& tee -i "$ROARM_UI_EVIDENCE/launch.log" || status=$?
printf 'launch pipeline exit=%s\n' "$status" | tee "$ROARM_UI_EVIDENCE/exit-codes.log"
if python3 "$root/graph.py" empty > "$ROARM_UI_EVIDENCE/graph-after.log" 2>&1; then
  graph_exit=0
else
  graph_exit=$?
fi
printf 'graph after exit=%s\n' "$graph_exit" >> "$ROARM_UI_EVIDENCE/exit-codes.log"
if [[ -n ${ROARM_MULTI_TEST:-} ]]; then
  if [[ -f "$ROARM_UI_EVIDENCE/development-exit" ]]; then
    read -r test_exit < "$ROARM_UI_EVIDENCE/development-exit"
  else
    test_exit=1
  fi
  printf 'development exit=%s\n' "$test_exit" >> "$ROARM_UI_EVIDENCE/exit-codes.log"
  if [[ "$status" -eq 0 ]]; then status=$test_exit; fi
fi
if [[ "$status" -eq 0 ]]; then status=$graph_exit; fi
exit "$status"
