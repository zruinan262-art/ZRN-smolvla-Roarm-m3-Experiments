#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
export XDG_CONFIG_HOME="$out/qt-profile" DO_NOT_TRACK=1
pid=
cleanup() { if [[ -n "$pid" ]]; then kill -TERM -- "-$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi; }
trap cleanup EXIT
for dataset in synthetic-six demonstration-000; do
  title="SW-EXT-SETUP-001 $dataset"
  setsid envs/native/plotjuggler/PlotJuggler.AppImage --appimage-extract-and-run --nosplash \
    --disable_opengl --window_title "$title" --layout "$out/$dataset.xml" > "$out/$dataset.log" 2>&1 &
  pid=$!
  envs/data-tools/bin/python -I -B scripts/capture_plot.py "$title" "$out/$dataset.png" \
    > "$out/$dataset-window.log"
  cleanup
  pid=
done
