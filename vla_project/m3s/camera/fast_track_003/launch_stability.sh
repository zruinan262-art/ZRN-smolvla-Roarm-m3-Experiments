#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
folder=$(realpath -- "$1")
case "$folder" in
    /mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/mjpg.*) ;;
    *) exit 2 ;;
esac
setsid bash -c 'python3 -B stability.py "$1"; status=$?; printf "%s\n" "$status" > "$1/vision-exit-code"; exit "$status"'     stability "$folder" </dev/null >"$folder/vision-stability.log" 2>&1 &
