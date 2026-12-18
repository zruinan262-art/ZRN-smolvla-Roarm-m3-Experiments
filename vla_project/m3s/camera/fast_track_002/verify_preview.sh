#!/bin/bash
# 验证实际 CAM-001 实时入口，启动后只运行数秒。
set -eu
cd -- "$(dirname -- "$0")"
GDK_BACKEND=x11 bash benchmark.sh preview &
runner=$!
viewer=
trap 'if [[ -n $viewer ]]; then kill "$viewer" 2>/dev/null || true; fi; wait "$runner" || true' EXIT
for ((i=0;i<65;i++)); do
    viewer=$(pgrep -P "$runner" -f 'python3 -B vision.py' || true)
    windows=$(xwininfo -root -tree | rg 'Vision \||HSV thresholds|Original' || true)
    if [[ -n $viewer && $(wc -l <<< "$windows") -ge 3 ]]; then
        printf '%s\n' "$windows"
        exit 0
    fi
    kill -0 "$runner" 2>/dev/null || exit 1
    sleep .4
done
exit 1
