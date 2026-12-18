# M3S-PHONE-002 · 电脑网页显示三星手机按键

## M3S-PHONE-003-UNPAIR · 2026-12-17 KST · 用户要求取消本次配对

15:55 确认 Windows 接收器在线，已配对，触摸记录未启用，实际按键数为 0。只读核对部署文件与配对存档中的摘要，确认接收端退出时关闭套接字并移除临时快照，配对保存在进程内存中。WSL 回环地址没有该服务，直接调用 Windows PowerShell 提示 `UtilBindVsockAnyPort: socket failed 1`。已告知用户在原看板点“关闭接收端”或在对应命令窗口按 Ctrl+C。

备用入口 [RoArm-Unpair.cmd](/mnt/f/Robot_Experiments/RoArm-Unpair.cmd) 调用[本机关闭工具](../phone_mirror/unpair.py)，先核对 Windows 本机的页面摘要再提交关闭请求，默认 58397 不匹配时只检查指定接收进程的本机监听端口。未向机械臂发送请求，没有删除启动器、历史记录或改动手机 Wi-Fi。已在独立的本机回环端口用临时显示服务校验关闭接口。临时服务未开启手机配对或机械臂连接。

**15:59 KST 已核实本次会话结束。** 15:59:07 观测到 Windows 接收器的活动快照和临时文件同时消失，15:59:11 及归档时再次确认两者未重建。此前约每 0.55 秒更新一次，符合接收端正常退出行为。退出前最后观测到的真实按键数为 0。未直接查看 Windows 进程表或手机浏览器。旧书签如有保留也不构成有效配对。[关闭记录](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-PHONE-003/unpaired-confirmed.json)。

## M3S-PHONE-003 · 2026-12-17 · 重建电脑看板，手机已配对

**M3S-PHONE-003-DESKTOP**　旧版在 14:39 已按用户要求删除，找回的是原展示截图、原厂页面和既有测试资料。按新请求重建[电脑界面](../phone_mirror/dashboard.html)、[本地查看器](../phone_mirror/viewer.py)、[接收器](../phone_mirror/receiver.py)、[触摸记录器](../phone_mirror/sender.js)及[启动入口](../phone_mirror/launch.cmd)。没有恢复旧三键测试页。WSL 直接执行 Windows 程序返回 `UtilBindVsockAnyPort: socket failed 1`。利用已有 Playwright 在临时目录补齐带窗口的 Chromium。用 `python3 -B viewer.py --browser <Chromium>` 打开 WSLg 的本机窗，`xwininfo`、本地 HTTP 及窗口画面均已核对。Windows 原生接收端启动后，初始 WSLg 窗口已退出。两个页面属于同一套显示，关闭 WSLg 窗口不会替 Windows 停止接收。


关闭方法为在 Windows 接收页面点击“关闭接收端”，或在对应窗口按 Ctrl+C。关闭浏览器标签本身可能留下 Windows 接收器。没有自启动或后台定时任务。重新启动时会生成新的临时码。临时本机副本 `current-view.json` 仅包含状态、按键名称、时间、时长和统计，正常退出时移除。不要通过按真机按钮验收，当前存在[末端异常](M3S-WEB-001.md)。


[结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-PHONE-003/loopback.json)显示手机与电脑模拟配对成功。包括一次主动丢弃确认再重发，完成 13 次，短按 12 次、长按 1 次，另有 1 次取消，未重复计数。开关记录器前后模拟请求序列一致。12 个原厂角度键在本次模拟中各出现触摸和兼容鼠标两对按下、松开。模拟触摸取消时仅出现按下。未对设备发送请求。这个结果可用于解释遗漏松开风险，不能证明三星手机当时发生相同路径。设备侧独立异常见[新数据](M3S-WEB-001.md)。

## M3S-PHONE-002-REMOVE · 2026-12-17 14:39 KST · 按用户要求删除同步程序

已核对文件名、路径及 SHA-256 前缀，用 Python 的 `Path.unlink()` 逐项删除项目中 10 个同步源码和专用测试文件，以及 F 盘部署的 9 个文件，包括停用的启动器、手机书签、三键测试页和电脑看板。用 `Path.rmdir()` 移除已空的部署目录，确认路径已不存在。源码目录只保留从本地文件读图、复核和恢复既有记录的 `feedback.py`、`feedback.html`、`recover.py`。未修改原厂固件、Wi-Fi、机械臂状态或示教数据。未重启看板或重新配对。

- **电脑**　当前 WSL 调用 Windows 程序遇到 `UtilBindVsockAnyPort: socket failed 1`。用户在 Windows 重新打开原看板地址 `127.0.0.1:58397` 时，Chrome 报 `ERR_CONNECTION_REFUSED`，当时还保留着旧进程加载页面所需的两个文件，随后一并删除。WSL 的 `ss -lntp` 未见 58397 和 17623 监听，无法据此确认 Windows 上所有进程状态。
- **手机**　14:39 用户表示已在手机浏览器删除，具体条目未说明。14:40 截图为 Chrome 历史记录，不能据此确认“看按键”书签或旧标签的状态。旧标签中的监听随该页关闭而结束。停稳后关闭仍然打开的旧标签，从新标签直接进入设备屏幕当下显示的 ST 地址。未核实手机通信是否已恢复。
- **排查**　原书签向电脑上报触摸，不代理设备请求。14:08:08 建立过配对目录，未见原厂网页的触摸日志。三键页是独立模拟页。现有证据不能判定脚本截断通信。[原厂示例页面校验与离线观察](M3S-WEB-001.md#m3s-web-002)保留。未连接机械臂，未发指令。
- **保留记录**　[最后一次只读状态](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-002/status-141626612159.json)记录了 14:16:24 至 14:16:26 的三组一致读数。无过流、过温和电压告警，仅代表当时情况。[14:00 只读记录](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-2az2lky5/review/index.html)和[此前手机录屏与按键表](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/teaching.html)保留。

### M3S-PHONE-002-PAUSE · 14:19 KST · 历史状态

用户当时要求先暂停看板，已停用 F 盘启动入口并将扫码页替换为静态提示。14:35 已说明如何退出原看板。14:39 的删除记录取代暂停状态。下方保留历史验收事实，旧版启动与配对步骤已撤下。

## 实际读取与验收

| 时间或编号 | 验证结果 |
|---|---|
| 14:00:02.618 至 14:01:40.143 | 用户要求直接尝试实时读取，单次被动连接已核对的原厂状态推送，电脑同时消费 CAM-001。实测 1,879 帧，采样序号缺口 62，97 组关节反馈均有接收时间差 50 ms 以内的画面。反馈间隔中位数 1.046 s。无设备告警，未保存到其他带类型的回复。无法获得此次手机触摸日志。 |
| M3S-PHONE-002-READ | 底座曾从 2.02° 到 8.09° 再到 15.47°。最后 5 组位置一致，约为 [10.99, 42.98, 90.97, 71.54, −16.35, 47.64]°，第六项是 SDK 张开参考角。最近图像显示夹爪靠近绿球，红球位于上方白筐。该末位不代表当前姿态。 |
| M3S-PHONE-002-INT | 计划上限 180 秒。进程提前返回 143，外部原因未知，无自动重连。按已见 PASSIVE_FEEDBACK_READY 核对设备来源。抽样页面先显示过期，恢复后显示“记录结束”。完整校验 1,879 帧 SHA-256、原始偏移和接收时钟，恢复 [summary.json](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-2az2lky5/summary.json) 和 [匹配表](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-2az2lky5/matches.json)。未分类消息数量未知。 |
| M3S-PHONE-002-WEB | 实测本地浏览器读到了采样号 176791 到 176800 的变化。[只读画面](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-2az2lky5/display/index.html) 现保留历史末帧。双来源浏览器用无动作测试页验证扫码编码、跨地址书签、触摸长按和双击、取消、两指、丢响应重发、掉线复连、无泄露输入文本和无动作转发。8 次完整按键，1 次取消。当时未验证三星手机正式页面的触摸同步。 |
| M3S-PHONE-002-COUNT | 将上一段视频的 129 次触摸时间作为内存事件重复传入统计函数。13 个键的总数和短按数均与录屏分析一致，未发任何网络请求。六项接收端单测及单独的采集中断测试通过。 |

## 复核命令与范围

| 本地操作 | 用途和边界 |
|---|---|
| `python3 -B -m m3s.phone_mirror.recover <会话目录> --passive-ready-seen` | 仅在 143 异常中断、原摘要缺失、诊断预算为零且已实际看到地址确认日志时恢复一次。本次已完成。 |
| `python3 -B m3s/phone_mirror/feedback.py <会话目录>` | 从本次已有本地记录生成临时只读页。相机与关节分别显示最后时刻，超过时间阈值就标记过期。不会打开设备。 |
| Waveshare Python 的 `-B -m unittest m3s.test_phone_demo.TestRecorderEnd` | 用模拟回调验证 WSL 采集处理 SIGTERM 时写入中断标识和匹配索引。硬终止和断电仍可能导致缺口。 |
