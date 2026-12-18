# M3S-WEB-001 · 网页按键和手动摆位

## M3S-WEB-006 · 2026-12-17 15:41 KST · 用户指定旧地址复查，现场网络证据已更新

- **M3S-WEB-006-LINK**　使用 `ip -4 route get 192.0.2.113` 确认 WSL 路由，`ping -n -c 3 -i 1 -W 2 -w 6` 限 3 次回显，3/3 收到，平均 128 ms。Python HTTPConnection 直连该地址 80 端口，约 186 ms 建立 TCP，约 234 ms 收到 HTTP 200 头，约 615 ms 收完 58,639 字节。仅取根路径，不跟随重定向，不运行网页脚本。SHA-256 与 15:04 记录一致。[网络结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-006/link-1797489666375477031.json)。小样本不代表持续网络质量或控制实时性。
- **M3S-WEB-006-WS**　核对首页后，Waveshare Python 的 aiohttp 仅接收原厂 `/ws` 自动推送，6 组 `T=50` 均上报 ST 为用户指定的地址，6 组 `T=-15` 六轴不变。按单调时钟计算间隔中位数约 1.098 s，主机墙钟期间有校时跳变。未收到电流、温度、电压报警。[只读记录](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-006/passive-1797489699449823493.json)。未请求 T=105，未查询启动配置，未发送控制命令，未重新写入 Wi-Fi。连接已关闭，`ss -nt` 未见对应 TCP 连接。无法据此推断恢复联网的原因或下次启动模式。
- **M3S-WEB-006-COMPARE**　相对[重启前读数](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-005/stationary.json)，前三轴的变化量为 +0.176°、+2.725°、−8.086°，J4 至 J6 数值未变。J5、J6 仍是 3.141592654、0 rad。[差异](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-006/comparison.json)。新连接直接从控制板收到此组合，已排除只有手机残留旧数值这一个解释。周期推送不含逐个舵机通信成功标志或扭矩开关标志。不能将先前的扭矩值当作当前实测，也不能单凭本次断言接头或舵机已坏。结合[看板复现](M3S-PHONE-002.md)，设备反馈异常和页面触摸取消应分开排查。实际运动仍暂停。

## M3S-WEB-005 · 2026-12-17 · 手腕及夹爪异常复查

### M3S-WEB-005-READ · 15:10:58 至 15:11:05 KST，用户本次重启前

用户确认通电、停稳、现场已清场、可应急断电，允许只读复查。电脑用 Python 限时读取原厂首页和 WebSocket，不运行页面脚本。核对首页与 ST、三组静止反馈后仅提交两次只读查询 `T=105`，均收到入队确认和 `T=1051`。HTTP 确认分别约 20、26 ms，观察到对应反馈约 451、451 ms。共 8 组周期推送。未发送运动、扭矩或配置写入，连接已关闭。[原始记录](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-005/stationary.json)。

合并 [15:05 记录](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-004/link-1797487503519717471.json)，清除 Wi-Fi 文件前 1 次、清除后 2 次共 3 次查询，14 组推送的角度一致。估算位置计数按 B/S/E/T/R/G 顺序为 2063、2060、2206、2053、0、0。两末端负载与扭矩标记均为 0。控制板端电压 12.13 至 12.14 V，未见上报告警，不足以确认末端供电或安全。CAM-001 最后留存画面为 14:17，不能核实故障时接头状况。

### M3S-WEB-005-SIM · 主机离线对照，已验证示例行为

从[反馈函数](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L72)和[弧度换算](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L42)提取代码，由 `g++ -std=c++17 -O0 -x c++` 编译到临时目录。独立进程用内存模拟读数，无硬件驱动。[输入摘要、哈希及五组结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-005/diagnosis.json)。

| 假定的读取情况 | R、G 缓存计数 | 与重启前两个末端的角度和标记一致 |
|---|---|---|
| 关闭扭矩，仍有此前非零位置返回 | 2073、1126 | 否 |
| 两轴自启动即未取得应答 | 0、0 | 是 |
| 先取得非零位置，随后两轴失联 | 2073、1126 | 否 |
| 只有夹爪从启动起无应答 | 2073、0 | 否 |
| 两轴成功回报零位置和零扭矩标记，假设用于对照 | 0、0 | 是 |

反馈包省略单轴成功标志，无法单凭它判定失联。G=0 超出[厂商所述的常用范围](https://docs.waveshare.net/RoArm-M3/FAQ/)。应优先由合格人员核查 16、17 号舵机的逐轴响应、共用供电或数据通路和线束接头，实际分支和故障部件未确认。

### M3S-WEB-005-MAP · 目标换算离线核对

角度模式下，[空闲分支](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L1258)用反馈初始化各关节目标。其他关节按键也可进入[整组目标换算](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L825)。使用相同编译参数，仅提取[末端换算](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L376)，输出接口替换为一旦调用就终止的桩，只计算数值。14:16 角度得到 2072、1126。重启前 R=π、G=0 得到 −1、700。前者源于 2047 减 2048，后者源于夹爪下限。均为驱动调用前的有符号中间值，未模拟驱动编码和实物响应，也未证实实机烧录版本、故障时实际指令或因果。[结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-005/conversion.json)。不应通过其他关节试动验证。

### M3S-WEB-005-BOOT · 15:13 后，由用户现场报告

用户自行重启，随后确认人安全、已停稳、无异响，ST 关闭。原网页有数字，但用户表示此前操控异常的问题仍在。没有安排按键复现。依[屏幕显示分支](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/wifi_ctrl.h#L50)，ST 关闭符合清除配置后默认热点模式的预期，AP 和 ST 都关时也会显示 ST 关闭。未独立确认当前热点和手机地址。原网页的 [AngleCtrl](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/m3_web_page.h#L970) 用周期推送填写角度，初始占位为 100，缺字段也可能显示 0.00。页面显示数字不保证当前仍在接收数据。电脑没有在这次重启后连接、修改网络或实机试动。没有重启后的原始反馈。设备处置见[安全记录](SAFETY.md)。[售后简报](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-005/RoArm-M3-S-service.txt)保存在本地，未外发。

### M3S-WEB-005-UI · 约 15:22 KST，手机显示与离线核对

用户确认重启后看到 AngleCtrl 的 R=3.14、G=0.00。两位小数与重启前的三次读数相符。记录的是用户现场读屏，不能增加重启后原始采样次数。没有再次连接机械臂或操作手机，未运行按键、同步或控制脚本。

本地用 `node -` 的 vm 模块在内存中执行[原厂页面接收逻辑](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/m3_web_page.h#L956)，以模拟页面元素和模拟 WebSocket 代替设备。核对首页文本摘要与 15:04 留档一致。新页面初值为 100、100，仅接收 ST 状态仍为 100、100。输入重启前留存角度后显示 3.14、0.00，模拟断线后同一页面保留这组数字。夹爪字段缺失时页面也可显示 0.00。输入早前非零参考值后页面可正常改写。[离线结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-005/angle-display.json)。实际手机页面的新旧及采样时刻不明，未据此断言故障部件或恢复状态。用户要求先不再追问。后续优先按[安全记录](SAFETY.md)由现场合格人员安全停机并检查 16、17 号舵机的供电、线束与通信。

## M3S-WEB-004 · 2026-12-17 · 电脑 Web 通信与 Wi-Fi 配置清除

### M3S-WEB-004-LINK · 15:04 至 15:05 KST

用户要求从电脑验证控制，先确认通电、人员退出、控制键松开、已停稳及应急断电条件。此前存在意外动作，采用只读命令验证双向通信。[HTTP 主页](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-004/home-1797487468686812410.json)直接读取，不运行 JS、不跟随重定向。主页文本去除换行格式及边缘空白后匹配留存的程序，12 个角度按键映射一致。未见旧同步脚本标记，不据此推断整套烧录固件或手机页面环境。

用 Python 的 HTTPConnection 和 aiohttp 建立限时连接，核对 ST 与三组稳定推送，经原厂 Web 入口提交一次反馈查询 `T=105`。HTTP 200 在约 32 ms 后确认入队，约 457 ms 后在 WebSocket 收到 `T=1051`。前后各三次推送六轴值相同，未出现固件上报的电流、温度和电压告警。[原始数字回执](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-004/link-1797487503519717471.json) · [官方反馈字段](https://www.waveshare.com/wiki/RoArm-M3-S_Robotic_Arm_Control)。运动命令 0 条。网络验证不代表执行器正常。

### M3S-WEB-004-J56 · 未关闭

单次查询报告控制板 12.13 V。六个扭矩状态依次为 1、1、1、1、0、0。J5 旋转腕原始角为 3.141592654 rad，J6 夹爪为 0 rad，两个负载字段均为 0。14:16:26 读数分别为 −0.03834952 和 1.727262367 rad。此前两次手机示教的 629 组推送中没有同时出现当前两个值。[对照](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-004/comparison.json)只反映样本差异，不用于定位故障时刻。

本地原厂示例中，舵机 16、17 的[角度公式](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L42)在原始位置计数均为 0 时恰好返回上述组合。[读取失败分支](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L72)令扭矩状态为 0，不更新位置。若启动后尚未取得有效位置，初始零值可保留。反馈包没有独立的舵机读取成功标志。[初始化检查](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L217)也未覆盖这两轴。不能断言舵机已松扭矩、已损坏或线缆已断。夹爪读数超出[原厂常用范围](https://docs.waveshare.net/RoArm-M3/FAQ/)。停止实机运动，按[安全记录](SAFETY.md)处理。仅在确认防坠、能量隔离后由合格人员检查手腕和夹爪的线束、接头、供电与通信。未重启、未试动、未重新校准。

### M3S-WEB-004-WIFI · 15:07:57 至 15:08:00 KST

用户要求电脑端重置 Wi-Fi，选择方案 1，仅清除控制板上的 `wifiConfig.json`。核对主页指纹、ST 和停稳反馈后，使用原厂 Web 的 JSON 接口。首次 `T=203` 只指定该文件，收到删除成功。因[示例实现](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/files_ctrl.h#L145)未校验文件系统的删除返回值，在成功回执后只针对同一文件再执行一次幂等请求，收到 `file already deleted.`，核实文件已不存在。[设备回执](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-004/wifi-only-1797487677228803962.json)。未读取配置内容，未发送 NVS 擦除、其他文件操作、重启、扭矩或运动请求。未更改路由器或电脑网络配置。

控制板仍能从原 ST 推送反馈，电脑会话已关闭。按[原厂文件系统说明](https://www.waveshare.com/wiki/RoArm-M3-S_FLASH_File_System_Operation)与[启动逻辑](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/wifi_ctrl.h#L466)，后续安全上电时预计默认启动 AP。未重启验证。清除文件不证明任何其他存储均无网络信息，也不代表 J5、J6 已恢复。

## M3S-WEB-003 · 2026-12-17 · 按键响应异常，实机运动暂停

14:42 KST 用户描述手机上按不同键后机械臂最后都随便动一下。14:43 用户确认仍通电、完全停稳、人员安全。回复“11”暂按可能同处或错关节处理，用户记不清具体键与动作。不能确定实际关节、页面、是否延迟、是否发生触摸取消或当时设备告警。14:16 的记录早于本次报告，不能用于判定当前姿态和供电。此前曾出现失电下落，见[现场处置](SAFETY.md)。不要求重现。

### M3S-WEB-003-AP · 手机直连

14:45 KST 用户选择方案 1，手机直连机械臂热点，电脑不接入。设备 AP 以实际名称为准，出厂默认 RoArm-M3。手机连接后使用 `http://192.168.4.1/`，[手机直连二维码](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-003/RoArm-AP-192.168.4.1.png)已用 OpenCV 本地解码核对，只有上述网址。AP 可与路由器 ST 地址共存。无需 SET WIFI、复位、断电、清除路由器配置或新增脚本。仅查看原厂页面和告警。打开网页也不足以解除运动暂停。参见[微雪直连及关节说明](https://docs.waveshare.net/RoArm-M3/Introduction/)和[本地 AP 与 ST 显示逻辑](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/wifi_ctrl.h#L50)。

**M3S-WEB-003-AP-02 · 14:50 KST。** 用户报告重启后机械臂屏幕再次显示 `192.0.2.113`，并确认已经停稳、人安全、手机已连机械臂自己的热点。按 ST 记录此读数。根据[原厂示例启动配置](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/wifi_ctrl.h#L466)，启动时加载已保存的 Wi-Fi 模式。若 AP 与 STA 同时启用，屏幕 ST 显示连接路由器的地址，手机通过 AP 访问的地址仍为 `192.168.4.1`。具体路由器租约原因未核实。只更新本地 ST 记录，未连接机械臂、发送命令或改动设备网络。手机网页与告警显示待确认。

### M3S-WEB-003-SIM · 离线对照

沿用 [M3S-WEB-002 的浏览器结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-002/browser-check.json)，不再运行旧书签。官方示例 0.84 中，[角度键按下和松开](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/m3_web_page.h#L322)分开发送，[处理函数](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L1227)分别保留关节状态。切换按键不会清除前一个关节的状态。目标由[连续控制循环](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L1258)生成，活动期间通过[多舵机写入](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L825)同时更新。网页收到状态与关节是否执行是两件事。[运动请求排队](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/http_server.h#L36)，状态通过独立通道推送。[按键函数](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/m3_web_page.h#L1149)未检查队列应答。不能据此断言现场有排队或丢包。

本地用 Python 读取示例文件中角度键与对应的两个 C++ 控制函数。用 `g++ -std=c++17 -O0 -x c++` 在临时目录编译桌面程序，所有输出只写内存，不含硬件驱动。使用固定的模拟反馈，按每个键的按下、处理一轮、松开、空闲次序对照，再组合不同关节的两个键。12 个单键均只改变预期关节的计算目标。120 种不同关节的按键顺序在两次都有松开信号后，均停止更新目标。只省略第一次松开，120 种情况下第二键松开后，下一轮第一个目标仍变化。[离线数据及源码摘要](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-003/offline-result.json)只说明示例逻辑，不代表实际发生率，不模拟驱动器、网络或机械响应。未核实实机固件。本次没有连接设备、打开串口、试动或更改网络设置，Action Adapter 保持锁定。

厂商提及快速连按某些角度键可能因舵机间隙稍微前倾。此描述不足以解释错关节、明显抽动或无输入时的动作。没有证据认定此前的按键同步程序导致故障。优先留存已有页面警告或事发录屏，不为取证重现。异常未解释时按[厂商故障排查](https://docs.waveshare.net/RoArm-M3/FAQ/)联系技术支持或现场合格人员。

## M3S-WEB-002

**M3S-WEB-002-HISTORY · 2026-12-17 14:40 KST。** 手机 Chrome [访问历史](https://support.google.com/chrome/answer/95589?co=GENIE.Platform%3DAndroid&hl=zh-Hans)显示旧测试页 192.168.72.107 和曾访问的 RoArm-M3 地址 192.0.2.113、192.168.4.1。历史条目不能证明页面还在运行，不据此更改当前 ST。若用户已删除[手机书签](https://support.google.com/chrome/answer/188842?co=GENIE.Platform%3DAndroid&hl=zh-Hans)，无需再操作书签。未连接实机。

**M3S-WEB-002-STA-02 · 2026-12-17 14:33 KST。** 用户报告重启后 ST 显示 `192.0.2.163`。[当时的历史二维码](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-002/RoArm-192.0.2.163.png) 已通过本地 OpenCV 解码，只有 `http://192.0.2.163/`。未从电脑访问该地址。下文其他 ST 地址仅供历史参考。独立测试页曾有三个模拟键，14:39 已按要求[删除同步程序及测试页](M3S-PHONE-002.md)。原厂示例含 12 个 AngleCtrl 关节键。未改设备网页或固件。

**M3S-WEB-002-STA-HTTP · 2026-12-17 14:32:25 KST。** 经用户选择 1，从电脑 WSL 使用 Python 直连 HTTPConnection 对 `192.0.2.3` 的主页执行一次 GET 尝试，连接及读取的单次超时设为 5 秒，禁止跟随跳转。结果为 [TimeoutError，耗时 5.011 秒](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-002/http-status-1797485550346169893.json)。没有收到 HTTP 状态行，不推断请求是否到达设备、是否由浏览器或设备触发跳转。未执行脚本、未打开 WebSocket、未发送动作、未向旧地址发包。未做额外重试。WSL 的本地路由指向虚拟网卡，无法据此判断三星手机与机械臂是否同网。[本地示例](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/wifi_ctrl.h#L50)的 ST 行使用已赋值的 localIP，屏幕读数不能单独证实此刻从手机可达。保留电脑同步暂停，核对手机所连网络。

**M3S-WEB-002-STA-URL · 2026-12-17 14:28 KST。** 用户表示手机输入 192.0.2.3 后回到 192.0.2.113。核对[本地示例 0.84 的主页处理函数](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/http_server.h#L17)，该版本根路径返回 200。主页、历史测试页、书签代码均未发现跳往此旧 IP 的指令。手机实际收到的响应、固件版本和网络状态仍需分别验证。不要把手机显示旧地址直接判为固件重定向。已用本地 OpenCV 编码并回读[原厂入口二维码](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-002/RoArm-192.0.2.3.png)，内容精确为 `http://192.0.2.3/`，无端口后缀、书签、参数及控制内容。只适用于设备仍显示这个 STA 地址且手机在同一局域网的情况。旧测试二维码不用。

2026-12-17 14:24 KST。用户指出手机所见网页可能是助手提供的三键测试页。核对 [M3S-PHONE-002 暂停记录](M3S-PHONE-002.md) 与存档，测试区只有 B L、S U、G- UG。测试页只曾用于电脑按键显示，无设备控制接口。当时扫码页改为静态提示，已核对 0 项按钮、0 项脚本。手机中原来打开的三键页可能继续驻留。电脑配对目录未见正式原厂页记录。

- 用户认为按钮不灵。此前按原厂十二键页排查，现优先区分页面。确认所有输入松开且停稳后，关闭测试页与使用过书签的旧页面，以当前 Wi-Fi 在新标签页手动进入原厂主页。连接家里路由器时使用控制板上显示的 STA 地址。M3S-WEB-002-STA 更新于 14:25 KST，用户报告屏幕 ST 显示的新地址为 `http://192.0.2.3/`，旧的 `192.0.2.113` 不再沿用。未从电脑访问新地址，手机连通情况待确认。直接连 RoArm 自建热点时，默认地址为 `http://192.168.4.1/`。[微雪联网方式](https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/)。
- 识别原厂主页看 AngleCtrl 两排各六键。页面上的数字收到反馈后由默认 100 变为小数。能看到按钮或反馈不等于实际响应已恢复。未让用户为诊断试动。没有重新开启电脑同步、相机取样、设备查询或控制。
- 在本地[示例 0.84 网页](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/m3_web_page.h#L322)和归档书签上进行离线核查。[浏览器结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-002/browser-check.json) · [检测代码](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-002/offline-check.cjs) · [离线输入](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-002/offline_fixture.py)。用现有 Playwright 和 Chromium，启动方式为在配置好 NODE_PATH 与 PLAYWRIGHT_BROWSERS_PATH 后运行 `python3 -B offline_fixture.py`。只使用内存页面，所有网络发送均用本地桩替换。六种情况覆盖无脚本、旧记录书签、接收端不可达、请求超时、确认接收及新页面。早期书签的私网判断只在测试副本中模拟。72 次正常点按均得到按下和松开调用，没有发现拦截证据。浏览器也产生了兼容鼠标事件。六种情况下模拟触摸取消时，示例网页均未产生相应的松开调用。此为独立的模拟风险，无法据此诊断手机实况或真机固件。原厂页面及控制板均未修改。

2026-12-17 KST　[一页中文速查](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-001/RoArm-Web-Guide.html)　·　[打印版](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-001/RoArm-Web-Guide.pdf)　·　[安全记录](SAFETY.md)

**断电下落后保持断电。** “通电时能用手摆”在原厂界面对应 `OTHER FUNCTIONS` 第一排左侧的 **Torque OFF**。已核对的原厂示例会在释放前驱动多轴。真机版本未确认，不能把它当成原地松开、急停或断电保护。不要扶着点，也不要为读取姿态专门开机。

### 按键与原厂示例

对照[微雪入门说明](https://docs.waveshare.net/RoArm-M3/Introduction/)、[网页其他功能](https://docs.waveshare.net/RoArm-M3/Advanced-Tutorials/)和项目留存的[原厂示例 0.84](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example)。下列实现仅限该份源码，未在本机按键测试。

| 网页操作 | 对应行为及注意点 | 本地源码行号 |
|---|---|---|
| Torque OFF / ON | OFF 分支先运行 `Move_to_location()`，包含底座、肩、腕、肘和夹爪的动作，再向全组释放扭矩。ON 恢复出力，位置可能改变。松劲后关节可能下落，后续转动指令还可能恢复出力。 | [网页](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/m3_web_page.h#L423) 423–424、1109 起，`json_cmd.h` 192，`uart_ctrl.h` 184，[电机控制](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L123) 123–162 |
| DEFA ON / OFF | ON 降低各关节可用的出力上限，推开后可能回弹。OFF 恢复最大上限。示例腕部两轴复用肘参数，不据此设置独立保护。夹爪出力上限与张开角分开，负载读数不能直接换算成夹持牛顿数。 | `m3_web_page.h` 1090 起，`uart_ctrl.h` 92–100，`RoArm-M3_module.h` 446–482 |
| LED OFF / ON | 控制驱动板灯输出。独立柜顶补光灯带接线未确认。 | `m3_web_page.h` 431–432，`switch_module.h` 91 起 |
| HORIZONTAL / VERTICAL DRAG | 鼠标控制水平 XY 或竖直 YZ 平面，滑条和滚轮可改变第三轴。拖动页 Enter 切换跟随，滑条另有动作入口，主页 Enter 可直接发送输入框内容。 | `m3_web_page.h` 435–436、1525–1679、2048–2205 |
| AngleCtrl / CoordCtrl | 前者选关节，后者控制末端位置、倾角、旋转和夹爪。按下与松开发送不同的持续控制请求，底层可写多个关节。松开鼠标不能保证在途动作立即停止。 | `m3_web_page.h` 316–415、1149 起，`RoArm-M3_module.h` 1227–1454 |
| INIT | 两处调用同一多轴位置函数，目标为前伸姿势。开机另有初始化流程，还可能执行启动任务。折回参考照、开机反馈、网页 INIT 分开记录。 | [网页复位](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/m3_web_page.h#L1123) 1123–1139，`RoArm-M3_module.h` 831 起 |

[原厂扭矩锁与反馈说明](https://www.waveshare.com/wiki/RoArm-M3-S_JSON_Command_Meaning)列出了关节重新使能行为。现场已发生重力下落，防护与常规关机条件按 [PARK-001](SAFETY.md) 执行。

### 单点读取方法存档

**用户已改为[全程记录并用 SmolVLA 旁观](M3S-PHONE-001.md)。** 下方单点流程只作历史参考。

用户指定手机操作、电脑只读末位。既有带电档案有路由器分配的 STA 地址，恢复后可沿用[微雪同一局域网方案](https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/)，以届时的实际地址为准，不改网络设置。[原厂示例](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/http_server.h#L99)将状态用 `ws.textAll` 广播给所有已连接的客户端，动作入口另设。手机和电脑同时在线的实机效果尚未验证。不要求记录整段运动。

等用户说明“摆好了”或同义确认，核实仍通电、已停稳且安全后再单次读取。稳定时将最后一帧记作目标，核验帧与目标分开。异常、超时、断电或不稳定则报告未取得可信末位，不自动重连或回放。不用上次高位、照片推测或重启后的姿态替代。

1. 安全恢复、设备已通电、人员离开、机械臂已停稳后，复用 [read_snapshot](../readonly_state.py#L104) 被动收三帧，核对稳定性与告警。保存原始六轴角、设备 XYZ、倾角和时间。原始夹爪角与项目张开角方向相反，换算为张开角后仍是角度，不能替代指间距离。
2. 原厂推送只有关节、位置、倾角和告警等，不能用它证实扭矩开关状态。示例需另行查询，返回 `torswitchB…G` 开关、`tB…G` 负载与电压。未发送查询。参见 [反馈字段](https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/)、`http_server.h` 99–119 和 `RoArm-M3_module.h` 624–684。
3. [原厂步骤录制](https://www.waveshare.com/wiki/RoArm-M3-S_Step_Recording_and_Reproduction)中的[追加当前姿态](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_advance.h#L92)在这一版只写位置、倾角和速度，缺腕部旋转和夹爪开合。保存六轴到本地即可，无需写控制板的任务文件。读取一个点并不能证明去往它的路径安全。

本项以文件检索和源码逐行核对完成。无实机连接、扭矩切换、复位、录制、回放或网络设置变更。Action Adapter 保持 LOCKED。
