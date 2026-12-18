# 只读取已有轨迹与日志；不发现 ROS 节点、不启动任何进程中的实验。
set -eo pipefail
cd ~/roarm_ws
out="$PWD/vla_project/outputs/VLA-DEMO-001"
recovery="$out/OFFICIAL-009.7-RECOVERY-001"
base="$out/OFFICIAL-009-A"
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
source "$recovery/preflight.bash"
require_commands bash dirname python3 mktemp mkdir timeout tee sed awk grep sleep cmp
source /opt/ros/humble/setup.bash
source install/setup.bash
source "$base/workspace/install/local_setup.bash"
require_commands ros2
check_python_environment environment
check_python_environment task
for package in roarm_moveit moveit_ros_move_group rviz2 controller_manager \
  moveit_task_constructor_capabilities roarm_official009 roarm_moveit_mtc_demo; do
  check_ros_package "$package"
done
require_executable "$base/workspace/install/roarm_official009/lib/roarm_official009/pick_place"
printf 'PASS shell commands, Python imports, ROS packages, isolated executable\n'
for script in "$recovery"/*.bash; do bash -n "$script"; done
printf 'PASS syntax for all recovery Bash files\n'
if grep -En -- '(^|[[:blank:]])rg([[:blank:]]|$)' \
  "$recovery/terminal-1.bash" "$recovery/terminal-2.bash" "$recovery/preflight.bash"; then
  exit 1
else
  test "$?" -eq 1
fi
printf 'PASS no ripgrep invocation in entrypoints or preflight\n'

temp=$(mktemp -d /tmp/official009-recovery-test.XXXXXX)
expect() {
  local want=$1 label=$2 got=0
  shift 2
  "$@" > "$temp/stdout" 2> "$temp/stderr" || got=$?
  if [[ "$got" -ne "$want" ]]; then
    printf 'FAIL %s expected=%s actual=%s\n' "$label" "$want" "$got"
    return 1
  fi
  printf 'PASS %s exit=%s\n' "$label" "$got"
}

first="$recovery/first-attempt-snapshot/observe.jsonl"
expect 0 'user initial joint_states recognized' match_log "$joint_pattern" "$first"
: > "$temp/empty"
printf 'warning: "joint_states" subscription failed\n' > "$temp/warning"
printf '[0.1, "observer_ready", "/tmp"]\n' > "$temp/ready"
expect 1 'empty joint log' match_log "$joint_pattern" "$temp/empty"
expect 1 'warning is not joint data' match_log "$joint_pattern" "$temp/warning"
expect 1 'ready marker is not joint data' match_log "$joint_pattern" "$temp/ready"
expect 2 'missing joint log' match_log "$joint_pattern" "$temp/missing"
expect 2 'directory is not a log file' match_log "$joint_pattern" "$temp"
expect 2 'invalid pattern executes error path' match_log '[' "$first"
expect 2 'required command missing' require_commands nonexistent_official009_command
no_grep() ( PATH="$temp/empty-path"; match_log "$joint_pattern" "$first"; )
expect 2 'grep unavailable executes error path' no_grep
expect 1 'task empty log cannot pass' check_task_log "$temp/empty"
expect 2 'task missing log cannot pass' check_task_log "$temp/missing"

for run in development-002 repeat-001 repeat-002 repeat-003; do
  expect 0 "$run SCREEN SELECT MTC_RESULT" check_task_log "$base/$run/task.log"
  expect 0 "$run summary grep -En" grep -En -- "$summary_pattern" "$base/$run/task.log"
  python3 "$base/runtime_measure.py" "$base/fk-model.urdf" "$base/$run/observe.jsonl" > "$temp/fk.json"
  cmp "$temp/fk.json" "$base/$run/runtime-fk.json"
  printf 'PASS %s frozen FK output byte-identical\n' "$run"
done
expect 1 'historical development-001 failing task' check_task_log "$base/development-001/task.log"
for code in -4 10 '1 failed'; do
  printf '[pick_place-1] SCREEN candidate=3 pass=1 sampled_min_m=0.004\n'
  printf '[pick_place-1] SELECT cost=18\n'
  printf '[pick_place-1] MTC_RESULT %s\n' "$code"
done > "$temp/fail-result"
expect 1 'non-success and malformed MTC tokens' check_task_log "$temp/fail-result"
printf 'SCREEN candidate=3 pass=10\nSELECT cost=18\nMTC_RESULT 1\n' > "$temp/fail-screen"
expect 1 'SCREEN pass=10 cannot pass' check_task_log "$temp/fail-screen"
printf 'SCREEN candidate=3 pass=1\nNOT SELECT cost=18\nMTC_RESULT 1\n' > "$temp/fail-select"
expect 1 'missing valid SELECT cannot pass' check_task_log "$temp/fail-select"
expect 1 'first attempt lacks successful Action and FK evidence' \
  python3 "$base/runtime_measure.py" "$base/fk-model.urdf" "$first"
