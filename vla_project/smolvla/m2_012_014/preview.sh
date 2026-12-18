set -eu
cd "$(dirname "$0")"
while ! test -f ../M2-013/checkpoints/step-0100/info.json; do sleep 4; done
MALLOC_ARENA_MAX=2 nice -n 12 bash run.sh code/preview.py >../M2-014/preview.log 2>&1
bash native.sh code/gallery.py preview
