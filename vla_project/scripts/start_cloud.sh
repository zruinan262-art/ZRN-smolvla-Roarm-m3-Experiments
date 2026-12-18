#!/usr/bin/env bash
# 当前阶段固定回环绑定。继承配置中的端口；外部接入需单独验收。
set -euo pipefail
py=${1:?absolute CUDA venv python required}
cfg=${2:?absolute cloud config required}
root=${VLA_CLOUD_ROOT:?absolute runtime storage directory required}
[[ "$py" = /* && "$cfg" = /* && "$root" = /* ]]
cd "$(dirname -- "${BASH_SOURCE[0]}")/.."
export HF_HOME="$root/cache/huggingface"
export HF_HUB_CACHE="$HF_HOME/hub"
exec bash scripts/with_ffmpeg.sh cloud env -u PYTHONPATH -u PYTHONHOME \
    "$py" -B -m scripts.policy_server --mode pi0 --config "$cfg"
