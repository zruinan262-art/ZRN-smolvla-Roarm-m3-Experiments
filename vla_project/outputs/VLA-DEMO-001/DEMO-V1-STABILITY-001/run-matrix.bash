#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mode=${1:-matrix}
case "$mode" in
    matrix|runs|safety|smoke|continuation|newpos|swap|display|resume|tail|pair|pilot|attached-reset|stress|cold|cold-five) ;;
    *) printf 'Usage: %s [matrix|runs|safety|smoke|continuation|newpos|swap|display|resume|tail|pair|pilot|attached-reset|stress|cold|cold-five]\n' "$0" >&2; exit 2 ;;
esac
if [[ "$mode" == stress ]]; then
    (cd "$root" && sha256sum -c --quiet evidence/stress-config.sha256)
fi
control=$(mktemp -d "$root/matrix-XXXXXX")
# Launch a separate process session so terminal tool timeouts do not interrupt a matrix.
nohup setsid bash -c '
    status=0
    if [[ "$3" == cold-five ]]; then
        for number in 1 2 3 4 5; do
            attempt=0
            ROARM_MULTI_TEST=cold bash "$1/start.bash" >"$2/cold-$number.log" 2>&1 || attempt=$?
            printf "%s\t%s\n" "$number" "$attempt" >>"$2/cold-exits.tsv"
            if [[ "$attempt" -ne 0 ]]; then status=1; fi
        done
    else
        ROARM_MULTI_TEST="$3" bash "$1/start.bash" || status=$?
    fi
    printf "%s\n" "$status" > "$2/status"
    exit "$status"
' _ "$root" "$control" "$mode" </dev/null >"$control/console.log" 2>&1 &
printf '%s %s\n' "$!" "$control"
