#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
root=/mnt/f/VLA_Resources/SmolVLA
if [[ "${1:-}" == test ]]; then
    PYTHONDONTWRITEBYTECODE=1 "${here}/../env/bin/python" "$here/test_sim_adapter.py" -v
    exit
fi
test "$(findmnt -n -o TARGET -T "$root")" = /mnt/f
export HF_HOME="$root/cache/huggingface"
export HF_HUB_CACHE="$HF_HOME/hub" HF_DATASETS_CACHE="$HF_HOME/datasets" HF_XET_CACHE="$HF_HOME/xet"
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$root/cache/matplotlib"
case "${1:-}" in
    verify)
        cd "$root"
        sha256sum -c manifests/SMOL-FAST-TRACK-002-outputs.sha256
        ;;
    preview)
        test -w "$root/outputs" && test -w "$root/manifests"
        test ! -e "$root/manifests/SMOL-FAST-TRACK-002-outputs.sha256"
        "${here}/../env/bin/python" "$here/sim_preview.py"
        cd "$root"
        manifest=manifests/SMOL-FAST-TRACK-002-outputs.sha256
        (set -o noclobber; sha256sum outputs/SMOL-FAST-TRACK-002/* > "$manifest")
        sha256sum -c "$manifest"
        ;;
    *) echo "Usage: $0 {test|preview|verify}" >&2; exit 2 ;;
esac
