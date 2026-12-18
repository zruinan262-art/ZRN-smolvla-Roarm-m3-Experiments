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
