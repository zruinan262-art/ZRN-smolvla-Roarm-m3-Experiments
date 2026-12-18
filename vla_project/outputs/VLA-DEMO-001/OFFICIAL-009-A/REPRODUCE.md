# OFFICIAL-009.7 · 用户独立验收

使用新的独立本机 ROS 域（示例 89）。项目自有包已在本目录的隔离工作区构建。
终端 1 保持运行，再在终端 2 粘贴第二段。不同终端的命令位于同一个代码块。

```bash
# 01 · 终端 1：加载已有官方环境，选择 RoArm-M3 和本机 ROS 域。
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
case_dir="$PWD/vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-A"
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=89

# 02 · 终端 1：通过项目入口启动官方 Mock、RViz 和单个 MoveGroup。
ros2 launch "$case_dir/mock_environment.launch.py"
# 等待三条 Configured and activated，以及 MTC 执行能力加载。

# 03 · 终端 2：加载相同官方环境及项目独立工作区，给本次运行新建证据目录。
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
case_dir="$PWD/vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-A"
source "$case_dir/workspace/install/local_setup.bash"
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=89
export OFFICIAL009_EVIDENCE="$(mktemp -d "$PWD/vla_project/outputs/VLA-DEMO-001/official009-user-XXXXXX")"
export OFFICIAL009_EXECUTE=1

# 04 · 终端 2：启动只读记录器和自动筛选任务。选择与执行由程序完成。
(
  observer=
  trap 'if [ -n "$observer" ]; then kill -TERM "$observer" 2>/dev/null; wait "$observer" 2>/dev/null; fi' EXIT
  python3 "$case_dir/observe.py" "$OFFICIAL009_EVIDENCE" > "$OFFICIAL009_EVIDENCE/observe.jsonl" 2>&1 &
  observer=$!
  for attempt in {1..30}; do
    if rg -q '"joint_states"' "$OFFICIAL009_EVIDENCE/observe.jsonl"; then break; fi
    sleep 0.2
  done
  rg -q '"joint_states"' "$OFFICIAL009_EVIDENCE/observe.jsonl" || exit 1
  ros2 launch "$case_dir/safe_cylinder.launch.py" scene_config:="$case_dir/cylinder.yaml" \
    |& tee "$OFFICIAL009_EVIDENCE/task.log"
  # 05 · 核对任务执行结果，并用控制器回传关节状态与附着变换复算 FK。
  rg -q 'MTC_RESULT 1' "$OFFICIAL009_EVIDENCE/task.log" || exit 1
  sleep 1
  python3 "$case_dir/runtime_measure.py" "$case_dir/fk-model.urdf" \
    "$OFFICIAL009_EVIDENCE/observe.jsonl" | tee "$OFFICIAL009_EVIDENCE/runtime-fk.json"
)
```

06 · RViz 用于观察实际 Mock 模型，查看开爪、附着、抬升、下降、松爪、
解除附着、向上撤离和回 home。自动路径选择由程序完成，避免在 RViz 中点击
Exec 手动发送未经筛选的候选。终端 2 应出现 `SCREEN ... pass=1`、
`SELECT`、`MTC_RESULT 1`。若出现 `SCREEN no candidate passed`，保留
证据并从新场景重试。候选编号在不同运行中会变化。

07 · 查看本次 candidate_*.txt 的 REVIEW、FK 和拒绝理由。抽样最小净空应
至少 0.002 m，未测候选会标记 SKIP。runtime-fk.json 中 lift 与 retreat
的 delta 第三项均应为 0.030±0.001 m，home_ok 为 true，七次手臂及三次
夹爪 Action 成功，任务状态 4、MoveIt 值 1。RViz 观察台面情况与离散碰撞
证据一起核对。离散采样不代表连续碰撞证明。

08 · 结束时终端 2 会在任务后清理记录器。若中途停止，在终端 2 按 Ctrl+C，
随后对终端 1 按 Ctrl+C。保存独立验收证据并报告本轮结果。终端 1 的关停
日志单独记录。OFFICIAL-009-B 须等用户独立验收圆柱主线后另行开展。
