#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
encoding=${1:-raw}
[[ $encoding =~ ^(raw|jpeg|sample|soak|controls|preview)$ ]]
base=/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-002
if [[ $encoding == soak ]]; then
    base=/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003
    mkdir -p "$base"
fi
run=$(mktemp -d "$base/mjpg.XXXXXX")
runner=$(wslpath -w "$PWD/run.ps1" | sed "s/'/''/g")
output=$(wslpath -w "$run" | sed "s/'/''/g")
powershell='/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe'
if [[ $encoding == controls ]]; then
    "$powershell" -NoProfile -NonInteractive -Command "& ([scriptblock]::Create([IO.File]::ReadAllText('$runner'))) -Controls -OutputDir '$output'" > "$run/windows.log" 2>&1 || { cat "$run/windows.log"; exit 1; }
    cat "$run/controls.json"
    exit
fi
publisher=$(wslpath -w "$PWD/publish.py" | sed "s/'/''/g")
if [[ $encoding == preview ]]; then
    timeout 315 "$powershell" -NoProfile -NonInteractive -Command "& ([scriptblock]::Create([IO.File]::ReadAllText('$runner'))) -Publisher '$publisher' -OutputDir '$output' -Encoding preview" > "$run/windows.log" 2>&1 &
    producer=$!
    trap 'touch "$run/stop"; wait "$producer" || true' EXIT
    for ((i=0;i<100;i++)); do
        [[ -f "$run/latest-frame.jpgbox" ]] && break
        kill -0 "$producer" 2>/dev/null || { cat "$run/windows.log"; exit 1; }
        sleep .1
    done
    [[ -f "$run/latest-frame.jpgbox" ]] || { cat "$run/windows.log"; exit 1; }
    python3 -B vision.py --mailbox "$run/latest-frame.jpgbox"
    exit
fi
export PYTHONDONTWRITEBYTECODE=1
python3 -B receive.py "$run" "$encoding" > "$run/wsl.log" 2>&1 &
reader=$!
trap 'kill "$reader" 2>/dev/null || true' EXIT
limit=125
[[ $encoding != soak ]] || limit=680
printf "%s\n" "$run"
timeout "$limit" '/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe' -NoProfile -NonInteractive -Command "& ([scriptblock]::Create([IO.File]::ReadAllText('$runner'))) -Publisher '$publisher' -OutputDir '$output' -Encoding '$encoding'" > "$run/windows.log" 2>&1 || { cat "$run/windows.log"; exit 1; }
wait "$reader" || { cat "$run/wsl.log"; exit 1; }
printf '%s\n' "$run"
