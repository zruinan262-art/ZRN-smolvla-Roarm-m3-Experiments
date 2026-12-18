#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
uname -r
cat /etc/os-release
for tool in python3 codex node npm git docker; do
  if command -v "$tool" >/dev/null; then command -v "$tool"; "$tool" --version; else printf '%s: unavailable\n' "$tool"; fi
done
lscpu | awk '/^Model name:|^CPU\(s\):/'
free -h
df -h / /mnt/c /mnt/f
dpkg-query -W ros-humble-ros-base ros-humble-moveit ros-humble-moveit-core
for name in test-tools data-tools kinematics training-monitor; do
  envs/bootstrap/bin/uv pip check --python "envs/$name/bin/python"
done
