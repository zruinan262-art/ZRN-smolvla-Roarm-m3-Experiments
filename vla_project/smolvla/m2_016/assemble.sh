set -eu
C=$(dirname "$(realpath "$0")")
native(){ bash "$C/native.sh" "$C/$1.py" "${@:2}"; }
waitfor(){ until test -s "$1";do if [ "$(date +%s)" -ge 1797610300 ];then exit 1;fi;sleep 5;done; }
for k in bullet0{1..6} reference01;do
 waitfor simulation/$k.json
 native geometry16 "$k"
done
waitfor simulation/challenge/progress.json
native score16
native page16
waitfor simulation/challenge/closed.json
date -u
native showgoal >logs/films.log 2>&1
date -u
