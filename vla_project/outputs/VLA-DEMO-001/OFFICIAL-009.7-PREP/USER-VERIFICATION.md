# OFFICIAL-009.7 · 基础版独立验收

开发 .1–.6 已通过。.7 为 WAITING_USER_VERIFICATION。
原 MTC 布局缺少 Motion Planning，追加 basic.rviz 加入官方 Motion Planning
显示插件，保留 Motion Planning Tasks 与绿色场景，关闭重复场景渲染。
终端 1 用官方 roarm_moveit.launch.py 的 capabilities 与 rviz_config 参数，
维持单 MoveGroup。离线检查通过，现场窗口布局与执行由用户首次确认。

## 终端 1

```bash
(
  # 01 · 加载官方工作区。两个终端都使用本机 ROS 域 89。
  set -eo pipefail
  cd ~/roarm_ws
  source /opt/ros/humble/setup.bash
  source install/setup.bash
  export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=89
  export PYTHONDONTWRITEBYTECODE=1
  : "${DISPLAY:?请在可显示 RViz 的本地 Ubuntu 终端中运行}"
  out="$PWD/vla_project/outputs/VLA-DEMO-001"

  # 02 · 创建本次独立验收目录。把打印出的绝对路径填入终端 2。
  run=$(mktemp -d "$out/official009-user-XXXXXX")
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

## 终端 2

```bash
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
```

## RViz 与验收

1. 确认单窗口包含 Motion Planning 和 Motion Planning Tasks。窗格折叠时从
   Panels 菜单打开和停靠。任务运行时观察机械臂、绿色平台、圆柱和任务轨迹；
   可选解进行预览。请勿点击 Exec、Execute 或 Plan & Execute。
2. 终端 2 必须确认三个控制器 active，出现 SCREEN pass=1、SELECT 和 MTC_RESULT 1。
   若无候选通过，保留失败目录并退出。
3. 观察附着、抬升、转移、下降、松爪、解除附着、向上撤离与回 home，
   留意平台侵入。通过解的采样证据在 task/candidate_*.txt。
4. runtime-fk.json 的 lift.delta[2]、retreat.delta[2] 均须为 0.029–0.031 m，
   home_ok=true，手臂 7 次、夹爪 3 次成功；mtc 状态 4，error_code.val=1。
   FK 失败或证据缺失时保持待验收。门限为 2 mm 非接触净空、≤2 ms
   碰撞采样及 ≤10 ms FCL 距离采样。保留原 ACM、合法接触与关节约束。
5. 正常结束先等待终端 2 返回，再在终端 1 按 Ctrl+C。中止时先终端 2，
   再终端 1。保留 environment.log、controllers.log、task.log、observe.jsonl、
   runtime-fk.json、task/、ROS 日志与 exit-codes.log。出现关停 -11 时，
   单独记录关停异常。该实验为 Mock 离散验证。
6. 待用户亲自完成并反馈后再登记 USER_VERIFIED。

放置偏差见 [OFFICIAL-009-ERR-XY-001](OFFICIAL-009-ERR-XY-001.md)。
