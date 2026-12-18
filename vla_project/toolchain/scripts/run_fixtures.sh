#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 DO_NOT_TRACK=1
out=/mnt/f/VLA_Resources/Toolchain/outputs/SW-EXT-SETUP-001
dataset=/mnt/f/VLA_Resources/SmolVLA/datasets/roarm_m3_candy_pick_place/b0f360f313dec836d91c4cdc6e825f6b14c29891
for name in duckdb rerun pinocchio tensorboard gpu; do mkdir -p "$out/$name"; done
run() {
  local label=$1
  shift
  "$@" > "$out/$label/run.log" 2>&1
  local status=$?
  printf '%s\t%s\n' "$label" "$status" > "$out/$label/exit.tsv"
}
run duckdb envs/data-tools/bin/python -B scripts/query_dataset.py "$dataset/data/chunk-000/file-000.parquet" "$out/duckdb" &
p1=$!
run rerun envs/data-tools/bin/python -B scripts/visualize_dataset.py "$dataset" 0 "$out/rerun" &
p2=$!
run tensorboard envs/training-monitor/bin/python -B scripts/check_tensorboard.py "$out/tensorboard" &
p3=$!
run pinocchio bash scripts/check_kinematics.sh "$out/pinocchio" &
p4=$!
{
  bash scripts/check_gpu.sh > "$out/gpu/nvidia-smi.log" 2>&1
  printf 'nvidia-smi\t%s\n' "$?" > "$out/gpu/exit.tsv"
  envs/native/nvtop/nvtop.AppImage --appimage-extract-and-run --snapshot > "$out/gpu/nvtop.log" 2>&1
  printf 'nvtop\t%s\n' "$?" >> "$out/gpu/exit.tsv"
} &
p5=$!
for child in "$p1" "$p2" "$p3" "$p4" "$p5"; do wait "$child"; done
