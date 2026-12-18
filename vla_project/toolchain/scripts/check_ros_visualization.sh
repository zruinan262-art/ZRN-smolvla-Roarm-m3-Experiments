#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir -p "$out"
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=219 ROS_LOCALHOST_ONLY=1 PYTHONDONTWRITEBYTECODE=1 ROS_LOG_DIR="$out/ros-logs"
port=18759
pub=
bridge=
cleanup() {
  for pid in "$bridge" "$pub"; do
    if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then kill -TERM -- "-$pid" 2>/dev/null || true; fi
  done
  for pid in "$bridge" "$pub"; do if [[ -n "$pid" ]]; then wait "$pid" 2>/dev/null || true; fi; done
}
trap cleanup EXIT
setsid python3 -B scripts/ros_fixture.py publish > "$out/ros-publisher.log" 2>&1 &
pub=$!
setsid envs/native/bridge/pj_bridge.AppImage --appimage-extract-and-run \
  --ros-args -p port:=$port -p 'topic_whitelist:=["/sw_ext_setup_001/synthetic_joint_state"]' \
  > "$out/ros-bridge.log" 2>&1 &
bridge=$!
for _ in {1..25}; do
  if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then break; fi
  if ! kill -0 "$bridge" 2>/dev/null; then exit 1; fi
  sleep 0.2
done
node scripts/plot_bridge_client.mjs "$port" "$out/ros-wire.json"
python3 -B scripts/ros_fixture.py validate "$out/ros-wire.json" "$out/ros-bridge.json"
