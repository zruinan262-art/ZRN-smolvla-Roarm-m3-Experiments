# M3S-NVS-001 · 2026-12-17 KST · 串口与默认 NVS 分区

## M3S-NVS-001-SRC · 只读核查


- 用 `rg -n` 查找命令号和处理分支，以 Python 只读核验调用顺序、串口配置、启动行为和文件摘要。[本地核验摘要](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-NVS-001/precheck.json)。示例版本不能代表实机已烧录的完整程序。
- [定义](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/json_cmd.h#L411)将 T=604 映射到 CMD_NVS_CLEAR。[处理分支](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/uart_ctrl.h#L372)调用 nvs_flash_erase，等待 1000 ms 后调用 nvs_flash_init。没有检查这两个函数的返回值，没有独立成功回执，也未直接调用 esp_restart。不能以发出命令或没有报错认定擦除成功。
- [乐鑫文档](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/storage/nvs_flash.html)明确默认 NVS 分区内容会全部擦除，影响可能超出 Wi-Fi 项目。[单独的 Wi-Fi 文件](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/wifi_ctrl.h#L77)保存在 LittleFS，之前删除该文件与本次拟清 NVS 是两个操作。不要通过网络改发清除请求或用其他复位码替代。
- [串口设置](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_example.ino#L55)为 115200，示例解析器以换行结束一条数据。部分串口驱动打开时可能改变 [DTR 或 RTS](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html)，触发自动复位。[启动代码](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_example.ino#L121)包含自动回位及后续开机任务。[微雪入门说明](https://docs.waveshare.net/RoArm-M3/Introduction/)说明开机会自动运动，单独接 USB 时控制板也可能亮灯。不能仅凭主电源开关状态认定控制板彻底失电。

## M3S-NVS-001-PORTS · 只枚举，不开端口

用 `ls` 检查设备节点，Waveshare Python 通过 `serial.tools.list_ports.comports()` 枚举串口。当前 WSL 返回空列表。直接调 Windows PowerShell 枚举时 WSL 报 `UtilBindVsockAnyPort: socket failed 1`，无法由此判断真实接线。已生成 [Windows 检查入口](/mnt/f/Robot_Experiments/RoArm-Ports.cmd)和[源码](../ports_only.py)。使用只读串口注册表和本机即插即用设备信息，仅保存 COM 号、可用的 USB 厂商编号和产品编号，无序列号。离线用模拟端口校验排序、过滤与空列表。不会自动选口、发指令、安装驱动、绑定 USB 或更改 Wi-Fi。

16:03 KST 暂未收到 Windows 现场枚举结果，实际 COM 口未验证。

## 现场边界

[实机安全记录](SAFETY.md)仍然适用。现场曾在断电后发生直接下落。先由合格人员处理防坠和安全隔离，检查末端线束、供电及舵机应答，确认开机运动危险区域已受控。电脑无法代为拔插 Type-C、操作物理电源或确认现场安全。当前没有执行开串口、写入、清除、关机或重启。
