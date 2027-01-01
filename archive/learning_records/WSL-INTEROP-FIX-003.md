# WSL-INTEROP-FIX-003 / CODEX-CONFIG-001 · 2026-12-17 KST

## WSL-INTEROP-FIX-003.1 · 2026-12-17 23:17 KST

[本次功能复验](../../vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RESUME-001.md) · 七个入口经有效 WSL 互操作环境实测。新会话 WIN-001 直调 4/4 无审批。旧会话直接调用遇到 66，额外调用仍有平台审批，WIN-005/006 保留 Windows 现场确认。旧授权及程序未手动扩权。

## WSL-INTEROP-FIX-003 · 初次验收原文

**用户默认配置与 WIN-001 跨会话调用已验证。** 七个专用入口已安装并持久授权。WIN-002 至 007 的 Windows 功能未验证，摄像头入口仅做静态检查。M3S-SMOL-TRAIN-002.7-M1 继续暂停。没有打开 COM4、启动摄像头、控制机械臂、操作扭矩、启动训练或使用云端 GPU。

[调用表及故障处理](../../vla_project/scripts/wsl_interop/fix003/README.md) · [001 复验](../../vla_project/m3s/records/EXPERIMENTS.md#wsl-interop-fix-001--2026-12-16) · [002 诊断](WSL-INTEROP-FIX-002.md) · [M1 暂停点](../RESUME.md)

## CODEX-CONFIG-001 · 用户默认审批

目的是在新会话保留工作区沙箱，并让超出范围的命令能够按需请求审批。Git 工作区 `ros2-humble`，基线 `154d50b3c7e1`，保留原有未提交内容和 CP-001。

3. **CFG-03 已验证**　`codex --no-daemon -C /home/robotuser/roarm_ws app-server --strict-config --print-startup-config` 在修改前后均退出 0。参数选择独立进程、项目目录、严格语法和启动要求检查。`configRequirements.requirements = null`。新进程的 `config/read` 使用项目 cwd 与 `includeLayers=true`，两项均来自 user 层，无 `-a`、`-s` 覆盖。当前工具仍有受管权限约束，系统安全策略未改。用户配置校验值为 `ab56e0614b09f14dd3aeaaf7cd1d1ac7d6471e6a539907c9d20012956b2cd7a3`。

## WSL-INTEROP-FIX-003 · 实施与验收

[官方规则](https://developers.openai.com/codex/rules/)在启动时从活动配置层加载，`prefix_rule` 检查参数前缀，更严格的要求优先。[配置层次](https://developers.openai.com/codex/config-basic/)允许用户默认值被启动参数覆盖。通过 `gh api` 只读核对 openai/codex 的 `rust-v0.178.0` 标签，目标提交 `1009efd55b938f3e7c7e04d2ca19e4e54b2d389d`。该版本的[执行决策](https://github.com/openai/codex/blob/1009efd55b938f3e7c7e04d2ca19e4e54b2d389d/codex-rs/core/src/exec_policy.rs#L495-L509)要求每个命令片段均得到规则允许。未将本地 CLI 二进制与上游逐字节等同。

| 操作 | 实际执行和结果 | 状态 |
| --- | --- | --- |
| 003.1 | `git status --short --branch` 检查本地分支与未提交内容。复核 001、002 的 Socket 隔离和原启动脚本。未修改 WSL 或系统软件 | 已验证 |
| 003.2 | `python3 -I -B vla_project/scripts/wsl_interop/fix003/build.py` 离线构建。F 盘复用的 6 个 Ubuntu 包均通过 apt 缓存摘要核对。临时解包，GCC 静态编译 Linux 入口，Clang/LLD 交叉编译 Windows x64 程序。另一次独立构建与正式安装的 7 ELF、6 PE 和规则逐字节一致 | 已验证 |
| 003.3 | `python3 -I -B vla_project/scripts/wsl_interop/fix003/verify.py` 检查待部署版。安装后增加 `--installed` 检查正式版。两次各 128 项规则测试通过，分别核对独立与合并策略，每组 7 条正常、7 条附加参数和 50 条不匹配。五个非相机 ELF 的 55 次异常输入全部退出 64。相机入口只读源代码、导入表和反汇编，确认同一参数检查。M1 静态 JPEG 解码 296/296 | 已验证 |
| 003.4 | 受保护位置需一次性审批。首次审批自动追加了仅打印固定安装摘要文本的 `printf` 规则，安装器检测到哈希变化，在写入前停止。已确认原 212 条全部逐字节保留，只追加这 1 条，未放行安装器。核对更新后再次运行已审核的 [install.py](../../vla_project/scripts/wsl_interop/fix003/install.py) 内容。部署前再备份，WIN-001 自检返回 `WINDOWS_OK`、退出 0，之后才发布独立规则 | 已验证 |
| 003.6 | 按下表在 Windows 互操作正常的宿主侧用 [session_check.py](../../vla_project/scripts/wsl_interop/fix003/session_check.py) 经真实 Codex 执行路径做独立验收。没有使用交互式 TUI 或重启 Windows/WSL | 已验证 |
| 003.7 | WIN-002、003、004、007 的正常 Windows 功能和 WIN-005、006 的实时效果均未执行。未使用任何 RX 快捷方式。 | 已跳过 |
| 003.8 | `bash -n vla_project/scripts/codex_capture_session.sh` 仅检查语法。用临时代替程序检查无参数、只读交接、未知参数和多余参数，四项通过。核对 14 份文档及 27 个本地链接。临时副本撤销并重启用规则，实际匹配依次为 `allow`、无匹配、`allow`。临时配置恢复后与第一份备份逐字节一致。生产配置未回退 | 已验证 |


### 真实会话证据


| 独立进程及线程简写 | 策略 | 实际输出 | 审批请求 |
| --- | --- | --- | --- |
| 83697 · 01a28440…67faaa | on-request / workspaceWrite | WINDOWS_OK × 2，退出码均为 0 | 0 |
| 83802 · 01a28440…b7c309 | on-request / workspaceWrite | WINDOWS_OK × 2，退出码均为 0 | 0 |

### 问题与处理

- 构建时 `wsprintf` 被 MinGW 安全头拒绝，改用有长度上限的安全函数。部分内联格式化符号无法链接，改为 Windows 自带的 `_snwprintf_s`、`_snprintf_s` 并核对返回值。
- 导入表检查最初将 `GetCommandLineW` 误判为 `GetComm` 串口 API。收紧函数名匹配，重新检查通过。未启动设备。
- 安装前内置策略检查示例可在工作区执行。`-r` 指定规则文件，`--` 后是要匹配的命令词，仅检查策略，不会调用 Windows。

```bash
```

### 恢复方法

以下是**需要撤销时**的独立操作，当前无需执行。先退出需要撤销权限的旧 Codex 会话，在正常 Ubuntu 终端操作，重新打开 Codex 后生效。无需重启 WSL。

1. **只停用七条授权**。`mv -n` 将独立文件改名为非 `.rules` 后缀，保留原内容且不覆盖同名文件。确认原路径消失。恢复授权时先核对归档和入口，再反向改名。

```bash
```

2. **恢复旧用户策略**。旧值为 `never`，会禁用按需审批。下方 `sed` 只在原配置第二行仍是本次设置时恢复这一行，`-i` 同时保留撤销前副本。若配置位置或内容已变，先逐项核对原备份，不整份覆盖后续修改。项目启动脚本仍显式传 `-a on-request`，检查旧默认值时直接启动 `codex`。

```bash
codex --no-daemon -C /home/robotuser/roarm_ws app-server --strict-config --print-startup-config
```

3. **保留无关历史规则**。单独撤销七个入口无需恢复 `default.rules`。如需精确回到最初的 212 条，先与 CFG-02 备份比对，确认没有新的用户授权再处理本次自动保存的固定 `printf` 行。没有删除原有规则、配置或程序。

### 后续

- **AUTO**　后续授权范围内优先使用专用入口。新开 Codex 可加载白名单。普通沙箱仍保留互操作隔离。
- **AUTH**　真实相机预览和采集须当次授权及现场确认。串口开口、实机控制、训练和付费 GPU 均不在本授权中。新增入口和替换程序须重新审查。
- **MANUAL**　当前无需人工操作。
- **STUDY**　区分前缀匹配、程序参数检查和实机授权。命令前缀匹配成功不能替代设备实测。M1 暂停点、10 Hz 决策和历史编号保留。
