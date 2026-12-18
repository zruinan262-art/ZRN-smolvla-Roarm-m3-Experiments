#!/usr/bin/env bash
# 固定提交构建。先保留完整 resolver 报告，明确 --apply 后才安装主依赖。
set -euo pipefail
mode=${1:?usage: bash scripts/install_runtime.sh local|cloud PYTHON SOURCE WORK_DIR [--apply]}
py=${2:?Python venv required}
source_dir=${3:?fixed Waveshare checkout required}
work=${4:?new absolute working directory required}
apply=${5:-}
locked=${6:-}
build_lock=${7:-}
revision=39be85cdae8652aff83336e45f18e65693721f92
case "$mode" in local) backend=cpu;; cloud) backend=cu126;; *) exit 2;; esac
[[ "$work" = /* && ( -z "$apply" || "$apply" = --apply ) ]]
[[ "$(git -C "$source_dir" rev-parse HEAD)" = "$revision" ]]
"$py" -I -c 'import sys; assert sys.version_info[:2] == (3,10) and sys.prefix != sys.base_prefix'
if [[ "$mode" = local ]]; then
    "$py" -I -c 'import sys; from pathlib import Path; assert Path(sys.prefix).resolve() == (Path.home()/"vla_envs/waveshare").resolve()'
    extras=roarm,pi0
else
    "$py" -I -c 'import sys; from pathlib import Path; assert Path(sys.prefix).resolve() not in {(Path.home()/"vla_envs"/n).resolve() for n in ("waveshare","smolvla")}'
    extras=pi0
fi
if [[ -n "$locked" ]]; then
    [[ "$mode" = cloud && "$apply" = --apply && -f "$locked" && -f "$build_lock" ]]
fi
mkdir "$work"
mkdir "$work/source"
git -C "$source_dir" archive "$revision" | tar -x -C "$work/source"
if [[ -n "$locked" ]]; then
    # 从已验收的版本快照恢复。LeRobot 本身始终从上方固定 Git tree 构建。
    awk '!/^lerobot==/' "$locked" > "$work/locked-dependencies.txt"
    "$py" -I -m pip --isolated install --index-url https://pypi.org/simple \
        --extra-index-url "https://download.pytorch.org/whl/$backend" \
        -r "$work/locked-dependencies.txt" --report "$work/installed.json"
    "$py" -I -m pip --isolated install --no-deps --index-url https://pypi.org/simple \
        --build-constraint "$build_lock" "$work/source"
    "$py" -I -m pip check
    "$py" -I -m pip list --format=freeze > "$work/installed-versions.txt"
    exit 0
fi
# 用临时 pip 引导环境解析，保留目标环境的旧 pip 直到显式确认安装。
"$py" -I -m venv "$work/resolver"
resolver="$work/resolver/bin/python"
"$resolver" -I -m pip install --disable-pip-version-check --only-binary=:all: 'pip==25.3'
requirements=("$work/source[$extras]" "torch==2.7.1+$backend" "torchvision==0.22.1+$backend"
              'transformers==4.48.1' 'safetensors>=0.4.3' 'pytest==9.2.0')
index="https://download.pytorch.org/whl/$backend"
"$resolver" -I -m pip install --dry-run --ignore-installed --report "$work/resolution.json" \
    --extra-index-url "$index" "${requirements[@]}"
[[ "$apply" = --apply ]] || exit 0
# 对同一次解析锁住所有包版本，使用共享 pip 缓存减少下载。
"$resolver" -I - "$work/resolution.json" > "$work/resolved-constraints.txt" <<'PY'
import json
import sys
with open(sys.argv[1], encoding="utf-8") as file:
    packages = json.load(file)["install"]
for package in packages:
    meta = package["metadata"]
    print(f"{meta['name']}=={meta['version']}")
PY
"$py" -I -m pip install --only-binary=:all: 'pip==25.3'
"$py" -I -m pip install --report "$work/installed.json" -c "$work/resolved-constraints.txt" \
    --extra-index-url "$index" "${requirements[@]}"
"$py" -I -m pip check
"$py" -I -m pip list --format=freeze > "$work/installed-versions.txt"
