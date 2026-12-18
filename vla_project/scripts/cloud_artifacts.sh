#!/usr/bin/env bash
# 出入均只对本地目录操作。SCP/rsync 由操作者另行授权执行。
set -euo pipefail
action=${1:?backup 或 restore}
root=${2:?目录}
archive=${3:?归档路径}
archive=$(realpath -m -- "$archive")
case "$action" in
    backup)
        [[ ! -e "$archive" && ! -e "$archive.sha256" ]]
        tar -czf "$archive" -C "$root" outputs logs dependency_locks
        (cd -- "$(dirname -- "$archive")" && sha256sum -- "$(basename -- "$archive")" > "$archive.sha256")
        ;;
    restore)
        (cd -- "$(dirname -- "$archive")" && sha256sum -c -- "$archive.sha256")
        mkdir -- "$root"
        python3 - "$archive" "$root" <<'PY'
import sys
import tarfile
with tarfile.open(sys.argv[1], "r:gz") as archive:
    archive.extractall(sys.argv[2], filter="data")
PY
        ;;
    *) exit 2 ;;
esac
