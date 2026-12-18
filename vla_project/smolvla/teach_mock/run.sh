#!/usr/bin/env bash
# 002 唯一入口。只读复用旧依赖，工作目录和所有产物都限制在 F 盘。
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../.." && pwd)"
proj=/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002
old=/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001
id="${M3S_MOCK_RUN:-mock-20261217T113539Z}"
[[ "$id" =~ ^[a-zA-Z0-9_-]{1,56}$ ]] || exit 2
[[ "$(findmnt -n -o SOURCE -T "$proj")" == F:* && -w "$proj" && "$(realpath "$proj")" == "$proj" ]] ||
  { echo 'F 盘未就绪，已停止。' >&2; exit 2; }
[[ "$(df --output=avail -B1 "$proj"|tail -1)" -gt 2147483648 ]] || { echo 'F 盘余量不足' >&2;exit 2; }
cache="$proj/cache"
man="$proj/manifests/$id"
report="$proj/reports/$id"
for sub in "$cache" "$cache/tmp" "$man" "$report" "$proj/raw" "$proj/datasets" "$proj/derived"; do
  [[ "$(realpath -m "$sub")" == "$sub" ]] || exit 2
done
export TMPDIR="$cache/tmp" XDG_CACHE_HOME="$cache/xdg" XDG_CONFIG_HOME="$cache/xdg-config" XDG_DATA_HOME="$cache/xdg-data"
export ROS_LOG_DIR="$cache/ros" ROS_LOCALHOST_ONLY=1
export HF_HOME="$cache/huggingface" HF_HUB_CACHE="$cache/huggingface/hub" HF_DATASETS_CACHE="$cache/huggingface/datasets"
export HF_LEROBOT_HOME="$cache/lerobot" HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export PYTHONDONTWRITEBYTECODE=1 TORCH_HOME="$cache/torch" MPLCONFIGDIR="$cache/mpl" CUDA_VISIBLE_DEVICES=""
export TOKENIZERS_PARALLELISM=false WANDB_MODE=disabled RERUN_ANALYTICS_ENABLED=false M3S_MOCK_RUN="$id"
export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=3
export PYTHONPATH="$old/cache/m3s-train-extra-py312:$here:$root:$root/smolvla/offline_prep:$root/smolvla/scripts"
mkdir -p "$cache/tmp" "$cache/xdg" "$cache/xdg-config" "$man" "$report"
cd "$root"
py="$root/smolvla/env/bin/python"
rr=/home/robotuser/vla_envs/waveshare/bin
cmd="${1:-help}"
if [[ $# -gt 0 ]];then shift;fi
if test -f "$man/SHA256SUMS.txt"; then
  case "$cmd" in
    help|--help|serve|verify|seal|open|rerun|rerun_control|rerun_shadow|setup|status|recover) ;;
    *) echo "该批次已封存，复测请指定新 M3S_MOCK_RUN" >&2;exit 2;;
  esac
fi
case "$cmd" in
  setup)
    # 已有检查器优先。只在临时构建消失时按原工程构建，不启动 ROS 节点。
    if [[ ! -x /tmp/m3s-offline-scene-build/scene_check || "$root/m3s/offline/scene_check.cpp" -nt /tmp/m3s-offline-scene-build/scene_check ]]; then
      M3S_SCENE_BUILD_DIR="$cache/moveit-build" bash "$root/m3s/offline/run_scene_check.sh" > "$cache/moveit-selftest.log"
    fi
    if ! test -s "$man/roarm_m3.urdf";then
      (
       set +u
       source /opt/ros/humble/setup.bash
       export AMENT_PREFIX_PATH="$root/../install/roarm_description:$AMENT_PREFIX_PATH"
       xacro "$root/../src/roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro" -o "$man/roarm_m3.urdf"
      )
    fi
    if [[ ! -f "$cache/raster.so" || "$here/raster.cpp" -nt "$cache/raster.so" ]];then
      g++ -O3 -fPIC -std=c++17 -Wall -Wextra -shared "$here/raster.cpp" -o "$cache/raster.so.tmp"
      mv "$cache/raster.so.tmp" "$cache/raster.so"
    fi
    ;;
  preview|protocol_audit|sampling|course|test_offline|package|seal|sdk_bench|serial_audit|serial_capture|drag_demo|shadow|shadow_dataset|gravity|followup_test)
    exec "$py" -B "$here/$cmd.py" "$@" ;;
  status) exec "$py" -B "$here/seal.py" status ;;
  recover|serve) exec "$py" -B "$here/station.py" "$cmd" "$@" ;;
  convert|verify) exec "$py" -B "$here/dataset_bridge.py" "$cmd" "$@" ;;
  rrd|rrd_read|drag_rrd|shadow_rrd|rerun|rerun_control|rerun_shadow)
    test -f "$XDG_CONFIG_HOME/rerun/analytics.json" || "$rr/rerun" analytics disable
    "$py" -B -c 'import os,pathlib,json,sys;p=pathlib.Path(os.environ["XDG_CONFIG_HOME"])/"rerun/analytics.json";x=json.loads(p.read_text());sys.exit(0 if x["analytics_enabled"] is False and pathlib.Path(x["config_file_path"])==p else 2)'
    if [[ "$cmd" == rerun || "$cmd" == rerun_control || "$cmd" == rerun_shadow ]]; then
      source_rrd=drag
      if [[ "$cmd" == rerun_shadow ]]; then source_rrd=shadow; fi
      if [[ "$cmd" == rerun_control ]]; then source_rrd=demo; fi
      test -s "$report/replay/$source_rrd.rrd" && exec "$rr/rerun" "$report/replay/$source_rrd.rrd"
      exit 2
    fi
    export PYTHONPATH="$here:$root:$root/smolvla/offline_prep"
    if [[ "$cmd" == drag_rrd ]]; then exec "$rr/python" -B "$here/drag_rrd.py"; fi
    exec "$rr/python" -B "$here/recording.py" "$cmd" "$@" ;;
  ui_test)
    export NODE_PATH="${NODE_PATH:-/tmp/m3s-phone-002-test/node_modules}"
    export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-/tmp/m3s-phone-002-test/browsers}"
    if [[ -f "$old/cache/fonts.conf" ]];then
      sed "s|$old/cache/font-cache|$cache/font-cache|g" "$old/cache/fonts.conf" > "$cache/fonts.conf"
      export FONTCONFIG_FILE="$cache/fonts.conf"
    fi
    exec node "$here/ui_test.cjs" "$report" "$here" "$@" ;;
  open) test -s "$report/index.html" && echo "$report/index.html" ;;
  help|--help) echo "M3S-SMOL-TRAIN-002 · SYNTHETIC_TEST · setup protocol_audit sampling course preview convert verify rrd rrd_read sdk_bench serial_audit serial_capture drag_demo gravity drag_rrd shadow shadow_dataset shadow_rrd test_offline followup_test package serve recover ui_test open rerun rerun_control rerun_shadow status seal" ;;
  *) echo "入口未开放，002 只有本地模拟" >&2; exit 2;;
esac
