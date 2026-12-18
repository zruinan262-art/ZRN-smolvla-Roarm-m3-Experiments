# 两个入口共用的离线依赖检查与日志判定。无启动动作。
require_commands() {
  local name
  for name in "$@"; do
    command -v "$name" >/dev/null ||
      { printf '缺少必要命令：%s\n' "$name" >&2; return 2; }
  done
}

require_file() {
  [[ -f "$1" && -r "$1" ]] ||
    { printf '文件缺失、不可读或不是普通文件：%s\n' "$1" >&2; return 2; }
}

require_executable() {
  [[ -f "$1" && -x "$1" ]] ||
    { printf '缺少可执行文件：%s\n' "$1" >&2; return 2; }
}

# 扫描完整文件并保留 grep 语义：0 匹配，1 无匹配，其他为读取或执行错误。
# 不用 -q，避免它在已找到匹配后掩盖后续读取错误。
match_log() {
  local pattern=$1 file=$2 status=0
  require_file "$file" || return $?
  grep -E -- "$pattern" "$file" >/dev/null || status=$?
  case "$status" in
    0|1) return "$status" ;;
    *) printf '日志检查错误（grep 退出 %s）：%s\n' "$status" "$file" >&2; return 2 ;;
  esac
}

require_match() {
  local status=0
  match_log "$1" "$2" || status=$?
  if [[ $status -eq 1 ]]; then printf '%s\n' "$3" >&2; fi
  return "$status"
}

joint_pattern='^\[[0-9]+([.][0-9]+)?,[[:blank:]]*"joint_states",[[:blank:]]*\{.*\}[[:blank:]]*\][[:blank:]]*$'
task_prefix='^(\[pick_place-[0-9]+\][[:blank:]]+)?'
screen_pattern="${task_prefix}SCREEN candidate=[0-9]+ pass=1([[:space:]]|$)"
select_pattern="${task_prefix}SELECT cost="
result_pattern="${task_prefix}MTC_RESULT 1[[:space:]]*$"
summary_pattern="${task_prefix}(SCREEN |SELECT |MTC_RESULT )"

check_task_log() {
  require_match "$screen_pattern" "$1" '任务日志没有 SCREEN pass=1。' || return $?
  require_match "$select_pattern" "$1" '任务日志没有 SELECT。' || return $?
  require_match "$result_pattern" "$1" '任务日志没有 MTC_RESULT 1。' || return $?
}

check_python_environment() {
  python3 - "$1" <<'PY'
import sys
from importlib import import_module

common = ("ament_index_python.packages", "launch", "launch_ros.actions",
          "moveit_configs_utils", "xacro", "yaml")
task = ("ros2controlcli.verb.list_controllers", "json", "sys", "time", "pathlib",
        "xml.etree.ElementTree", "numpy", "rclpy", "rclpy.executors", "rclpy.qos",
        "rclpy.serialization", "action_msgs.msg", "control_msgs.action",
        "moveit_msgs.msg", "moveit_task_constructor_msgs.action",
        "moveit_task_constructor_msgs.msg", "moveit_task_constructor_msgs.srv",
        "rosidl_runtime_py.convert", "sensor_msgs.msg")
failed = False
for name in common + (task if sys.argv[1] == "task" else ()):
    try:
        import_module(name)
    except (ImportError, OSError) as exc:
        print(f"Python 依赖检查失败：{name}：{exc}", file=sys.stderr)
        failed = True
if failed:
    sys.exit(2)
PY
}

check_ros_package() {
  ros2 pkg prefix "$1" >/dev/null ||
    { printf '缺少 ROS 包：%s\n' "$1" >&2; return 2; }
}
