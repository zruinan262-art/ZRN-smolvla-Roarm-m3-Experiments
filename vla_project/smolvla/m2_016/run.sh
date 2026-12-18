set -eu
cd /mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-016
V=/home/robotuser/roarm_ws/vla_project/smolvla
P=/mnt/f/VLA_Resources/SmolVLA
export TMPDIR=$PWD/cache XDG_CACHE_HOME=$PWD/cache HF_HOME=$PWD/cache/hf HF_LEROBOT_HOME=$PWD/cache/lerobot MPLCONFIGDIR=$PWD/cache/mpl TORCH_HOME=$PWD/cache/torch TRITON_CACHE_DIR=$PWD/cache/triton
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 OMP_NUM_THREADS=5 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false PYTHONNOUSERSITE=1
export PYTHONPATH="$V/m2_016:$PWD/../M2-012/code:$V/m2_002:$V/..:$V/offline_prep:$V/scripts:$P/M3S-SMOL-TRAIN-001/cache/m3s-train-extra-py312:$V/env/lib/python3.12/site-packages"
export CUDA_VISIBLE_DEVICES="" CPU=1 HF_DATASETS_DISABLE_PROGRESS_BARS=1
exec ../M2-008/env/bin/python -u -B "$@"
