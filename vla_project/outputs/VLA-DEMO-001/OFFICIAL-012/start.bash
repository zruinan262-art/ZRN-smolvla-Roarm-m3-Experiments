#!/usr/bin/env bash
set -eo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
mode=${1:-monitor}
case "$mode" in monitor|matrix) ;; *) exit 2 ;; esac
source /opt/ros/humble/setup.bash
source workspace/install/local_setup.bash
export ROS_DOMAIN_ID=${ROARM_VISION_DOMAIN_ID:-99}
export ROS_LOCALHOST_ONLY=1 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
[[ "$ROS_DOMAIN_ID" =~ ^[0-9]+$ ]]
: "${DISPLAY:?X11 display required}"
exec 9>"/tmp/roarm-vision-${UID}-${ROS_DOMAIN_ID}.lock"
flock -n 9
out=$(mktemp -d "$PWD/run-XXXXXX")
printf 'Evidence Directory: %s\n' "$out"
export ROS_LOG_DIR="$out/ros"
python3 graph.py > "$out/graph-before.log"
rc=0
if [[ "$mode" == matrix ]]; then
  python3 matrix.py "$out" > "$out/matrix.jsonl" 2> "$out/matrix-error.log" || rc=$?
else
  python3 -c 'from pathlib import Path; import sys; from launch_local import monitor_session; sys.exit(monitor_session(Path(sys.argv[1]),sys.argv[2]))' \
    "$out" "${2:-V01}" || rc=$?
fi
graph_status=0
python3 graph.py > "$out/graph-after.log" || graph_status=$?
printf 'session=%s\ngraph_after=%s\n' "$rc" "$graph_status" | tee "$out/exit-codes.log"
if [[ "$rc" -eq 0 ]]; then rc=$graph_status; fi
exit "$rc"
