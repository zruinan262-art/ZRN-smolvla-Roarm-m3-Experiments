# M3S-SMOL-TRAIN-002.7-M1-RESUME-001 · 2026-12-17 KST

**暂停在 M1-B → M1-C，打开 COM4 前（BEFORE_SERIAL_OPEN）。** 本次用户确认最终画面。CAM-001 保持预览，正式 ROI 为 **(560, 4, 1328, 1055)**。本轮串口开口 0 次，收发 0 字节，机械臂指令 0 条，真实六轴样本、配对、动作标签均为 0。电源、扭矩及实机安全状态未知。

[上轮 M1](M3S-SMOL-TRAIN-002.7-M1.md) · [003 原验收](../../../learning_records/WSL-INTEROP-FIX-003.md) · [本轮代码](../../smolvla/static_m1/resume_001/) · [F 盘本轮目录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/) · [验收摘要](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/checks/acceptance.json)

## WSL-INTEROP-FIX-003.1 · AUTO · 部分已验证

1. **003.1-A** 实际会话为 `on-request` 和 `workspace-write`。按 [003 入口表](../../scripts/wsl_interop/fix003/README.md) 核验安装及七条绝对路径规则。`codex execpolicy check` 用 `-r` 分别读取专用及默认规则，七项匹配 allow。配置及文件匹配不能证明旧进程已重新加载全部规则。
4. **003.1-D** 复用 003 备份中的 `session_check.py` 检查两个新 Codex 会话，进程 88385、88491 各直调 WIN-001 两次，4/4 返回 WINDOWS_OK，审批请求 0。新会话只证明 001 的免重复审批能力。整条链路免审批待验证。

| 入口 | 实际结果 |
| --- | --- |
| WIN-001 | Windows 回显与重复调用成功。旧会话直调问题保留 |
| WIN-002 | COM4，另以 Windows PnP 和当前设备映射确认身份 |
| WIN-003 | 本机 RTX 3050 Ti Laptop，驱动 591.86，显存 4096 MiB，未启动计算 |
| WIN-004 | 查询时 F 可用 459904512000 / 1024191361024 B，C 可用 29552816128 / 163923169280 B |
| WIN-005 | [原图预览](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/checks/win005.json) PID 33364，4 个画面摘要不同，正常关闭。该入口最长 5 分钟，无 ROI |
| WIN-006 | [固定 5 秒](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/checks/win006.json) 10 Hz，50/50，重复 0。新建目录 WIN-006-20261217T135737216Z-13968 从 Camera 默认输出移入本轮 F 盘目录，核对摘要 |
| WIN-007 | [固定归档回看](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/checks/win007.json) 296 帧目录，打开首帧后关闭，本次未全量重放 |

## CAM-AUTO-START-001 · AUTO · 已验证

**CAM-AUTO-START-001-A** 先确认 05A3:9230，usbvideo 正常，唯一匹配 DirectShow 设备路径摘要。本轮索引 1，不凭索引选择设备。WIN-006 固定时长为 5 秒，另用现有 M1 Windows 相机组件执行一次连续 10 秒实拍，保留两次独立结果。

| 实测项 | 连续 10 秒窗口 |
| --- | --- |
| 相机与解码 | DSHOW，1920×1080，MJPG，标称 30 FPS，实际读帧 291 次，按首尾时间 29.0682 FPS |
| 采样 | 每 100 ms 取槽内最接近中心的一帧，无填补。100/100 有效，100 张互异，10.00 FPS，首尾估计 9.9908 FPS，漏槽率 0%。硬件丢包率未知 |
| 主机读帧返回时刻 | 2026-12-17 UTC 14:04:24.652190 至 14:04:34.561204。单调时钟用于间隔，未测曝光时刻 |
| 采样间隔 | 均值 100.0921 ms，中位 101.0837 ms，P95 128.9277 ms，范围 57.7941–137.5394 ms。23 帧距槽中心超过 15 ms，真实同步尚未验收 |
| 灰度均值，0–255 | 全图 109.9270，采集时原框 145.1133，最终框按同批原图复裁 131.9755 |
| 自动重启 | 释放一次，约 9.76 秒后读到首帧，再读 65 帧，29.1023 FPS，新增 22 次浏览器绘制确认 |

[完整回读](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/cam-q34zx31i/readback.json) · [逐帧时间戳和摘要](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/cam-q34zx31i/timestamps.csv) · [重启记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/cam-q34zx31i/restart.json) · [原图](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/cam-q34zx31i/sample.jpg)

**CAM-AUTO-START-001-B** 用户要求向左多取画面。先按选项 1 从 x=800 扩到 640，再按用户要求扩到 560，用户回复“这个可以的”。右缘 x=1888、顶边 y=4、底缘 y=1059 保持不变，右缘和底缘不含。两次按 PID 和会话检查后分别切换预览。最终窗口 PID 13044，地址仅限本机 http://127.0.0.1:51235/ ，原图和裁剪图共用一帧。关闭相机预览或按 Esc / Q 可释放设备。浏览器断开约 125 秒后自动释放，不循环重连。当前预览不追加保存图片。恢复前读[实时状态](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/preview-dk_gi_n0/current.json)并比对时间及计数，地址和设备状态不可跨会话假定。

**CAM-AUTO-START-001-C** [正式文件](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/roi.json) 与 [三版存档](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/M3S-SMOL-TRAIN-002.7-M1-RESUME-001/) 分开保留。v1 原框在 roi-before.json，过渡框在 roi.json，最终框在 roi-240.json。正式文件摘要 `5556d30d5cf570ff7446f37473f566f009c7b7f637612ffa62b0b4465e3f580f`。M1 新输入采用 m3s.s.front.v3。WSL 回读同一批 100 张原图验证，原重叠区域逐像素相同，256×256 RGB 均互异。未改动原始样本时间、内外参及历史模型。001/002 的 v1 预处理在 `offline_prep/protocol.py` 绑定原框备份。旧版手机和模型程序的尺寸保护保留，未验收其新框兼容性。

[最终样张](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/preview-dk_gi_n0/roi-240.png) · [正式框回读](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/preview-dk_gi_n0/active-profile.json)

## M3S-SMOL-TRAIN-002.7-M1 · 实机与离线分界

- **M1-A · 已验证身份，独占状态未知。** [Windows 清单](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/checks/inventory.json) 对应 WSL 请求摘要一致，F 盘文件跨系统回读通过。唯一 CP210x 10C4:EA60，COM4，Silicon Labs 签名驱动 11.5.0.417，silabser 正在运行，PnP 错误码 0。原实例、端口和注册表等九项一致。SERIALCOMM 及 QueryDosDevice 均指向 `\Device\Silabser2`，与早期固定的 Silabser0 不同。RX01 的 IDENTITY_MISMATCH 可能与此有关，无法倒推当时原因。只按进程名筛查常见客户端，未发现匹配，未通过开口试占用。
- **M1-B · 连接前准备已验证。** 复用 [RX02](../../smolvla/static_m1/windows_rx.py) 和 [接收解析](../../smolvla/static_m1/resume_001/observations.py)。预期 115200、8N1，独占只读，必要时仅设置主机波特率，核对 DCB 和控制线，应用不主动切换 DTR/RTS，异常退出释放句柄。驱动开口仍可能改变控制线并复位。原 RX 快捷入口继续停用。
- **M1-B-01 · STUDY。** 本机[微雪固件示例](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/) 的 RoArm-M3_example.ino 第 55、121、156、202–214 行及配置显示启动存在初始化和启动任务，默认调试输出与连续反馈模式不同。实际板载配置未知。被动接收只等已有输出。uart_ctrl.h 第 60–62 行的 T105 是主动查询，未发。T1051 的 b/s/e/t/r/g 为弧度，SDK 夹爪开度只换算一次 π−g，x/y/z 为毫米，v 除以 100 得伏特，负载值不能替代电流和温度。
- **M1-B-02 · STUDY。** RoArm-M3_module.h 第 625–683 行所示失败可保留旧位置，T1051 缺少逐轴成功位、序号和采样时刻。13 号肩部随动及历史 16、17 号通信异常仍需实证。无告警不能证明温度、电流、供电和扭矩正常。
- **M1-B-03 · AUTO。** 8 项 RX 内存测试、[8 项准备测试](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/checks/SYNTHETIC_TEST-0jijk7eh/results.json)和[6 项界面测试](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/checks/SYNTHETIC_TEST-0jijk7eh/browser.json)通过。回放 10/20 Hz 合成流各 100/526 条。同步测试接受 300/600 条完整合成样本，拒绝 900 条缺失逐轴证据的样本。真实观测未使用合成反馈填充。
- **M1-B-04 · AUTO。** 中文示教台复用 teach_mock 的布局和三维投影。实机显示相机、ROI、相机 FPS、帧计数和 F 盘空间。J1–J6、曲线、三维姿态、末端、夹爪、串口频率、同步、扭矩和安全状态在无数据时保持空白或未知。开始、停止示教和执行功能不可用。无运动接口。
- **M1-C · AUTH 待完成。** 实机 10 Hz 六轴、条件允许时的 20 Hz、同一时基配对、静态联合样本和独立回读均待授权及真实反馈。10 Hz 时需分别核对时钟不确定度 ≤5 ms、网格偏差 ≤15 ms、状态年龄 ≤80 ms 和配对偏差 ≤50 ms。静态观测不作为动作标签。

## 调用及复核记录

1. **RESUME-001-A** 本轮 Windows 独立环境采用 `F:\VLA_Resources\Camera\CAM-001\Software\win-camera-env\Scripts\python.exe -I -B -X utf8`，依次按需指定本轮脚本。`-I` 隔离环境，`-B` 不写字节码，`-X utf8` 统一编码。`inventory.py` 读取身份，`verify_preview.py` 和 `check_archive_window.py` 核验窗口，`desktop.py` 执行连续短测和重启。`apply_live_roi.py` 和 `refresh_desktop.py` 为本轮一次性切换，禁止当作通用启动命令重复执行。
2. **RESUME-001-B** 从 vla_project 用 `smolvla/env/bin/python -B smolvla/static_m1/resume_001/review.py cam-q34zx31i` 复核采集时原框，用同一解释器执行 `smolvla/static_m1/resume_001/active_vision.py cam-q34zx31i preview-dk_gi_n0` 核对最终几何。目录名分别指定原图会话与最终预览会话。修正过模块搜索顺序和中间宽度常量造成的 OLD_PIXELS_CHANGED 误报，实际重叠逐像素验证通过。
3. **RESUME-001-C** 在 static_m1 目录 `python3 -B -m unittest -v test_rx` 运行接收替身测试。从 vla_project 用 `smolvla/env/bin/python -B smolvla/static_m1/resume_001/test_prepare.py` 生成隔离测试目录，`node test_desk.cjs <该测试目录>` 在本轮代码目录使用本地 Playwright 检查界面。浏览器测试只使用本地模拟路由，无串口访问。

## MANUAL-01 与 AUTH-01 · 下一步仅限独立现场授权

在开口之前由用户确认主电源关闭、舵机动力已隔离、Type-C 已接、可靠机械承托与防坠、无负载、工作区和夹点净空、可从危险区外物理停机、其他串口程序已关闭。不要靠手托防坠。依据[乐鑫控制线说明](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html)及[微雪开机说明](https://docs.waveshare.net/RoArm-M3/Introduction/)，开口可能触发复位及初始化动作。条件不明确则保持暂停。

建议最小授权仅为 COM4 单次被动接收最多 10 秒，0 发送，结束关闭，不重连。授权后先复核设备和现场状态，出现复位、告警或异常立即停止，无反馈则记录并停下。主动查询、上电、初始化、卸力、拖动、运动和重放均须另行授权。保留 RX01 历史、RX02 未启动、CLOUD-PAUSE-001、Demo V1 FROZEN、Action Adapter LOCKED。未执行训练、云端操作、固件或 NVS 改动、Git 提交、标签及推送。
