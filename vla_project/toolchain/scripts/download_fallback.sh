#!/usr/bin/env bash
set -eu
root=/mnt/f/VLA_Resources/Toolchain
export TMPDIR="$root/cache" PIP_CONFIG_FILE=/dev/null
python3 -m pip --isolated --disable-pip-version-check download --no-cache-dir --index-url https://pypi.org/simple --only-binary=:all: --no-deps --dest "$root/downloads/wheels" 'cmeel-urdfdom>=4,<5' 'cmeel-tinyxml2>=10,<11' &
deps=$!
cd "$root/installers"
download() {
  local name=$1 url=$2 digest=$3
  curl -fLsS --max-time 160 -o "$name.partial" "$url"
  printf '%s  %s\n' "$digest" "$name.partial" | sha256sum --strict -c
  mv "$name.partial" "$name"
}
download PlotJuggler-3.17.2-x86_64.AppImage https://github.com/PlotJuggler/PlotJuggler/releases/download/3.17.2/PlotJuggler-3.17.2-x86_64.AppImage 6d427ca15f2d937699587eec668d1583e2468bc27bab8aaaee81276ad85941df &
pj=$!
download pj_bridge_ros2-humble-x86_64.AppImage https://github.com/PlotJuggler/plotjuggler_bridge/releases/download/1.0.0/pj_bridge_ros2-humble-x86_64.AppImage 6c21c69dc34ed10b0a27fa547ee697f34adbc3b8570429e8ff3bcdc13f3d96a7 &
bridge=$!
result=0
for child in "$deps" "$pj" "$bridge"; do wait "$child" || result=1; done
exit "$result"
