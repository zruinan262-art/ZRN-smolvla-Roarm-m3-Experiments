#!/usr/bin/env bash
# M3S-SMOL-TRAIN-001 只选择本地程序和 F 盘缓存。默认不启动训练或任何服务。
set -euo pipefail
dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
vla="$(cd "$dir/../.." && pwd)"
base=/mnt/f/VLA_Resources/SmolVLA
test -w "$base" && [[ "$(findmnt -n -o TARGET -T "$base")" =~ ^/mnt/f(/VLA_Resources)?$ ]] || { echo 'F 盘不可用，禁止回退写入系统盘' >&2; exit 2; }
[[ "$(findmnt -n -o SOURCE -T "$base")" == F:* ]] || { echo "存储来源不是 F 盘" >&2; exit 2; }
project="$base/M3S-SMOL-TRAIN-001"
[[ "$(realpath "$project")" == "$project" ]] && [[ -w "$project" ]] || exit 2
cache="$project/cache"
test "$(df --output=avail -B1 "$project" | tail -1)" -gt 1073741824 || { echo '剩余空间低于 1 GiB，停止写入' >&2; exit 2; }
export PYTHONDONTWRITEBYTECODE=1 HF_HOME="$cache/huggingface" HF_HUB_CACHE="$cache/huggingface/hub"
export HF_DATASETS_CACHE="$HF_HOME/datasets" HF_XET_CACHE="$HF_HOME/xet" HF_LEROBOT_HOME="$cache/lerobot"
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export XDG_CONFIG_HOME="$cache/xdg-config" XDG_DATA_HOME="$cache/xdg-data"
export RERUN_ANALYTICS_ENABLED=false TOKENIZERS_PARALLELISM=false WANDB_MODE=disabled
export TMPDIR="$cache/tmp" XDG_CACHE_HOME="$cache/xdg" MPLCONFIGDIR="$cache/matplotlib"
export UV_CACHE_DIR="$cache/uv" PIP_CACHE_DIR="$cache/pip" TORCH_HOME="$cache/torch"
export TORCHINDUCTOR_CACHE_DIR="$cache/inductor" CUDA_CACHE_PATH="$cache/cuda" TRITON_CACHE_DIR="$cache/triton"
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=2
mkdir -p "$TMPDIR" "$XDG_CACHE_HOME"
export PYTHONPATH="$vla:$vla/smolvla/scripts"
py="$vla/smolvla/env/bin/python"
cmd="${1:-help}"
if [[ $# -gt 0 ]]; then shift; fi
if [[ "$cmd" != train && "$cmd" != resume ]]; then export CUDA_VISIBLE_DEVICES=""; fi
rid="${M3S_RUN_ID:-prep-20261217T101359Z}"
[[ "$rid" =~ ^[a-zA-Z0-9_-]{1,72}$ ]] || exit 2
if [[ -f "$project/manifests/$rid/SHA256SUMS.txt" ]]; then
    function stop_m3s_sealed_write() {
        echo "验收已封存。新输出须指定新的 M3S_RUN_ID，原件与旧结果保留。" >&2
        exit 2
    }
    case "$cmd" in
        publish|probe|coverage_report|replay|rrd_check|movie|webm|precheck) stop_m3s_sealed_write ;;
        viewer|view)
            if [[ "$#" == 0 ]]; then
                test -s "$project/reports/$rid/index.html" || exit 2
                echo "$project/reports/$rid/index.html"
                exit 0
            fi
            [[ " $* " == *" --serve "* || " $* " == *" --help "* ]] || stop_m3s_sealed_write ;;
        trace) [[ " $* " != *" --precheck "* ]] || stop_m3s_sealed_write ;;
        compare) [[ " $* " != *" --synthetic "* ]] || stop_m3s_sealed_write ;;
        monitor) [[ " $* " != *" --check "* ]] || stop_m3s_sealed_write ;;
    esac
fi
case "$cmd" in
    publish|inventory|stream_test|budget_test|plan|webm|movie|audit|intake|export|trace|viewer|test|preflight|train|resume|fixture|archive|verify|convert|compare|capture|view|coverage_report|probe|precheck|evaluate|seal)
      export PYTHONPATH="$cache/m3s-train-extra-py312:$PYTHONPATH"
      case "$cmd" in
          view) exec "$py" -B "$dir/viewer.py" "$@" ;;
          convert) exec "$py" -B "$dir/export.py" "$@" ;;
          preflight|train|resume) exec "$py" -B "$dir/finetune.py" "$cmd" "$@" ;;
          *) exec "$py" -B "$dir/$cmd.py" "$@" ;;
      esac ;;
    replay|rrd_check|rerun)
      rr=/home/robotuser/vla_envs/waveshare/bin
      test -f "$XDG_CONFIG_HOME/rerun/analytics.json" || "$rr/rerun" analytics disable
      "$py" -B -c 'import json,os,pathlib,sys; p=pathlib.Path(os.environ["XDG_CONFIG_HOME"])/"rerun/analytics.json"; x=json.loads(p.read_text()); sys.exit(0 if x["analytics_enabled"] is False and pathlib.Path(x["config_file_path"])==p else 2)' || { echo 'Rerun 匿名统计未能禁用，停止此入口' >&2; exit 2; }
      if [[ "$cmd" == rerun ]]; then
          [[ "$#" == 1 && -f "$1" && "$(realpath "$1")" == "$project"/reports/*/replay/*.rrd ]] || { echo '只允许打开本任务存档的 RRD'; exit 2; }
          exec "$rr/rerun" "$1"
      fi
      exec "$rr/python" -B "$dir/$cmd.py" "$@" ;;
    monitor) exec "$vla/toolchain/envs/training-monitor/bin/python" -B "$dir/monitor.py" "$@" ;;
    help|--help|-h) echo '离线命令：archive audit capture intake inventory fixture plan convert verify replay rerun movie webm monitor trace compare evaluate view preflight test stream_test budget_test publish seal。训练 train / resume 单独授权后方可执行。' ;;
    *) echo "未知入口 $cmd" >&2; exit 2 ;;
esac
