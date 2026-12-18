# WSL-INTEROP-FIX-002 · 2026-12-17 22:14 KST

**SESSION-HANDOFF-20261217-001**　[只读交接](../RESUME.md)可用 `bash ~/roarm_ws/vla_project/scripts/codex_capture_session.sh --handoff`。不带参数时仍打开空白会话。下文诊断对应切换前的会话，实际新权限待核。

**定位到 Codex Linux 沙箱的互操作隔离。** 普通终端双向调用已由用户验证。无需更改 WSL 系统配置。本次仅作诊断，未接触串口、摄像头或机械臂，未安装授权规则。

| 对象 | 实测或来源 |
| --- | --- |
| 用户普通终端 | Windows → Ubuntu 返回 WSL_OK，Ubuntu → CMD 正常，Ubuntu → PowerShell 返回 WINDOWS_OK，F 盘正常 |
| 当前 Codex | CLI 0.178.0，工作目录为用户主目录。沙箱 PID 1、Bash、诊断子进程的 WSL_INTEROP 值一致，本次末段为 `905_interop`。用户终端末段不同。只记录观察值，勿写入配置。外层 CLI 父进程不在可见 PID 空间 |
| Socket | `/run/WSL` 在沙箱内是独立 tmpfs。可见互操作 Socket 为 0，环境变量所指路径返回 ENOENT。Seccomp 模式 2，创建 AF_VSOCK 返回 EPERM，未建立连接 |
| Codex 调用 | CMD 及 PowerShell 分别尝试输出 WINDOWS_OK，均以 1 退出，报 `UtilBindVsockAnyPort: socket failed 1` |
| 现有授权 | 通过 `codex execpolicy check` 离线核对用户层 default.rules。测试的两条指定 CMD 启动形式、两个无害的 Windows 输出命令均无匹配。未执行测试参数中的任何采集命令 |

[0.178.0 的沙箱入口](https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/linux-sandbox/src/linux_run_main.rs#L532-L533)会在受限文件系统下[遮蔽互操作目录](https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/linux-sandbox/src/bwrap.rs#L924-L932)。[网络开启时仍限制 AF_VSOCK](https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/linux-sandbox/README.md#L92-L96)。改 PATH、添加 F 盘目录或固定某次的 Socket 无法移除此限制。`never` 阻止发起需要用户审批的操作。

## 以后从 Ubuntu 启动

在原生 Ubuntu 终端运行 `bash ~/roarm_ws/vla_project/scripts/codex_capture_session.sh`，等效于下列命令。

```bash
codex --no-daemon -C "$HOME/roarm_ws" -s workspace-write -a on-request
```

[启动脚本](../vla_project/scripts/codex_capture_session.sh)只新开 Codex。使用当前终端环境，指定项目目录，保留工作区沙箱，按需请求审批。不会改变全局设置或自动启动硬件。脚本参数和本机 CLI 支持情况已核对，未实际启动交互会话。若上层策略允许，在新会话让 Codex **经单次审批**运行仅输出 WINDOWS_OK 的 PowerShell 命令确认路径。正常情况下从 Codex 界面审批即可，后续不需要反复使用 Win+R。默认沙箱内直接调用仍可能被拦截。实际采集仍需单独授权并符合现场条件。

## 持久授权的范围

[官方命令规则](https://developers.openai.com/codex/rules/)支持在活动配置层的 `rules/*.rules` 中设置 `prefix_rule`。规则为实验性功能。命中明确的 `allow` 时，可按[该版本执行策略](https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/core/src/exec_policy.rs#L495-L509)在沙箱外运行。与[按需审批](https://developers.openai.com/codex/agent-approvals-security/)的单次许可不同。

临时规则仅在 `codex execpolicy check` 中使用，测试后清理。用不存在的专用绝对路径做样例，原路径及追加额外参数均命中 allow，换路径、同名文件、CMD 和 PowerShell 均未命中。规则匹配的是参数前缀，不校验脚本内容。当前 F 盘脚本与依赖可由工作区修改，不能直接作为可信入口。

需要持久免提示时，先由用户在工作区不可写、受操作系统保护的位置部署单一用途启动器和受保护的程序及依赖。固定路径与行为、拒绝任何额外参数、避免加载当前目录可替换的代码，保留现场确认与停止逻辑。仅针对该启动器的完整绝对路径建立规则，通过离线测试后由用户明确批准并在新会话生效。不要泛化到解释器、通用脚本目录或任意命令字符串。本次未启用此授权。
