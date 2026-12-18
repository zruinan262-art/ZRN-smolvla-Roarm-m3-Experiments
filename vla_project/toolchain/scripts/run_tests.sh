#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(realpath "$1")
mkdir -p "$out"
unset PYTHONPATH
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1
python3 -I -B - <<'PY'
import ast
from pathlib import Path
for directory in (Path("scripts"),Path("tests")):
    for path in sorted(directory.glob("*.py")):
        ast.parse(path.read_text(),filename=str(path))
        print(path)
PY
for script in scripts/*.sh; do bash -n "$script"; done
node --check scripts/plot_bridge_client.mjs
envs/test-tools/bin/python -I -B -m pytest -p no:cacheprovider -q --junitxml="$out/pytest.xml"
set +e
envs/test-tools/bin/python -I -B -m pytest -p no:cacheprovider -q --runxfail -k expected_failure \
  --junitxml="$out/pytest-failure-probe.xml" > "$out/pytest-failure-probe.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$out/pytest-failure-probe.exit"
test "$status" -eq 1
