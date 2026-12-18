#!/usr/bin/env bash
set -eo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../.."
root=/mnt/f/VLA_Resources/SmolVLA
relative=outputs/SMOL-005-RECOVERY-002
manifest=manifests/SMOL-005-RECOVERY-002.sha256
test "$(findmnt -n -o TARGET -T "$root")" = /mnt/f
if [[ "${1:-}" == verify ]]; then
    cd "$root"
    sha256sum -c "$manifest"
    exit
fi
test "${1:-}" = diagnose
test -w "$root/outputs" && test -w "$root/manifests"
test ! -e "$root/$relative"
test ! -e "$root/$manifest"
source /opt/ros/humble/setup.bash
export AMENT_PREFIX_PATH="$PWD/install/roarm_description:$AMENT_PREFIX_PATH"
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$root/cache/matplotlib"
audit="$here/../collision_audit"
cmake -S "$audit" -B "$audit/build"
cmake --build "$audit/build" -j2
description=src/roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro
srdf=src/roarm_main/roarm_moveit/config/roarm_m3/roarm_m3.srdf
/opt/ros/humble/bin/xacro "$description" -o "$audit/build/roarm_m3.urdf"
mkdir "$root/$relative"
"$audit/build/smol_collision_audit" "$audit/build/roarm_m3.urdf" "$srdf" 2>&1 |
    tee "$root/$relative/collision-audit.log"
"$here/../env/bin/python" "$here/recovery002.py" "$root/$relative"
cd "$root"
(set -o noclobber; sha256sum "$relative"/* > "$manifest")
sha256sum -c "$manifest"
