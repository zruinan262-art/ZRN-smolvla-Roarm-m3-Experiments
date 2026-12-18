#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 UV_NO_CACHE=1 UV_PYTHON_DOWNLOADS=never
wheels=/mnt/f/VLA_Resources/Toolchain/downloads/wheels
python3 -m venv envs/bootstrap
envs/bootstrap/bin/python -m pip --isolated install --no-index --no-cache-dir --find-links "$wheels" uv
uv=envs/bootstrap/bin/uv
"$uv" --version
for spec in 'test-tools:pytest idna duckdb' 'data-tools:duckdb rerun-sdk==0.28.2 av' 'kinematics:pin==3.8.0' 'training-monitor:tensorboard'; do
  name=${spec%%:*}
  read -r -a packages <<< "${spec#*:}"
  "$uv" venv --python /usr/bin/python3 "envs/$name"
  "$uv" pip install --offline --no-index --find-links "$wheels" --python "envs/$name/bin/python" --dry-run "${packages[@]}"
  "$uv" pip install --offline --no-index --find-links "$wheels" --python "envs/$name/bin/python" "${packages[@]}"
  "$uv" pip check --python "envs/$name/bin/python"
  "$uv" pip freeze --python "envs/$name/bin/python" > "configs/$name.lock.txt"
done
