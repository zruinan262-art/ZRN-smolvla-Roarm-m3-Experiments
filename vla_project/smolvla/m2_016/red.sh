set -eu
C=$(dirname "$(realpath "$0")")
while ! test -f simulation/bullet01.json;do sleep 6;done
bash "$C/native.sh" "$C/geometry16.py" reference01 bullet01 >>logs/geometry-red.log
bash "$C/native.sh" "$C/movies16.py" red
