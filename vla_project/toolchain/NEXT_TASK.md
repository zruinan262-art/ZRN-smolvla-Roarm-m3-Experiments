# 暂停与用户待办

**SW-EXT-SETUP-001.10 / PARTIAL_ACCEPTANCE / PENDING_USER_ACTION**。

1. 在 Windows 管理员 PowerShell 运行官方安装命令 `winget install --interactive --exact dorssel.usbipd-win`。如使用官方 x64 MSI，先核对发布页与安装器签名。安装后只运行 `usbipd --version`、`Get-Service usbipd`、`usbipd list`。本任务 027 的验收止于枚举。[Microsoft 安装说明](https://learn.microsoft.com/en-us/windows/wsl/connect-usb) · [固定 MSI Release](https://github.com/dorssel/usbipd-win/releases/tag/v5.3.0)
2. 独立 CLI GitHub MCP 如需启用，由用户提供公共资源只读认证。加载专项 MCP 配置需启动新的 CLI 会话。[调用方式](README.md)
3. Rerun GUI 如需验收，待 Windows/WSLg 图形会话支持后用同一 RRD 打开。SDK 与 CLI 证据已归档。
4. 独立工具验证结束后保持 M3S-001.2、CLOSE-002、CLOUD-PAUSE-001 的原暂停点。SMOL-009 未启动。
