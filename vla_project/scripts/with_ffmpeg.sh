#!/usr/bin/env bash
# 只为子进程调整 PATH。主用 ENV-002，回退仅接受含 libsvtav1 的独立构建。
set -euo pipefail
mode=${1:?usage: bash scripts/with_ffmpeg.sh auto|env002|btbn|system|cloud COMMAND [ARGS...]}
shift
(( $# > 0 ))
primary="$HOME/vla_envs/waveshare/bin"
backup="$HOME/vla_tools/ffmpeg_btbn/bin"

has_svt() {
    local encoders
    [[ -x "$1/ffmpeg" ]] &&
        encoders=$("$1/ffmpeg" -hide_banner -encoders 2>/dev/null) &&
        [[ "$encoders" =~ (^|[[:space:]])libsvtav1([[:space:]]|$) ]]
}

case "$mode" in
    auto)
        if has_svt "$primary"; then
            selected=$primary
        elif has_svt "$backup"; then
            selected=$backup
        else
            echo 'ENV-002 和 BtbN 均无可用 libsvtav1' >&2
            exit 2
        fi
        ;;
    env002|btbn|cloud)
        case "$mode" in
            env002) selected=$primary ;;
            btbn) selected=$backup ;;
            cloud) selected=${VLA_FFMPEG_BIN_DIR:?cloud FFmpeg bin directory required} ;;
        esac
        if ! has_svt "$selected"; then
            echo "$mode 缺少可用 libsvtav1" >&2
            exit 2
        fi
        ;;
    system) selected=/usr/bin ;;
    *) echo "无效 FFmpeg 模式：$mode" >&2; exit 2 ;;
esac

# ENV-002 wheel 只有 ffmpeg。优先使用同目录 ffprobe，随后明确选系统工具。
exec env PATH="$selected:/usr/bin:${PATH:-}" "$@"
