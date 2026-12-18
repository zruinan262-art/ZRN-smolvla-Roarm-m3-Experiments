#!/usr/bin/env bash
# 小型项目 A/B 类归档，实际模型二进制、媒体及凭据均不在白名单。
set -euo pipefail
archive=$(realpath -m -- "${1:?归档目标路径}")
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
[[ ! -e "$archive" && ! -e "$archive.sha256" ]]
cd "$root"
tar -czf "$archive" --exclude=__pycache__ --exclude='*.pyc' --exclude='.env*' \
    --exclude='*.safetensors' --exclude='*.pem' --exclude='*.key' --exclude='*token*secret*' \
    --exclude='*.mp4' --exclude='*.parquet' AGENTS.md learning_records vla_project/{app,config,scripts,tests,daily_logs,report} \
    vla_project/migration/{__init__.py,__main__.py,manifest.json,README.md,requirements-cu126.txt,build-constraints.txt,test_migration.py} \
    vla_project/*.md vla_project/.gitignore vla_project/models/.gitignore
(cd -- "$(dirname -- "$archive")" && sha256sum -- "$(basename -- "$archive")" > "$archive.sha256")
