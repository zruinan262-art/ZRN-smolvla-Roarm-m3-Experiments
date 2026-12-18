#!/usr/bin/env bash
set -eo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/../../.."
root=/mnt/f/VLA_Resources/SmolVLA
relative=outputs/SMOL-005-RECOVERY-003
manifest=manifests/SMOL-005-RECOVERY-003.sha256
test "$(findmnt -n -o TARGET -T "$root")" = /mnt/f
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$root/cache/matplotlib"
case "${1:-}" in
    vision)
        test -w "$root/outputs"
        "$here/../env/bin/python" "$here/recovery003_vision.py" "$root/$relative"
        ;;
    safety)
        test -d "$root/$relative"
        source /opt/ros/humble/setup.bash
        export AMENT_PREFIX_PATH="$PWD/install/roarm_description:$AMENT_PREFIX_PATH"
        audit="$here/../collision_audit"
        cmake -S "$audit" -B "$audit/build"
        cmake --build "$audit/build" -j2
        description=src/roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro
        srdf=src/roarm_main/roarm_moveit/config/roarm_m3/roarm_m3.srdf
        /opt/ros/humble/bin/xacro "$description" -o "$audit/build/roarm_m3.urdf"
        "$here/../env/bin/python" "$here/recovery003_runtime.py" "$root/$relative" "$audit/build/smol_collision_audit" "$audit/build/roarm_m3.urdf" "$srdf"
        ;;
    analyze)
        "$here/../env/bin/python" "$here/recovery003_analysis.py" "$root/$relative"
        ;;
    resources)
        "$here/../env/bin/python" "$here/recovery003_resources.py" "$root/$relative"
        ;;
    seal)
        test -s "$root/$relative/runtime-safety.json"
        test -s "$root/$relative/visual-calibration.json"
        test -s "$root/$relative/public-resource-audit.json"
        cd "$root"
        (set -o noclobber; sha256sum "$relative"/* > "$manifest")
        sha256sum --quiet -c "$manifest"
        ;;
    verify)
        cd "$root"
        sha256sum -c "$manifest"
        ;;
    *) exit 2 ;;
esac
