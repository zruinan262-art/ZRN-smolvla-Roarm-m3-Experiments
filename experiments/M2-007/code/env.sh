set -eu
cd "$(dirname "$0")/.."
V=/home/robotuser/roarm_ws/vla_project/smolvla
p=/mnt/f/VLA_Resources/SmolVLA
export TMPDIR="$PWD/cache" XDG_CACHE_HOME="$PWD/cache" HF_HOME="$PWD/cache/hf" HF_LEROBOT_HOME="$PWD/cache/lerobot"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2
export PYTHONPATH="$p/M3S-SMOL-TRAIN-001/cache/m3s-train-extra-py312:$V/..:$V/offline_prep:$V/scripts"
exec "$V/env/bin/python" -u -B "code/$1"
