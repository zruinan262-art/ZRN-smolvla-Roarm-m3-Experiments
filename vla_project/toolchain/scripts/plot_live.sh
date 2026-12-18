#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir -p "$out/live-profile/PlotJuggler"
export XDG_CONFIG_HOME="$out/live-profile"
cat > "$XDG_CONFIG_HOME/PlotJuggler/io.plotjuggler.PlotJuggler.ini" <<'CONFIG'
[WebsocketClient]
url=ws://127.0.0.1:18760
use_timestamp=true
CONFIG
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=219 ROS_LOCALHOST_ONLY=1 PYTHONDONTWRITEBYTECODE=1 ROS_LOG_DIR="$out/ros-logs"
children=()
cleanup() {
  for p in "${children[@]}"; do kill -TERM -- "-$p" 2>/dev/null || true; done
  for p in "${children[@]}"; do wait "$p" 2>/dev/null || true; done
}
trap cleanup EXIT
setsid python3 -B scripts/ros_fixture.py publish 90 > "$out/live-publisher.log" 2>&1 &
children+=("$!")
setsid envs/native/bridge/pj_bridge.AppImage --appimage-extract-and-run --ros-args -p port:=18760 \
  -p 'topic_whitelist:=["/sw_ext_setup_001/synthetic_joint_state"]' > "$out/live-bridge.log" 2>&1 &
children+=("$!")
setsid envs/native/plotjuggler/PlotJuggler.AppImage --appimage-extract-and-run --nosplash \
  --disable_opengl --window_title 'SW-EXT-SETUP-001 Live' --enabled_plugins 'libDataStreamPlotJugglerBridge;libParserROS2' --start_streamer 'PlotJuggler Bridge' \
  > "$out/live-ui.log" 2>&1 &
children+=("$!")
sleep 60
