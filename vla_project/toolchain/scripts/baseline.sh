#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONDONTWRITEBYTECODE=1
git rev-parse HEAD 'DEMO-V1-FINAL-20261208^{}'
git diff --binary HEAD | sha256sum
dpkg-query -W 'ros-humble-*' | sort
git -C /home/robotuser/lerobot_waveshare rev-parse HEAD
for env in /home/robotuser/vla_envs/{waveshare,smolvla} vla_project/smolvla/{env,bootstrap}; do
  if test -f "$env/pyvenv.cfg"; then
    sha256sum "$env/pyvenv.cfg"
    "$env/bin/python" -B -c 'import importlib.metadata as m; print("\n".join(sorted(d.metadata["Name"]+"=="+d.version for d in m.distributions())))'
  fi
done
find vla_project/demo vla_project/smolvla/scripts src/roarm_main/roarm_description -type f \( -name '*.py' -o -name '*.sh' -o -name '*.md' -o -name '*.xacro' -o -name '*.yaml' -o -name '*.urdf' \) -print0 | sort -z | xargs -0 sha256sum
root=/mnt/f/VLA_Resources/SmolVLA
find "$root/datasets" "$root/models" -type f -printf '%p\t%s\t%T@\n' | sort
find "$root/manifests" -maxdepth 1 -type f -print0 | sort -z | xargs -0 sha256sum
find /mnt/f/VLA_Resources "$PWD/vla_project/models" -iname '*safetensors*' -type f -printf '%p\t%s\t%T@\n' | sort
