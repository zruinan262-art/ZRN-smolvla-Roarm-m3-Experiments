#!/usr/bin/env bash
set -o pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
printf '%s\n' 'date -Is; uname -sr; free -h; df -h /home/robotuser/roarm_ws'
date -Is
uname -sr
free -h
df -h /home/robotuser/roarm_ws
printf '%s\n' 'python3 host.py'
python3 host.py
printf 'host exit=%s\n' "$?"
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1 PYTHONDONTWRITEBYTECODE=1
for domain in 98 99 100 101; do
  export ROS_DOMAIN_ID="$domain"
  printf 'ROS_DOMAIN_ID=%s python3 probe.py\n' "$domain"
  python3 probe.py
  printf 'probe exit=%s\n' "$?"
  printf 'ROS_DOMAIN_ID=%s ros2 daemon status\n' "$domain"
  ros2 daemon status
  printf 'daemon status exit=%s\n' "$?"
done
