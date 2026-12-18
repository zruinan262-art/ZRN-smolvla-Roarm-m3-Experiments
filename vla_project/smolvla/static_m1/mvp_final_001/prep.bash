set -eu
cd "$(dirname "$0")"
p=/mnt/f/VLA_Resources/SmolVLA
cache="$p/M3S-SMOL-TRAIN-002/cache"
export TMPDIR="$cache/tmp" XDG_CACHE_HOME="$cache/xdg" HF_HOME="$cache/huggingface" HF_LEROBOT_HOME="$cache/lerobot"
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2
export PYTHONPATH="$p/M3S-SMOL-TRAIN-001/cache/m3s-train-extra-py312:$PWD/../../..:$PWD/../../offline_prep:$PWD/../../scripts"
../../env/bin/python -B prepare_m2.py
