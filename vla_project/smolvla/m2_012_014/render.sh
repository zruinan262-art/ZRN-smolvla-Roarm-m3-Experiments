set -eu
cd "$(dirname "$0")"
until test -f ../M2-014/movie-0.npz && test "$(find ../M2-014 -name 'movie-*.npz' |wc -l)" -eq 2; do sleep 8; done
sleep 2
nice -n 10 bash native.sh code/movie14.py all > ../M2-014/early.log 2>&1
