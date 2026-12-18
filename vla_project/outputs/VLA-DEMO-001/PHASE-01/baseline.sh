#!/usr/bin/env bash
# Read-only inventory. The caller may redirect stdout into the project archive.
set -u
export LC_ALL=C GIT_OPTIONAL_LOCKS=0 PYTHONDONTWRITEBYTECODE=1
root="$HOME/roarm_ws"
sim="$HOME/gazebo_learning/roarm_m3_sim"
project="$root/vla_project"
run() {
  printf '\n$'; printf ' %q' "$@"; printf '\n'
  "$@" 2>&1
  printf 'Exit Code: %s\n' "$?"
}
repos() {
  for repo in "$root" "$HOME/lerobot_waveshare" "$HOME/lerobot_v033" "$sim"; do
    run git -C "$repo" rev-parse --show-toplevel
    [[ -d "$repo/.git" || -f "$repo/.git" ]] || continue
    run git -C "$repo" branch --show-current
    run git -C "$repo" rev-parse HEAD
    run git -C "$repo" status --short --untracked-files=normal
    run git -C "$repo" diff --name-status HEAD --
    run git -C "$repo" diff --exit-code --quiet HEAD -- src
  done
}
if [[ ${1:-} == git ]]; then repos; exit; fi
run date -Is
run cat /etc/os-release
run uname -srmo
run lscpu
run free -h
run swapon --show
run df -hT "$root" "$sim" "$HOME/vla_envs"
run dpkg-query -W '-f=${db:Status-Abbrev} ${Package} ${Version}\n' 'ros-humble-*' 'gazebo*' 'ffmpeg' 'obs-studio'
run bash -c 'ls /opt/ros/humble/share/ament_index/resource_index/packages | sort'
run bash -c 'ls "$HOME/roarm_ws/install/share/ament_index/resource_index/packages" 2>/dev/null || find "$HOME/roarm_ws/install" -path "*/resource_index/packages/*" -type f -printf "%f\n" | sort -u'
run bash -c 'command -v gazebo gzserver gzclient rviz2 obs obs-studio'
for python in /usr/bin/python3 "$HOME/vla_envs/waveshare/bin/python" "$HOME/vla_envs/smolvla/bin/python"; do
  run "$python" -B -V
  run "$python" -B -c 'import importlib.metadata as m, importlib.util as u; keys={"opencv-python","opencv-python-headless","lerobot","torch","torchvision","av","numpy","imageio-ffmpeg"}; print(sorted((d.metadata["Name"],d.version) for d in m.distributions() if d.metadata["Name"].lower() in keys)); print({k:(s.origin if (s:=u.find_spec(k)) else None) for k in ("cv2","lerobot","rclpy")})'
  run "$python" -B -c 'import cv2; print(cv2.__version__, cv2.__file__)'
done
for ff in /usr/bin/ffmpeg "$HOME/vla_envs/waveshare/bin/ffmpeg" "$HOME/vla_tools/ffmpeg_btbn/bin/ffmpeg"; do
  run bash -o pipefail -c '"$1" -version | sed -n "1p"' _ "$ff"
  run bash -o pipefail -c '"$1" -hide_banner -encoders | rg "libsvtav1|libaom-av1"' _ "$ff"
done
run bash -c 'ps -eo pid,ppid,comm | awk '"'"'$3 ~ /gazebo|gzserver|gzclient|rviz|ros2|move_group|controller|roarm|policy_server|obs/ && $3 !~ /awk/ {print; n++} END {print "matches=" n+0}'"'"''
run bash -c 'for p in /proc/[0-9]*/cmdline; do [[ -r $p ]] || continue; while IFS= read -r -d "" arg; do case "$arg" in */gzserver|*/gzclient|*/rviz2|*/move_group|*/ros2|*/controller_manager|*/roarm_driver|scripts.policy_server|scripts.route_c_gazebo|*/capture_sim.py|*/sim009.py) printf "%s %s\n" "${p%/cmdline}" "${arg##*/}"; break;; esac; done < "$p" 2>/dev/null; done; true'
repos
run rg --files "$root/src/roarm_main" "$sim/config" "$sim/urdf" "$sim/launch" "$sim/scripts" "$sim/worlds" "$project/app" "$project/scripts"
run rg -n 'GripperCommand|FollowJointTrajectory|attachObject|GenerateGraspPose|ComputeIK|lift object|detachObject' "$root/src/roarm_main/roarm_moveit_mtc_demo/src/pick_place_task.cpp" "$root/src/roarm_main/roarm_moveit/config/roarm_m3/moveit_controllers.yaml" "$sim/config/moveit_controllers.yaml" "$sim/scripts/sim_action.py"
run rg -n 'camera|image_raw|320|240|15' "$sim/worlds" "$sim/scripts/capture_sim.py"
run rg -n -i 'camera|摄像头' "$root/src/roarm_main/roarm_description/urdf/roarm_m3" "$root/src/roarm_main/roarm_moveit/config/roarm_m3"
