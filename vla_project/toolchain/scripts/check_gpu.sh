#!/usr/bin/env bash
set -u
nvidia-smi --query-gpu=name,memory.total,memory.used,utilization.gpu,temperature.gpu,driver_version --format=csv
gpu=$?
if ((gpu == 0)); then
  nvidia-smi --query-compute-apps=pid,process_name,used_gpu_memory --format=csv || true
fi
exit "$gpu"
