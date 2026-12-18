#!/usr/bin/env bash
# 仅复用 M3S-PHONE-002 留存的本地无头浏览器。全部新缓存、截图和日志写到本项目 F 盘。
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
proj=/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001
test -w "$proj" && [[ "$(findmnt -n -o SOURCE -T "$proj")" == F:* ]] || exit 2
root="$proj/reports/${M3S_RUN_ID:-prep-20261217T101359Z}"
[[ "${M3S_RUN_ID:-prep-20261217T101359Z}" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
mkdir -p "$root"
if [[ -f "$proj/cache/fonts.conf" ]]; then export FONTCONFIG_FILE="$proj/cache/fonts.conf"; fi
export TMPDIR="$proj/cache/tmp" XDG_CACHE_HOME="$proj/cache/xdg" XDG_CONFIG_HOME="$proj/cache/xdg-config"
export NODE_PATH="${NODE_PATH:-/tmp/m3s-phone-002-test/node_modules}"
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-/tmp/m3s-phone-002-test/browsers}"
if [[ "${1:-}" == capture || "${1:-}" == review ]]; then
    test ! -e "$root/capture-test.log" || { echo '为记录台测试指定新的 M3S_RUN_ID' >&2; exit 2; }
    flags=()
    if [[ "$1" == review ]]; then flags+=(--review-fixture); fi
    bash "$here/run.sh" capture --synthetic "$proj/raw/SYNTHETIC_TEST/check20-v1/test-check20-v1-0" --port 0 "${flags[@]}" > "$root/capture-test.log" 2>&1 &
    pid=$!
    function close_demo_recorder() {
        kill -TERM "$pid" 2>/dev/null || true
        wait "$pid" || true
    }
    trap close_demo_recorder EXIT
    for n in {1..150}; do
        if test -s "$root/capture-test.log" && grep -q '^http://127.0.0.1:' "$root/capture-test.log"; then break; fi
        kill -0 "$pid" || { cat "$root/capture-test.log"; exit 1; }
        sleep 0.1
    done
    url="$(awk '/^http:/{print $1;exit}' "$root/capture-test.log")"
    test -n "$url"
    node "$here/ui_capture_test.cjs" "$url" "$root" "$1"
else
    dest="$root"
    if [[ -e "$root/viewer-ui.json" || -e "$proj/manifests/$(basename "$root")/SHA256SUMS.txt" ]]; then
        dest="$(mktemp -d "$proj/reports/ui-XXXXXXXXXX")"
    fi
    echo "$dest"
    node "$here/ui_test.cjs" "$root" "$dest"
fi
