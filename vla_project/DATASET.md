# 数据集

待完成。逐次记录任务指令、相机、关节状态与动作、时间基准、同步误差、失败样本、划分、版本及脱敏状态。

## VLA-002.2 静态兼容性记录

当前分支写 v2.1，主要为 JSONL 元数据、Parquet、可选 MP4 或图像。单臂动作/状态六维，保留度制、顺序、图像键、FPS、Episode、任务文本和时间戳；上游目标格式以所选版本为准，用最小样本验证转换。录制默认上传，执行时显式关闭。

## VLA-002.2-2 远程证据与历史版本核对

Waveshare 的 lerobot/common/datasets/lerobot_dataset.py:76 为 v2.1，:753–754 由 task_index 还原 task，:811 默认用 frame_index/FPS 生成时间戳。utils.py:69–75 定义 timestamp、frame_index、episode_index、index、task_index。roarm_m3.py:62–85、173–203 生成 observation.images.<键>、六维 float32 observation.state 和 action；动作是按 base、shoulder、elbow、wrist、roll、hand 排列的绝对度制目标。roarm_m3.py:153–157 在发送前转 int32，但 :180–203 保存转换前的目标张量；需验证标注和实际下发量化差异、相机时延及动作时序。

优先试上游 v0.3.3 的 v2.1 读回。验收 episode/frame 数、图片、任务文本、时间戳、统计和动作单位。若转 v3.0，只在独立复制样本上运行转换、禁止 Hub 上传并核对读回。v0.4.4 转换器默认上传且会移动或清理工作目录，见 [转换源码](https://github.com/huggingface/lerobot/blob/v0.4.4/src/lerobot/datasets/v30/convert_dataset_v21_to_v30.py#L408-L475)。

## VLA-DEV-002 · DAY-01

新增独立 SYNTHETIC_TEST 六维、六帧、一个 episode 的官方 v2.1 验收入口。需安装依赖后核验 Parquet、AV1 视频、完整 task、采样时间戳与统计量。当前无正式样本输出。

## VLA-DEV-002.5 · 官方 v2.1 合成验收

[datasets/SYNTHETIC_TEST_dev002](datasets/SYNTHETIC_TEST_dev002) 包含显式合成标记、1 episode、6 帧、1 Parquet、1 AV1 MP4、元数据和 episode 统计。PyAV 回读第 4 帧，验证六维 state/action、中文任务、0.3 秒时间戳、3×64×64 RGB 张量及像素值、状态与动作归一化统计。ffprobe 独立确认 AV1、64×64、10 fps、6 帧。图像模式另在临时目录通过。这份数据用于集成测试，训练入口拒绝其合成标记。

## VLA-DEV-002.9 · 生产适配器时间戳

单个 episode 同一 session，帧序号必须连续。采样时间须严格递增，并在首采样定义的固定 FPS 网格内偏差小于半帧。实际采样时间留在录制器内用于预检，不写入官方 timestamp。Waveshare API 按 frame_index / fps 生成时间轴，下一 episode 从 0 重新开始。若以后需要留存真实采样时钟，应按 episode_index 和 frame_index 写独立诊断元数据，再单独验收时钟同步与可恢复性。本轮合成夹具覆盖 6/12 维，各两个 episode，拒绝重复时间、丢序号和超半帧，预检失败未写缓冲。真实硬件采样尚未进行。

## VLA-DEV-002.9 · 采样旁路与中断恢复

生产录制器可附带由调用端在采样时取得的 `time.monotonic_ns()`。同一 episode 必须全部提供或全部省略，并严格递增。提供时用单调差值检验 FPS，否则沿用既有 Unix 差值。官方媒体索引不变。独立 capture_diagnostics 按 episode/frame 保存 Unix 时钟、单调时钟、会话和帧序号。状态、RGB 和遥操作目标须来自同一采样序号，实际设备间漂移、曝光时间和串口延迟到货后实测。

先以 .pending 保存诊断，Waveshare 写完后切换 .jsonl。出现 pending 禁止续写和训练。恢复时备份整个数据集并核对官方 meta/episodes、stats、Parquet、视频、帧数和诊断序号。完整且能离线读回的 episode 才可人工确认并恢复标记；内容不完整时隔离该目录从已验收的副本或新目录继续，不自动修删官方文件。当前覆盖合成中断与拒绝路径，真实掉电恢复仍待验。

## VLA-DEV-007.5 · 采集从启动到离线回放准备

EpisodeCapture 的 WAITING→RECORDING→SAVED/DISCARDED/INTERRUPTED 与既有 DatasetAdapter 分工。采集过程由编排方提供设备和标定版本、实际单调时钟、状态、目标、RGB、任务和会话。人工标记失败需写原因，失败只进 capture_attempts.jsonl；成功才请求写入官方 episode。中断保留既有 .pending 检查，先人工查证恢复或隔离。正式训练仍需独立审阅 accepted_episodes。

check_data_quality 通过官方本地 API 检查 v2.1、episode/frame、FPS 媒体轴、状态和动作宽度、有限值、相机分辨率、任务、动作范围、重复内容及 sidecar。传 --calibration 才额外查限位及步幅。真实工作区、相机/关节同步需现场测量。工具给出可离线复核的 episode 编号和帧数，不驱动硬件。保留既有 SYNTHETIC 数据和 MOCK JSONL 标记。

首批先采一个红色积木入固定托盘的真实 episode 做读回，再收少量试验，约 50 个只作扩展预算参考。使用「抓取红色积木并放入托盘。」或「Pick up the red block and put it in the tray.」，固定方向、单臂、单相机。未做现场采购明细核验。
