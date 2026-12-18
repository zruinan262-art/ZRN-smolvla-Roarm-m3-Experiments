set -eu
cd "$(dirname "$0")"
dest=/home/robotuser/roarm_ws/vla_project/smolvla/m2_012_014
mkdir -p "$dest/code" "$dest/ui"
cp code/*.py code/*.cjs "$dest/code/"
cp *.sh "$dest/"
cp ../M2-014/{index.html,theme.css,arm.js,desk.js} "$dest/ui/"
