#!/usr/bin/env bash
# 单次采样，可由 watch 定时调用。所有用量以 MiB 为单位。
set -euo pipefail
exec nvidia-smi --query-gpu=index,name,driver_version,memory.total,memory.used,memory.free,utilization.gpu \
    --format=csv,noheader,nounits
