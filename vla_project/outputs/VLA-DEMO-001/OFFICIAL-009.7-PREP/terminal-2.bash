(
  # 04 · 加载相同本机域和已编译的隔离包。
  set -eo pipefail
  cd ~/roarm_ws
  source /opt/ros/humble/setup.bash
  source install/setup.bash
  out="$PWD/vla_project/outputs/VLA-DEMO-001"
  base="$out/OFFICIAL-009-A"
  source "$base/workspace/install/local_setup.bash"
  export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=89
  export PYTHONDONTWRITEBYTECODE=1
  unset PYTHONOPTIMIZE

  # 05 · 使用终端 1 刚打印的绝对路径，每次独立验收使用新目录。
  read -r -p '粘贴终端 1 打印的证据目录：' run
  [[ "$run" == "$out"/official009-user-* && -f "$run/environment.log" ]]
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
  python3 "$base/observe.py" "$OFFICIAL009_EVIDENCE" > "$run/observe.jsonl" 2>&1 &
  observer=$!
  for attempt in {1..50}; do
    if rg -q '"joint_states"' "$run/observe.jsonl"; then break; fi
    kill -0 "$observer" 2>/dev/null || break
    sleep 0.2
  done
  rg -q '"joint_states"' "$run/observe.jsonl" ||
    { printf '记录器未收到关节状态，请检查 observe.jsonl。\n' >&2; exit 1; }

  # 08 · 原版筛选器自动选解并执行。没有合格解时保留失败日志。
  status=0
  ros2 launch "$base/safe_cylinder.launch.py" scene_config:="$base/cylinder.yaml" \
    |& tee -i "$run/task.log" || status=$?
  printf 'task pipeline exit=%s\n' "$status" | tee -a "$run/exit-codes.log"
  test "$status" -eq 0
  rg -q 'SCREEN .*pass=1' "$run/task.log"
  rg -q 'SELECT ' "$run/task.log"
  rg -q 'MTC_RESULT 1([[:space:]]|$)' "$run/task.log" ||
    { printf '未取得 MTC 成功结果，保留当前证据。\n' >&2; exit 1; }

  # 09 · 保持记录器至最终关节数据写入，再复算抬升、撤离及 home。
  sleep 1
  python3 "$base/runtime_measure.py" "$base/fk-model.urdf" "$run/observe.jsonl" \
    2> >(tee "$run/fk-stderr.log" >&2) | tee "$run/runtime-fk.json"
  rg -n 'SCREEN |SELECT |MTC_RESULT' "$run/task.log"
  printf '程序核验通过，等待你确认 RViz 观察和证据目录：%s\n' "$run"
)
