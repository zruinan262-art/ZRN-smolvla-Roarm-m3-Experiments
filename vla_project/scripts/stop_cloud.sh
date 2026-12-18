#!/usr/bin/env bash
# 只停止本项目的推理进程。AutoDL 实例关机另在控制台执行。
set -euo pipefail
pid=${1:?提供此服务的 PID}
[[ "$pid" =~ ^[1-9][0-9]*$ ]] || exit 2
project=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
if [[ "$(readlink -f "/proc/$pid/cwd")" != "$project" ]] ||
   ! grep -Fzxq 'scripts.policy_server' "/proc/$pid/cmdline"; then
    echo 'PID 不属于当前项目推理服务' >&2
    exit 2
fi
kill -TERM "$pid"
