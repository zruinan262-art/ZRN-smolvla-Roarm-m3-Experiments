#!/usr/bin/env bash
# 用独立 Python 3.10 venv，申请 GPU 租用或安装前单独确认。
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
exec bash "$here/install_runtime.sh" cloud "$@"
