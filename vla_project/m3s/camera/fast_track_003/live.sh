#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
base=/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003
mkdir -p "$base"
run=$(mktemp -d "$base/live.XXXXXX")
runner=$(wslpath -w "$PWD/../fast_track_002/run.ps1" | sed "s/'/''/g")
publisher=$(wslpath -w "$PWD/../fast_track_002/publish.py" | sed "s/'/''/g")
output=$(wslpath -w "$run" | sed "s/'/''/g")
duration=315
preview_option=
if [[ ${1:-} == --keep-open ]]; then
    duration=0
    preview_option=-KeepPreview
    shift
fi
size_option=
if [[ ${1:-} == --capture-size ]]; then
    [[ ${2:-} =~ ^[0-9]+x[0-9]+$ ]] || exit 2
    size_option="-PreviewSize '$2'"
    shift 2
fi
timeout "$duration" /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -NonInteractive -Command "& ([scriptblock]::Create([IO.File]::ReadAllText('$runner'))) -Publisher '$publisher' -OutputDir '$output' -Encoding preview $preview_option $size_option" > "$run/windows.log" 2>&1 &
producer=$!
trap 'touch "$run/stop"; wait "$producer" || true' EXIT
for ((i=0;i<300;i++)); do
    [[ -f "$run/latest-frame.jpgbox" ]] && break
    kill -0 "$producer" 2>/dev/null || { cat "$run/windows.log"; exit 1; }
    sleep .1
done
[[ -f "$run/latest-frame.jpgbox" ]] || { cat "$run/windows.log"; exit 1; }
printf 'Live transport: %s\n' "$run"
GDK_BACKEND=${GDK_BACKEND:-x11} python3 -B dashboard.py --mailbox "$run/latest-frame.jpgbox" "$@"
