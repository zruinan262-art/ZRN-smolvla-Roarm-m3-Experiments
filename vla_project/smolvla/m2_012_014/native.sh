set -eu
cd "$(dirname "$0")"
V=/home/robotuser/roarm_ws/vla_project/smolvla
export PYTHONPATH="$PWD/code:$V/teach_mock:$V/offline_prep:$V/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
exec python3 -B "$@"
