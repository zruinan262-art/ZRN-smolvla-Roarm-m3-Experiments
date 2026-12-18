#!/usr/bin/env bash
set -euo pipefail
root=/mnt/f/VLA_Resources/Toolchain
mkdir -p "$root"/{downloads/wheels,cache,datasets,outputs/SW-EXT-SETUP-001,manifests,installers,reports}
export TMPDIR="$root/cache" PIP_CONFIG_FILE=/dev/null
python3 -m pip --isolated --disable-pip-version-check download --no-cache-dir --index-url https://pypi.org/simple --only-binary=:all: --dest "$root/downloads/wheels" -r "$(dirname "$0")/../configs/requirements-top.txt"
