# OFFICIAL-009.7-RECOVERY-001 · GNU grep 兼容恢复

OFFICIAL-009.7.1 基础版显示经用户现场验证。用户确认同一窗口可见
Motion Planning 和 Motion Planning Tasks，单 MoveGroup 和三个 active
控制器就绪。OFFICIAL-009.7.2 在任务执行前退出。已保存用户原目录
official009-user-EDIoN1，本文目录的 first-attempt-snapshot 另存关键日志。

原 terminal-2.bash 第 42、46、55、56、57、64 行依赖 rg。用户终端缺少
该命令。前两处把 shell 的命令找不到与无匹配混同。现以 GNU grep 完整扫描
日志，0 匹配、1 无匹配、2 文件或工具错误。grep -En 输出带行号的任务摘要。
仍使用冻结 .7-PREP 的 RViz 配置、OFFICIAL-009-A 记录器、FK、任务包与参数。
预检报告缺少的具体外部命令、Python 模块、ROS 包或可执行文件。

## 安全退出旧环境

若旧终端 2 仍在运行，先回其终端按 Ctrl+C 并等提示符。如果已提前退出，
无需再次操作该终端。回旧终端 1 按一次 Ctrl+C，等启动程序退出、RViz 关闭
及终端提示符返回。旧环境日志保留在原目录。若出现 move_group -11，保留
关停记录。若旧实例仍在运行，先不要启动恢复版终端 1。当前会话未触碰用户进程。

## 新验收进入方式

先在终端 1 启动恢复版，记录新生成的 official009-user-r001-* 目录。
确认三个控制器已激活、RViz 显示双面板，再启动终端 2 并按提示粘贴新路径。

### 终端 1

```bash
(
  # 01 · 加载官方工作区。两个终端都使用本机 ROS 域 89。
  set -eo pipefail
  cd ~/roarm_ws
  out="$PWD/vla_project/outputs/VLA-DEMO-001"
  source "$out/OFFICIAL-009.7-RECOVERY-001/preflight.bash"
  require_commands bash dirname python3 mktemp tee
  require_file /opt/ros/humble/setup.bash
  require_file install/setup.bash
  source /opt/ros/humble/setup.bash
  source install/setup.bash
  export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=89
  export PYTHONDONTWRITEBYTECODE=1
  : "${DISPLAY:?请在可显示 RViz 的本地 Ubuntu 终端中运行}"
  require_commands ros2
  check_python_environment environment
  for package in roarm_moveit moveit_ros_move_group rviz2 controller_manager moveit_task_constructor_capabilities; do
    check_ros_package "$package"
  done
  require_file "$out/OFFICIAL-009.7-PREP/basic.rviz"

  # 02 · 创建本次独立验收目录。把打印出的绝对路径填入终端 2。
  run=$(mktemp -d "$out/official009-user-r001-XXXXXX")
  export ROS_LOG_DIR="$run/ros-environment"
  printf '将此路径填入终端 2：%s\n' "$run"

  # 03 · 单 MoveGroup 加载 MTC 执行能力，并在一个 RViz 窗口使用基础版布局。
  # 保持本终端运行，看到三个 Configured and activated 后再启动终端 2。
  # 完成后按 Ctrl+C。tee -i 保留关停输出。
  trap ':' INT
  status=0
  ros2 launch roarm_moveit roarm_moveit.launch.py \
    capabilities:=move_group/ExecuteTaskSolutionCapability \
    rviz_config:="$out/OFFICIAL-009.7-PREP/basic.rviz" \
    |& tee -i "$run/environment.log" || status=$?
  printf 'environment pipeline exit=%s\n' "$status" | tee -a "$run/exit-codes.log"
  exit "$status"
)
```

### 终端 2

```bash
(
  # 04 · 加载相同本机域和已编译的隔离包。
  set -eo pipefail
  cd ~/roarm_ws
  out="$PWD/vla_project/outputs/VLA-DEMO-001"
  source "$out/OFFICIAL-009.7-RECOVERY-001/preflight.bash"
  require_commands bash dirname python3 mkdir timeout tee sed awk grep sleep
  require_file /opt/ros/humble/setup.bash
  require_file install/setup.bash
  source /opt/ros/humble/setup.bash
  source install/setup.bash
  base="$out/OFFICIAL-009-A"
  require_file "$base/workspace/install/local_setup.bash"
  source "$base/workspace/install/local_setup.bash"
  export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=89
  export PYTHONDONTWRITEBYTECODE=1
  unset PYTHONOPTIMIZE
  require_commands ros2
  check_python_environment task
  check_ros_package roarm_official009
  check_ros_package roarm_moveit_mtc_demo
  require_executable "$base/workspace/install/roarm_official009/lib/roarm_official009/pick_place"
  for file in observe.py runtime_measure.py fk-model.urdf safe_cylinder.launch.py cylinder.yaml; do
    require_file "$base/$file"
  done

  # 05 · 使用终端 1 刚打印的绝对路径，每次独立验收使用新目录。
  read -r -p '粘贴终端 1 打印的证据目录：' run
  [[ "$run" == "$out"/official009-user-r001-* && -d "$run" && ! -L "$run" &&
      "${run#"$out/"}" != */* ]] ||
    { printf '请使用终端 1 新生成的 recovery 证据路径。\n' >&2; exit 2; }
  require_file "$run/environment.log"
  mkdir "$run/task"
  export OFFICIAL009_EVIDENCE="$run/task" OFFICIAL009_EXECUTE=1
  export ROS_LOG_DIR="$run/ros-task"

  # 06 · 查询控制器。三个控制器全部 active 后才继续。
  timeout 15s ros2 control list_controllers |& tee "$run/controllers.log"
  for name in hand_controller gripper_controller joint_state_broadcaster; do
    sed -E 's/\x1B\[[0-9;]*m//g' "$run/controllers.log" |
      awk -v name="$name" '$1 == name && $NF == "active" {ok=1} END {exit !ok}' ||
      { printf '控制器未处于 active：%s\n' "$name" >&2; exit 1; }
  done

  # 07 · 启动只读记录器。收到 /joint_states 后才允许运行任务。
  observer=
  cleanup() {
    if [[ -n "$observer" ]]; then
      kill -TERM "$observer" 2>/dev/null || true
      wait "$observer" 2>/dev/null || true
    fi
  }
  trap cleanup EXIT
  trap 'exit 130' INT
  : > "$run/observe.jsonl"
  python3 "$base/observe.py" "$OFFICIAL009_EVIDENCE" > "$run/observe.jsonl" 2>&1 &
  observer=$!
  # 子进程与轮询共用已打开的日志，确保首轮检查时文件存在。
  for attempt in {1..50}; do
    if match_log "$joint_pattern" "$run/observe.jsonl"; then
      break
    else
      status=$?
      [[ $status -eq 1 ]] || exit "$status"
    fi
    kill -0 "$observer" 2>/dev/null || break
    sleep 0.2
  done
  require_match "$joint_pattern" "$run/observe.jsonl" \
    '等待结束，日志中无关节数据。请检查 observe.jsonl 中的记录器状态。'

  # 08 · 原版筛选器自动选解并执行。没有合格解时保留失败日志。
  status=0
  ros2 launch "$base/safe_cylinder.launch.py" scene_config:="$base/cylinder.yaml" \
    |& tee -i "$run/task.log" || status=$?
  printf 'task pipeline exit=%s\n' "$status" | tee -a "$run/exit-codes.log"
  test "$status" -eq 0
  check_task_log "$run/task.log"

  # 09 · 保持记录器至最终关节数据写入，再复算抬升、撤离及 home。
  sleep 1
  python3 "$base/runtime_measure.py" "$base/fk-model.urdf" "$run/observe.jsonl" \
    2> >(tee "$run/fk-stderr.log" >&2) | tee "$run/runtime-fk.json"
  summary_status=0
  grep -En -- "$summary_pattern" "$run/task.log" || summary_status=$?
  if [[ $summary_status -ne 0 ]]; then
    printf '日志摘要读取失败（grep 退出 %s）：%s\n' "$summary_status" "$run/task.log" >&2
    exit 2
  fi
  printf '程序核验通过，等待你确认 RViz 观察和证据目录：%s\n' "$run"
)
```

## 验收与停止

自动筛选通过才执行。查看 SCREEN pass=1、SELECT 和 MTC_RESULT 1。
在 RViz 观察附着、抬升、转移、下降、松爪、解除附着、向上撤离和回 home。
请勿点击 Exec 或 Plan & Execute。runtime-fk.json 中两段 delta[2] 都要在
0.029–0.031 m，home_ok 为 true，七个手臂和三个夹爪 Action 成功，任务状态
为 4、MoveIt 值为 1。若脚本、日志或 FK 检查失败，保留目录并报告实际结果。
验收门限仍为 2 mm 非接触采样净空、≤2 ms 碰撞采样、≤10 ms FCL 距离采样。
完成后等待终端 2 退出，再对终端 1 按 Ctrl+C，保存所有日志。

OFFICIAL-009.1–.6 COMPLETED。OFFICIAL-009.7 WAITING_USER_VERIFICATION。
OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。等待用户独立结果。
