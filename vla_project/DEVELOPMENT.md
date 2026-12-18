# VLA-DEV-001 工程模块索引与验收

固定 Waveshare LeRobot 0.1.0 提交 `39be85cdae8652aff83336e45f18e65693721f92`。
下表 W 指 `/home/robotuser/lerobot_waveshare`，R 指 `W/lerobot/common/robot_devices`，
P 指 `W/lerobot/common/policies/pi0`，D 指 `W/lerobot/common/datasets`。

A = 已实现且测试通过。B = 已实现但真运行待执行。C = 依赖或权重阻塞。D = 需真实硬件。

| 编号 | 项目模块 | 官方复用依据及状态 |
| --- | --- | --- |
| VLA-DEV-001.1 | `app/__main__.py`，`config/*.json` | 项目入口，默认单臂 MOCK。配置 JSON 使用标准库。A |
| VLA-DEV-001.2 | `app/hardware.py` | SDK 导入和构造参照 R/robots/roarm_m3.py:14、39–44。读、写、断开分别参照 :205–225、276–279、287–299。项目直接按设备调用同一 SDK，以已排序的六维切片避开 :258–264 的空切片。MOCK 与真实门控替身 A，SDK 实际 I/O D。 |
| VLA-DEV-001.3 | `app/hardware.py`、`app/observation.py` | 相机参考 R/cameras/opencv.py:289–357、362–397，观测键参考 R/robots/roarm_m3.py:205–241。R/control_utils.py:104–126 对应 HWC 到 BCHW 及像素除 255，P/modeling_pi0.py:381–399 要求按批的 task。替身 A，相机 D。 |
| VLA-DEV-001.4 | `app/policy.py` | P/modeling_pi0.py:221–301 调用原有类、reset、select_action、state/actions 归一化与还原。W/lerobot/common/policies/pretrained.py:77–150 对应本地严格权重加载。MOCK 和模型替身 A，真实 torch、tokenizer 与权重 C。 |
| VLA-DEV-001.5 | `app/control.py` | R/robots/roarm_m3.py:19–36、243–281 作为相对目标限制的源码依据。项目增加校准转换、双臂分段、会话、时效、急停和一次性下发许可。A，SDK 实际运动与超时 D。 |
| VLA-DEV-001.6 | `app/transport.py`、`scripts/policy_server.py` | 评估 R/robots/lekiwi_remote.py:27–35、147–148、208 的 ZeroMQ 命令与观测分离。ENV-002 未发现 zmq，现用独立 TCP/JSON 与内存回环。进程内 A，127.0.0.1 TCP B（沙箱 EPERM），云端真实模型 C。 |
| VLA-DEV-001.7 | `app/data.py`、`scripts/train_one_step.py`、`scripts/load_model.py`、`scripts/_pi0.py` | D/lerobot_dataset.py:76、793–839、840–889、993–1017 的 v2.1 create/add_frame/save_episode。训练复用 W/lerobot/scripts/train.py:69–91、109–146、177–216；expert 冻结见 P/paligemma_with_expert.py:185–203，投影见 P/modeling_pi0.py:478–489。MOCK 导出及正式适配器拒绝 MOCK 已测 A，官方写入/读回、真实加载、训练 C。 |
| VLA-DEV-001.8 | `app/configuration.py`、`scripts/check_env.py`、`scripts/check_hardware.py` | 设备模板、检查与准备。R/robots/configs.py:497–535 为厂商配置字段参考。项目保留真实值为 null。设备路径检查 A，现场校准 D。 |
| VLA-DEV-001.9 | `tests/test_engineering.py` | 标准库 unittest，29 项，28 通过、0 失败、1 跳过。真 TCP 项跳过。 |
| VLA-DEV-001.10 | 本索引、`HARDWARE_ONBOARDING.md`、项目档案 | 真实运行待验收项沿用 VLA-SEL 和 VLA-003 编号。A |

## 运行

从 `~/roarm_ws/vla_project` 执行。

```bash
python3 -B -m app --steps 3
python3 -B -m app --config config/mock_dual.json --loopback memory --steps 3
python3 -B -m unittest discover -s tests -v
python3 -B -m scripts.check_hardware --config config/dual_arm.json
~/vla_envs/waveshare/bin/python -B -m scripts.check_env
```

MOCK 可以用 `--mock-output <新文件>` 写出 `project-mock-jsonl-v1`，默认不落盘。
测试生成临时独立样本并读回校验三帧。该格式与 LeRobot 数据集独立。

TCP 验收在允许创建 IPv4 socket 的运行器上执行 `python3 -B -m app --loopback tcp`。
进程内回环使用相同的 JSON 编解码、协议版本和服务会话处理，覆盖连接关闭、错误响应、
超时、过期和会话隔离。TCP 监听固定 IPv4 127.0.0.1。上线前须验收认证、加密、
访问控制、时钟同步、负载及超时策略。真实 SDK 的在途发送不能由软件急停撤回。

配置完成后可使用 ENV-002 或云端等价 venv 执行 `python -B -m scripts.load_model`
和 `python -B -m scripts.train_one_step`，训练须额外显式 `--run`。云端进程入口
为 `python -B -m scripts.policy_server --mode pi0`，仍绑定回环。部署 checkpoint
应填写可信来源的完整 revision，核对配置、权重文件与统计量的对应关系。当前只验收
缺依赖或缺文件的拒绝行为。真实推理每个请求清空原生队列并复用首个动作，以免把旧
chunk 标为当前观测结果。跨请求块重用、动作规划频率与性能列为后续验收事项。

## VLA-DEV-002 · DAY-01

VLA-DEV-002 新增 install_runtime.sh、install_cloud.sh、start_cloud.sh、fetch_pi0.py、check_runtime.py、check_dataset.py；check_env.py 区分 CPU/CUDA。TCP 测试在同一测试项加入双臂、超时、错误和断开。实测 29 项有 28 项通过，TCP 跳过。见 [运行环境说明](RUNTIME_SETUP.md)。

## VLA-DEV-002.2 · 长期授权后复验

长期授权记录已追加。恢复验收仍为 29 项中 28 通过，TCP 因 EPERM 跳过。新增 π0 静态元数据文件，正式运行状态见 [运行环境](RUNTIME_SETUP.md)。

## VID-007、VLA-DEV-002.9、VLA-DEV-003

新增 with_ffmpeg.sh 做进程级选择，cloud_gpu.sh 做显存采样，check_pi0.py 做权重下载前检查，app/checkpoint.py 统一摘要、配置绑定和张量头校验。load_model.py 支持 artifacts 预检、严格加载、显存报告和离线空白 RGB 单步验收。生产适配器改用官方媒体时间轴，并加写前采样预检。回归覆盖时间、六维/十二维、训练合成隔离、tokenizer 缓存、严格张量加载和冒烟输入。真实策略构造、GPU 峰值和实机动作留待后续授权阶段。
