#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mode=${1:-matrix}
case "$mode" in
    matrix|runs|safety|smoke|continuation|newpos|swap|display|resume|tail) ;;
    *) printf 'Usage: %s [matrix|runs|safety|smoke|continuation|newpos|swap|display|resume|tail]\n' "$0" >&2; exit 2 ;;
esac
control=$(mktemp -d "$root/matrix-XXXXXX")
# Launch a separate process session so terminal tool timeouts do not interrupt a matrix.
nohup setsid bash -c '
    status=0
    ROARM_MULTI_TEST="$3" bash "$1/start.bash" || status=$?
    printf "%s\n" "$status" > "$2/status"
    exit "$status"
' _ "$root" "$control" "$mode" </dev/null >"$control/console.log" 2>&1 &
printf '%s %s\n' "$!" "$control"
