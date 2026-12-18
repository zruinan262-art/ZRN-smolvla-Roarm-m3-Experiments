#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
root=/mnt/f/VLA_Resources/SmolVLA
test "$(findmnt -n -o TARGET -T "$root")" = /mnt/f
test -w "$root/outputs"
export HF_HOME="$root/cache/huggingface"
export HF_HUB_CACHE="$HF_HOME/hub" HF_DATASETS_CACHE="$HF_HOME/datasets" HF_XET_CACHE="$HF_HOME/xet"
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$root/cache/matplotlib"
if [[ "${1:-}" == verify ]]; then
    cd "$root"
    sha256sum -c manifests/SHA256SUMS
    sha256sum -c manifests/backbone-SHA256SUMS
    files=(outputs/SMOL-FAST-TRACK-001/*.json outputs/SMOL-FAST-TRACK-001/*.png outputs/SMOL-FAST-TRACK-001/*.mp4)
    manifest=manifests/SMOL-FAST-TRACK-001-outputs.sha256
    if [[ ! -e "$manifest" ]]; then
        (set -o noclobber; sha256sum "${files[@]}" > "$manifest")
    fi
    sha256sum -c "$manifest"
    exit
fi
"${here}/../env/bin/python" "$here/offline.py" "$@"
