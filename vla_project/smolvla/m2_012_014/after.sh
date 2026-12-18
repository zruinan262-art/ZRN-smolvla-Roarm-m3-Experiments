set -eu
cd "$(dirname "$0")"
U=../M2-014
while ! test -f ../M2-013/finished.json; do sleep 5; done
bash run.sh code/eval14.py > "$U/eval.log" 2>&1
bash native.sh code/gallery.py
bash native.sh code/movie14.py all > "$U/render.log" 2>&1
bash native.sh code/outcome.py
