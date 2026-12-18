set -eu
cd /mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-016
V=/home/robotuser/roarm_ws/vla_project/smolvla
export PYTHONPATH="$V/m2_016:$PWD/../M2-012/code:$V/teach_mock:$V/offline_prep:$V/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
exec python3 -B "$@"
