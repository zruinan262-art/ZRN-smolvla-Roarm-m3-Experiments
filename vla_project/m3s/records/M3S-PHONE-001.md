# M3S-PHONE-001 · 三星手机全程示教与 SmolVLA 旁观

2026-12-17 KST　**13:33 用户确认已通电、停稳、手机网页已打开。** 13:33:59 开始[本机只读采集](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k)，13:34:00 首次收到六轴。最新要求为全程记录，替代早先只取末位的安排。手机是唯一动作控制端。电脑读图、被动接收六轴数据、抽样运行模型，保留最后有效读数。动作适配器 LOCKED，不上传、不训练、不回放。

## 2026-12-17 · 首次手机手动入筐与证据范围

**用户确认后续用三星手机夹起并放入上方白筐。** 电脑在收到停手确认后于 13:42:54 结束连续采集，实际成功动作在此之后。较早的预览见红球在筐内，13:50:02 保存的帧 163425 被遮挡，不能作为证据。14:00:24.897 在另一次只读测试中补存 [CAM-001 第 175806 帧工作台选区](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/basket.jpg) 和 [1080p 原图校验信息](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/post-observation/verified-175806/camera.json)。照片确认红球位置。未取得抓起到释放全过程的真实关节与相机配对。没有自动抓放验收或可重放的成功轨迹。

[手机按键与入筐复核页](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/teaching.html)　·　[电脑前段回放](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/index.html)　·　[完整按键表](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/presses.csv)　·　[每键统计](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/buttons-summary.csv)　·　[按键看板删除及历史实验记录](M3S-PHONE-002.md)

### M3S-PHONE-001-OBS · 只读记录

- 连续采集从 13:33:58.907 至 13:42:54.105。10,382 帧 1080p 原图逐帧 SHA-256 一致，采样号缺口 276。532 组原厂反馈，531 组能在主机接收时刻前后 50 ms 内找图。观测中无过流、温度或电压告警。未经分类的 179 条消息不能推算按键。
- [电脑前段明细](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/analysis.json)使用当时证据，未加入后来提供的录屏。正式剪辑从 13:38:56.065 到 13:42:46.988，4,488 帧、230 组反馈。末尾 18 组相同，J1 至 J6 约 [2.02, 3.34, 92.81, −0.09, −0.35, 0.62]°，J6 为张开参考角。这个读数仅对应电脑停采前。后续仍有操作，最新另一次读数见 [14:00 只读测试](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-2az2lky5/review/index.html)。
- WSL 电脑日历时间有回拨。按主机单调时钟找最近相机帧，用相机时间定位回看。保留无法配对的第 289 组，不做关节插值。几何模型在第 377–378、409–415、496–512 组共 26 次显示夹指与桌面重叠，最低估值 −49.5 mm。实物是否触桌未确认，不能把模型值作为压入距离，不可照搬路径。

### M3S-PHONE-001-VIDEO · 手机录屏复核

- 仅分析用户指定视频的控制区。08:13.788、9,615 帧、可变帧率。按 PTS 逐帧读取。三处遮挡已在[裁剪视频](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/phone-keys.mp4)中置黑，保留全部帧的时间戳。抽查 1、22、219、405、488 秒的网页角度数字均相同，因此使用另存的真实六轴反馈。原视频路径不写入报告。
- 从 133 段触点候选与 129 段按钮高亮中，得到 129 次一一对应，另 4 段没有对应高亮的触点碎片未计入。关节键 124 次，INIT 5 次。在可见触点首尾间隔不超过 500 ms 的口径下，短按估计 37 次，超过 500 ms 的有 92 次。11 次位于阈值前后 60 ms，含第 56 次约 499.56 ms，标在表中。第 4 次 B R 后段被遮挡，只能确认至少 590 ms。按键高亮和触点淡出时间都不能当成指令持续时间。
- 用 21 个与同轴前次触摸间隔至少 1.5 秒的按键及实测变化区间估算，录屏起点约为 13:38:37.91 KST，19 个观测区间与该估计相容。时间误差约 1 秒，不能将每个短按与最近一次关节变化视为因果关系。前 69 次落在电脑记录范围，首个 INIT 早于剪辑，后 68 次支持跳转实拍。第 70–129 次共 60 次只见录屏，其中 19 次短按。
- 后段可见 06:36.90 合爪、06:48.20 腕调整、06:56.91 抬肩、07:02.90 起调整底座、08:04.47 张爪、08:09.39 INIT。录屏只证明相应键被触摸，不单独证明抓起时刻、夹持力、移动距离或末位。不可按时长驱动实机。
- 在[本次离线分析目录](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/phone-analysis)内用 PyAV 和 OpenCV 执行 `scan.py` 提取指定视频的亮度和触点。用 `python3 -B analyze.py` 核对时间戳、图像哈希、模型和按钮，再用 `python3 -B publish.py` 生成网页、两份 CSV 与只读视频索引。FFmpeg 只提取按键带，原片未上传。兼容播放器的 WebM 只供显示，原始计数依据为 MP4 的 PTS。[可复核结果](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/button-analysis.json)。

### M3S-PHONE-001-SHADOW · 单摄 SmolVLA

5 份真实图像及六轴配对预测均已核对样本与输入哈希。原记录器提交的 000001 及按变化追加的 100001、100002，再加用户要求追加分析的 200001、200002，共 5 次。静止重复项未计为新预测。使用本地 e5c7ba30、单路 front、正式 ROI [800,4,1088,1055]。每次输出 [1,50,6] 且全部有限。另行进行的启动验证未计入本次预测数。

第 501 至 505 组，实测张开参考角从 79.80° 降至 37.00°。两次诊断的模型第六维分别从 1.06954 降至 0.09165、0.60400 降至 −0.02522。开度已经保持时模型仍给出下降趋势。只作源数据集数值对照，Pro 到 S 映射未经验证。成功后段没有完整输入，未补造动作。未训练，Action Adapter LOCKED，电脑动作命令 0。[预测与对照](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/model-comparison.json)。

## 使用范围（采集前方案）

1. 先解决 [PARK-001](SAFETY.md) 中的失电下落、支撑和收回问题，复核启动扫掠、线束、夹具、停机防护及现场授权。此记录工具无急停能力。上电前没有原厂推送，开机初始化和建立连接之前的动作不能靠网页补录。
3. [电脑采集](../phone_demo.py)复用 CAM-001 1080p、Vision [416,4,1088,1055]、模型正式 ROI [800,4,1088,1055]。完整收到的原始 JPEG 串写到 frames.mjpg，在 frames.jsonl 留原序号、时间、偏移、长度、SHA256、红球候选、亮度和像素变化。用 states.jsonl 保存每个有效六轴样本、位置、倾角和告警。保留摄像头漏帧计数。辅助回复只存类型和时刻。仅用主机接收时间差不超过 50 ms 的图像和反馈做配对，曝光同步未验证。既有三帧的实机反馈间隔约 1044、1042 ms，不能填充成逐帧真实六轴。
4. [模型进程](../../smolvla/scripts/m3s_shadow.py)独立运行，本地 e5c7ba30、CPU、单路 Front，使用原始任务与 S SDK 输入开度。只有画面时只运行视觉编码器。六轴及图像配对通过才计算模型预测。一次会话默认抽样一次，最多三次，间隔至少 12 秒。时间预算不影响连续录像。预测为数据集尺度，未做控制映射。波动、短按和遮挡需回看实录。未接入自动控制。
5. 带电记录仅限安全条件与权限恢复后，由项目人员完成。先确认新鲜相机流和当前设备的 STA 地址。在项目目录用 Waveshare 解释器启动 `-B -m m3s.phone_demo`，明确提供 `--observe-sta` 目标地址、`--seconds` 记录上限和 `--budget` 抽样次数。按 CAMERA_RECORDING 和 PASSIVE_FEEDBACK_READY 确认两路已就绪后才开始手机示教。出现告警或连接中断会结束观测，不会制动、自动重连或切换扭矩。会话目录下的 STOP 文件仅结束本次记录。结束后用 `python3 -B -m m3s.phone_timeline` 加会话目录及手机导出的 JSON 生成按键时间表。`--offset-ms` 是电脑时钟减手机时钟。图像窗口 ±100 ms，关节窗口 ±550 ms，窗外留空。时钟未校准时关联仅为近似，不能证明动作已执行。见[时间合并源码](../phone_timeline.py)。

## 本轮结果

- [CAM-001 现场帧 192965 的视觉编码](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/check-9rZdR4SZ/000001/prediction.json)形状 [1,64,960]，约 1.07 s。最初单独调用视觉编码时缺少原预处理的 front→camera1 名称转换，已读取本地映射修复。
- [历史图像与六轴的完整预测](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/check-9rZdR4SZ/000002/prediction.json)使用 v1-observation.0afvnkbj，主机读数差 12.83 ms。一次前向约 5.50 s，输出 [1,50,6]，全部有限。没有把旧六轴与现场图像混配。模型动作语义与跨型号映射仍沿用 [V1.4 未通过结论](../../smolvla/records/VLA-M3S-V1.4.md)。
- 首次联合采集的 Python 3.10 路径污染了 3.12 进程，使用 `-E` 隔离环境后，[4 秒联合采集](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/camera-check-ztfwyuun/summary.json)得到 72 帧、5 个采样序号缺口和 [1 次视觉编码](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/camera-check-ztfwyuun/000001/prediction.json)。将像素检测改成半尺寸解码及凸包形状筛选，原图和模型输入保持原分辨率。[3 秒采集检查](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/camera-check-16db_w7c/summary.json)收 57 帧、0 个序号缺口，57 帧有红色候选。两次录像共 129 帧的索引及 SHA256 一致。期间出现过蓝球和绿球，现场可变，不能套用旧路径。
- 本地运行 `PYTHONPATH=/usr/lib/python3/dist-packages ~/vla_envs/waveshare/bin/python -B -m unittest -v m3s.test_phone_demo`，五项通过，含告警、源身份、异常值、时差和按键匹配。在 Node 模拟 DOM 上验证导出的书签按下/松开、过滤、脱敏、本地保存。无三星实机联测，无设备连接或控制。
