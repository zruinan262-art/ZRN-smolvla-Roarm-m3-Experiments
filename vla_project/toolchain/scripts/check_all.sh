#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir -p "$out"
bash scripts/check_environment.sh > "$out/environment.log" 2>&1
bash scripts/run_tests.sh "$out" > "$out/tests.log" 2>&1
bash scripts/check_kinematics.sh "$out/kinematics" > "$out/kinematics.log" 2>&1
python3 -B scripts/check_mcp.py > "$out/mcp-live.json"
bash scripts/baseline.sh > "$out/baseline.txt"
cmp records/baseline-before.txt "$out/baseline.txt"
