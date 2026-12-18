#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
root=/mnt/f/VLA_Resources/SmolVLA
test "$(findmnt -n -o TARGET -T "$root")" = /mnt/f
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$root/cache/matplotlib"
case "${1:-}" in
    analyze)
        test -w "$root/outputs" && test -w "$root/manifests"
        "${here}/../env/bin/python" "$here/recovery_stats.py"
        cd "$root"
        sums=manifests/SMOL-005-RECOVERY-001.sha256
        (set -o noclobber; sha256sum outputs/SMOL-005-RECOVERY-001/* > "$sums")
        sha256sum -c "$sums"
        ;;
    verify)
        cd "$root"
        sha256sum -c manifests/SMOL-005-RECOVERY-001.sha256
        sha256sum -c manifests/SMOL-005-RECOVERY-001-camera.sha256
        sha256sum -c manifests/SMOL-005-RECOVERY-001-provenance.sha256
        ;;
    camera)
        test -w "$root/outputs" && test -w "$root/manifests"
        "${here}/../env/bin/python" "$here/recovery_camera.py"
        cd "$root"
        sums=manifests/SMOL-005-RECOVERY-001-camera.sha256
        (set -o noclobber; sha256sum outputs/SMOL-005-RECOVERY-001-camera/* > "$sums")
        sha256sum -c "$sums"
        ;;
    provenance)
        test -w "$root/outputs" && test -w "$root/manifests"
        "${here}/../env/bin/python" "$here/recovery_provenance.py"
        cd "$root"
        sums=manifests/SMOL-005-RECOVERY-001-provenance.sha256
        (set -o noclobber; sha256sum outputs/SMOL-005-RECOVERY-001-provenance/* > "$sums")
        sha256sum -c "$sums"
        ;;
    test)
        "${here}/../env/bin/python" "$here/test_recovery_safety.py" -v
        ;;
    *) echo "Usage: $0 {analyze|camera|provenance|verify|test}" >&2; exit 2 ;;
esac
