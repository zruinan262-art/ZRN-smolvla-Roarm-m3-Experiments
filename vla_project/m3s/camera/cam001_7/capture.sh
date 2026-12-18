#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
root=/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.7
size=1280x720
if [[ ${1:-} == --1080p ]]; then
    size=1920x1080
    root="$root/1080p"
    shift
    mkdir -p "$root"
fi
if [[ ${1:-} =~ ^capture\.[a-zA-Z0-9]{6}$ ]] && [[ -d "$root/$1/transport" ]]; then
    previous="$root/$1/transport"
    touch "$previous/stop"
    for ((attempt=0; attempt<40; attempt++)); do
        [[ -s "$previous/preview.result.json" ]] && break
        sleep .25
    done
    [[ -s "$previous/preview.result.json" ]] || exit 1
fi
session=$(mktemp -d "$root/capture.XXXXXX")
producer_dir="$session/transport"
mkdir -- "$producer_dir"
runner=$(wslpath -w "$PWD/../fast_track_002/run.ps1" | sed "s/'/''/g")
publisher=$(wslpath -w "$PWD/../fast_track_002/publish.py" | sed "s/'/''/g")
output=$(wslpath -w "$producer_dir" | sed "s/'/''/g")
timeout 315 /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -NonInteractive -Command "& ([scriptblock]::Create([IO.File]::ReadAllText('$runner'))) -Publisher '$publisher' -OutputDir '$output' -Encoding preview -PreviewSize '$size'" > "$producer_dir/windows.log" 2>&1 &
producer=$!
trap 'touch "$producer_dir/stop"; wait "$producer" || true' EXIT
printf 'Capture session: %s\n' "$session"
GDK_BACKEND=${GDK_BACKEND:-x11} python3 -B capture.py "$session" --size "$size" > "$session/capture.log" 2>&1 &
viewer=$!
trap 'kill "$viewer" 2>/dev/null || true; exit 130' INT TERM
while kill -0 "$viewer" 2>/dev/null; do
    if ! kill -0 "$producer" 2>/dev/null; then
        if test -s "$producer_dir/preview.result.json" && wait "$producer"; then
            kill -TERM "$viewer" 2>/dev/null || true
            wait "$viewer" || true
            break
        fi
        kill "$viewer" 2>/dev/null || true
        wait "$viewer" || true
        cat "$producer_dir/windows.log"
        exit 1
    fi
    sleep .25
done
wait "$viewer" || test -s "$session/capture-summary.json"
touch "$producer_dir/stop"
wait "$producer"
python3 -B fit.py "$session" "$session/results" --size "$size" 2>&1 | tee "$session/fit.log"
