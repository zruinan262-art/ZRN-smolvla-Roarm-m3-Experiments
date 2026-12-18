set -eu
C=$(dirname "$(realpath "$0")")
while ! test -f finished.json;do sleep 8;done
bash "$C/run.sh" "$C/predict16.py" >>logs/predict.log 2>&1
bash "$C/native.sh" "$C/geometry16.py" bullet0{2..6} >>logs/geometry.log
bash "$C/native.sh" "$C/score16.py"
bash "$C/native.sh" "$C/movies16.py" all
