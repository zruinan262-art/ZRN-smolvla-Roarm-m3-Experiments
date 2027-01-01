> **Historical record.** These notes describe a past session. For the current public workflow, see the [quick start](../docs/quickstart/) and [experiment index](../experiments/).

# VLA-15D 快速恢复 · SSH-008

## SESSION-HANDOFF-20261217-001 · 2026-12-17 22:18 KST

[当前恢复入口](../archive/RESUME.md) · 只读交接，M1 保持暂停。下方 SSH 和 GPU 步骤为历史记录，切换会话无需连接云端。

## CLOUD-PAUSE-001 · 用户主动暂停 GPU

现行状态为 GPU_PAUSED_BY_USER。Vast.ai 00000000 的连续 GPU 运行授权已暂停，DAY-02 CONTINUE 及此前授权原文保留为历史。只有用户明确恢复授权后，才可连接并开展云端计算或推理。实例启动由用户按恢复安排确认。

控制台状态为 PENDING_USER_STOP。用户亲自在 Vast 控制台对 00000000 执行 Stop，保留磁盘并确认 Inactive。

保留现有 π0 权重、Tokenizer、固定 Waveshare 源码、CUDA Python venv 及持久化标记。恢复时先取得用户明确授权，确认 00000000 的控制台状态和保留磁盘，再按授权启动。随后通过原 SSH 别名核对持久化标记、资源版本及 GPU 状态，按需复用现有资源，仅对异常文件重新校验。

## 既有 SSH 恢复流程及历史授权

DAY-02 CONTINUE 最新授权仅适用 00000000。GPU 时间和费用暂不设上限，实验结束后保留运行。适用范围见 DEPLOYMENT.md 与学习档案。以下旧预算与停机条款保留作历史记录。

当前目标是 Vast.ai 00000000。63306158 为历史实例。启动任何付费会话前核对两台实例累计已用时长、GPU 费、总支出和当前费率。最新授权上限为两台实例累计 6 h、$10 GPU 费、$15 总支出。旧上限见权限历史。只有能立即执行时才在控制台 Start。实验或等待超时则保存已有证据并在控制台 Stop，确认 Inactive，保留磁盘。

## Windows 开机后


`wsl -d Ubuntu-22.04` 启动 Ubuntu。随后 `cd ~/roarm_ws && codex`，在 Codex 中执行 `/status` 核对项目目录和审批模式。默认用 Windows SSH 和 Windows Agent，Linux Agent 独立。当前 Codex 沙箱直接调用 Windows 程序出现 WSL vsock 错误，可通过正常的最小范围审批重试。

实例在运行且已核对其当前端点和主机身份后，在 WSL 执行：

```bash
/mnt/c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes vla-gpu 'hostname; whoami; pwd'
```


## 本地快速检查（只读）

从 ~/roarm_ws 运行：

```bash
git status --short --branch
git rev-parse --short HEAD
command -v codex python3
for p in /opt/ros/humble/setup.bash install/setup.bash \
  "$HOME/vla_envs/waveshare/bin/python" "$HOME/vla_envs/smolvla/bin/python" \
  vla_project/models/pi0_old_8f50aac/model.safetensors \
  vla_project/models/tokenizer_cache/hub/models--google--paligemma-3b-pt-224/refs/main \
  vla_project/config/env002-dev002-versions.txt; do
  test -r "$p" || printf 'MISSING %s\n' "$p"
done
(cd vla_project/outputs/VLA-DEV-004.2 && sha256sum -c archive-sums.sha256)
```

本地 Ubuntu 系统 Python 实测为 /usr/bin/python3；现有档案中 ENV-001 没有独立 venv 路径证据。ENV-002 为 ~/vla_envs/waveshare，ENV-003 为 ~/vla_envs/smolvla。ROS2 安装根为 /opt/ros/humble，工作区 overlay 为 ~/roarm_ws/install。Git 元数据位于 ~/roarm_ws/.git，CP-001 为 b792457。WSL 数据位置信息见 learning_records/PERMISSIONS.md 的 MAN-001，属历史用户报告。Codex 工作区权限及用户配置恢复参考见同文件 SBX-007。模型与 Tokenizer 目录见上方命令。

## 云端快速检查（只读）

```bash
R=/workspace/roarm-vla
for p in "$R/outputs/persistence-004.2.txt" "$R/environments/pi0-cu126/bin/python" \
  "$R/lerobot_waveshare/.git" "$R/models/pi0_old_8f50aac/model.safetensors" \
  "$R/cache/huggingface/hub/models--google--paligemma-3b-pt-224/refs/main" \
  "$R/dependency_locks/installed-versions.txt"; do
  test -e "$p" || printf 'MISSING %s\n' "$p"
done
test ! -f "$R/outputs/persistence-004.2.txt" || sha256sum "$R/outputs/persistence-004.2.txt"
test ! -d "$R/lerobot_waveshare/.git" || git -C "$R/lerobot_waveshare" rev-parse HEAD
test ! -x "$R/environments/pi0-cu126/bin/python" || "$R/environments/pi0-cu126/bin/python" -I -m pip check
nvidia-smi
df -hT /workspace
```

对照保存的标记 SHA256、固定提交及版本锁。仅在部署阶段按授权恢复缺失部分。CUDA/BF16、离线 Tokenizer、严格加载和结果回传见 [DEPLOYMENT](DEPLOYMENT.md)。正式部署前，复用已上传的 /workspace/A-runtime-004.2-ssh007.tgz，先核对哈希后再解包。该文件的跨停机保留未验证。

当前 FAST-003B 和 FAST-004 已通过，FAST-005 回传恢复已验证。仅待控制台确认 00000000 Inactive 并核算实际累计账单。下次正常启动先核对已安装环境、持久化标记和完整权重 SHA256，无需复传、重装或重复加载。SSH-008.7 仍为 PENDING_REBOOT_VERIFICATION。

## DAY-01 收尾 · CLOSE-001–006

DAY-02 默认从本地只读恢复开始，先用 [明日清单](daily_logs/2026-12-01.md) 审核接口与接入边界。云端正式环境继续保留，控制台 Inactive 及跨停机持久化尚待确认；今天不启动或连接实例。

## VLA-DEV-010 · 本地迁移入口

可搬动的部署清单、dry-run、资源校验、备份恢复及验收命令见 [migration/README.md](migration/README.md)。新目标 GPU 和实际云端操作分别授权后再执行。

## 路线 C 本地验收

从 vla_project 执行 scripts/run_route_c.sh outputs/VLA-DEV-011/new-gazebo。该入口使用系统 Python 与隔离 Gazebo，读取既有无接触场景并在回环运行 MOCK，日志给出实际轨迹取消。每次指定新目录。

ENV-002 执行 python -B -m scripts.route_c_preflight 仅检查本地资源。退出 3 表示真实绑定仍不完整。固定 π0 的 CPU 预处理验收可设置 PYTHONPATH 指向 ~/lerobot_waveshare，执行 python -B -m scripts.route_c_pi0_probe。涉及云端与真实设备的命令及独立授权见 DEPLOYMENT.md、HARDWARE_ONBOARDING.md。
