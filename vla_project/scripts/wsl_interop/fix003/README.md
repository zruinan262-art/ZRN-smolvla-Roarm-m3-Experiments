# Windows 调用说明 · WSL-INTEROP-FIX-003

[WSL-INTEROP-FIX-003.1 本轮实测](../../../m3s/records/M3S-SMOL-TRAIN-002.7-M1-RESUME-001.md) · 旧会话可能保留已失效的互操作端点。两个新会话 WIN-001 共 4 次免审批，005/006 的 Windows 现场确认仍保留。下表末列为初次验收状态。

**已启用。** 从 Ubuntu 新开 Codex 会话即可加载。用户可以直接说“测试 Windows 互操作”或“查询 C、F 盘空间”。Codex 在当前任务授权范围内选用下表的命令。无需手工打开 PowerShell、Win+R 或重启 WSL。

## 入口表

七条命令都只接受零个参数。每次只提交一条完整绝对路径，使用普通工具调用，保留默认沙箱策略。不附加解释器、引号外的其他子命令、重定向、环境赋值或管道。

| 编号及命令 | 固定功能和预期结果 | 本轮范围 |
| --- | --- | --- |

**M3S-SMOL-TRAIN-002.7-M1 继续暂停。** 只读恢复时不调用这些入口。WIN-005 和 006 需要新的相机操作授权，Windows 确认框默认选“否”。用户现场允许后才绑定设备。按 Q、Esc 或关闭窗口停止。这两项没有串口、机械臂或训练功能。WIN-002 不能凭 COM 号证明设备身份。

## 文件与安全边界

- 六个 Windows 程序在 `C:\Users\localuser\AppData\Local\RoArmCodex\WSL-INTEROP-FIX-003\`。受保护的 ELF 启动前逐字节核对固定程序。WIN-003 固定调用 `C:\Windows\System32\nvidia-smi.exe`。工作目录固定为 System32，不运行项目脚本、可写虚拟环境或通用解释器。
- CAM-001 复用已有 DirectShow 设备路径摘要、USB 05A3:9230、1920×1080 MJPG 约 30 fps 的源格式。设备不唯一、身份变化、协商失败均停止。采集仅在 `F:\VLA_Resources\Camera\CAM-001\Outputs\WIN-006-<UTC>-<PID>\` 新建会话。每槽最多一帧，记录 frames.csv。正常收齐 50 帧才有 COMPLETE.txt。缺少此标志一律当作未完成。图像没有关节配对，不能用于正式训练。
- WIN-007 只从固定的 `F:\Robot_Experiments\M1.html` 中读取已绑定摘要的 JPEG 数据。不会运行 HTML 脚本，回看帧率为名义值。归档更新或相机更换须重新核对，不能从工作区自动更新白名单或设备摘要。

## 启动和排错

`bash ~/roarm_ws/vla_project/scripts/codex_capture_session.sh` 从正常 Ubuntu 终端新开项目会话。脚本中的 `--no-daemon` 使用独立进程，`-C` 指定工作区，`-s workspace-write` 和 `-a on-request` 明确沙箱和审批策略。可选 `--handoff` 只发送固定的只读恢复请求，其他脚本参数退出 2。

| 现象 | 处理 |
| --- | --- |
| 64 / REJECT_ARGUMENTS 或 65 / REJECT_PATH | 改用表中单独一条零参数绝对路径。前缀命中仍会拒绝附加参数 |
| 66 / NO_WSL_INTEROP | 确认当前会话的配置层和规则。旧会话可新开 Codex。不要硬编码 Socket，保留上层限制 |
| 67–69、程序或归档摘要不符 | 停止调用，核对原安装和校验值，不在工作区运行备用副本 |
| 30 或 31–38 | 现场拒绝、图形界面、相机、存储或数据完整性条件未通过，停止并保留结果，不自动重试采集 |
| 仍需额外权限 | 核对当前任务范围、上层策略和实际命令。超出白名单的操作按需单次审批，不能永久放行解释器 |

[验收、配置备份与恢复](../../../../archive/learning_records/WSL-INTEROP-FIX-003.md) · [新会话交接](../../../../archive/RESUME.md)
