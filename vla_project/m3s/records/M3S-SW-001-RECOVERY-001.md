# M3S-SW-001-RECOVERY-001 · 机械臂软件收尾

2026-12-10 Asia/Seoul · M3S-CAM-SW-001.1

| 子任务 | 结果 |
|---|---|
| RECOVERY-001.1 | 原报告、25 行资源清单和 SHA256SUMS 均可读。原下载 24 件、133,429,209 字节全部复读一致。沿用历史 ZIP CRC 结果。重复下载 0。 |
| RECOVERY-001.2 | 厂商仍列 Universal Windows Driver 11.6.0。原任务已在 WSL 和 Windows 得到 403；核对官方页面、替代分发入口及 Microsoft Update Catalog 后，11.6.0 仍为 `BLOCKED_DOWNLOAD`。 |
| RECOVERY-001.3 | Windows Arduino IDE 2.3.10、AVR 1.8.8 和 UNO 环境沿用现状。Arduino15 中无 ESP32 开发板包。ESP32 core 3.0.7 为 `DEFERRED_NOT_REQUIRED`。 |
| RECOVERY-001.4 | 微雪 0.84 源码和两份恢复包沿用原验收。260701 的镜像与源码附带构建一致。镜像为官方 M3 系列恢复资源，包内无单独的 S/Pro 镜像标签。实际机械臂的出厂固件为 `NOT_VERIFIED`。 |
| RECOVERY-001.5 | 本记录单独追加。原 [M3S-SW-001](M3S-SW-001.md) 报告、下载清单、路径、验收和暂停点完整保留。 |

## CP210x 可用性与实机匹配

- Windows 11 x64 build 26300。复查 `pnputil /enum-drivers` 列出 **slabvcp.inf 6.7.0.0**，发布日期 2014-03-19，签名者 Microsoft Windows Hardware Compatibility Publisher。DriverStore 目录也存在。此次证据补充了原任务的“未检出”记录。包已在驱动存储，当前 Windows 11 版本上对 CAM 联合项目机械臂的设备匹配和实际串口绑定为 `NOT_VERIFIED`。
- 芯片和硬件 ID 尚未从本机机械臂读取，静态签名验证说明文件签名有效，设备绑定、控制行为和固件适配仍待验收。

本轮实际操作为 F 盘 SHA256 复读、公开驱动元数据查询、归档包的静态 INF 和签名检查。没有连接设备、打开串口、控制、烧录、安装或更新。
