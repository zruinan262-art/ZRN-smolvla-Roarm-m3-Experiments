#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
base=/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003
mkdir -p "$base"
job=$(mktemp -d "$base/soak-job.XXXXXX")
setsid bash -c 'bash "$1" soak; result=$?; printf "%s\n" "$result" > "$2/exit-code"; exit "$result"'     soak "$PWD/benchmark.sh" "$job" </dev/null >"$job/launcher.log" 2>&1 &
printf '%s\n' "$job"
