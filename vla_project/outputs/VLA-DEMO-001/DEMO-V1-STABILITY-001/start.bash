#!/usr/bin/env bash
set -eo pipefail
cd ~/roarm_ws
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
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
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=${ROARM_UI_DOMAIN_ID:-102}
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENCV_FOR_THREADS_NUM=1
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
# WSL 仅在 RViz 进程中使用主机已经安装的中文字体。
if [[ -r /mnt/c/Windows/Fonts/msyh.ttc ]] && command -v fc-list >/dev/null &&
   [[ -z $(fc-list :lang=zh family) ]]; then
  font_dir="$root/workspace/rviz-host-font"
  mkdir -p "$font_dir"
  if [[ ! -L "$font_dir/msyh.ttc" ]]; then
    ln -s /mnt/c/Windows/Fonts/msyh.ttc "$font_dir/msyh.ttc"
  fi
  export ROARM_RVIZ_FONTCONFIG="$ROARM_UI_EVIDENCE/rviz-fonts.conf"
  cat > "$ROARM_RVIZ_FONTCONFIG" <<EOF
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <include>/etc/fonts/fonts.conf</include>
  <dir>$font_dir</dir>
  <cachedir>$root/workspace/rviz-font-cache</cachedir>
</fontconfig>
EOF
fi
printf '%s\n' "$graph" > "$ROARM_UI_EVIDENCE/graph-before.log"
cp "$root/startup.yaml" "$ROARM_UI_EVIDENCE/startup.yaml"
cp "$root/control.launch.py" "$root/stability001.rviz" "$ROARM_UI_EVIDENCE/"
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
  if [[ -f "$ROARM_UI_EVIDENCE/development.log" && -f "$ROARM_UI_EVIDENCE/initial.cdr" ]]; then
    audit_exit=0
    audit_mode="$ROARM_MULTI_TEST"
    if [[ "$test_exit" -ne 0 ]]; then audit_mode=partial; fi
    python3 "$root/audit_runs.py" "$ROARM_UI_EVIDENCE" "$audit_mode" \
      >"$ROARM_UI_EVIDENCE/audit.jsonl" 2>"$ROARM_UI_EVIDENCE/audit-error.log" || audit_exit=$?
    printf 'audit exit=%s\n' "$audit_exit" >> "$ROARM_UI_EVIDENCE/exit-codes.log"
    if [[ "$status" -eq 0 ]]; then status=$audit_exit; fi
  fi
fi
if [[ "$status" -eq 0 ]]; then status=$graph_exit; fi
if [[ ! -s "$ROARM_UI_EVIDENCE/process-exits.tsv" ]] ||
   ! awk -F '\t' '$3 != 0 { failed=1 } END { exit failed }' "$ROARM_UI_EVIDENCE/process-exits.tsv"; then
  printf 'child process exit check=1\n' >> "$ROARM_UI_EVIDENCE/exit-codes.log"
  if [[ "$status" -eq 0 ]]; then status=1; fi
else
  printf 'child process exit check=0\n' >> "$ROARM_UI_EVIDENCE/exit-codes.log"
fi
exit "$status"
