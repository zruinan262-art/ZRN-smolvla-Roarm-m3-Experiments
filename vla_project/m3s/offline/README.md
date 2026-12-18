# M3S-OFFLINE-PREP-001 · 下一阶段离线准备

## M3S-002.1-PARK-001 · 关机姿态外形对照

在 `vla_project` 目录运行 `python3 -B -m m3s.offline.park_reference 原图文件路径`。使用与 2026-12-17 12:56:22 相同机位、未经校正和裁切的 CAM-001 原始 1920×1080 图片。程序离线对照[关机参考图](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001/park-reference.png)，输出底座、前臂、夹爪和前伸区域的暗色轮廓交并比。1 代表该区域暗色像素集合完全重合。机位、光照、线束、遮挡都会影响数值。无设备连接或动作，没有自动通过阈值。关节角、支撑、线缆和失电风险须另行确认，见[关机及应急处置](../records/SAFETY.md)。

## 相机内参与外参

WORKSPACE-001.4.3 的固定机位实拍显示，1920×1080 的原图包含 1280×720 已裁掉的物理区域，且场景配准估算的覆盖跨度约为 1.50 倍。已有 720p 内参仅用于其原始模式。

用户决定暂缓补光并授权当前室内光照下的实拍。先退出占用相机的预览，再从工作区根执行下列命令。它复用原 DirectShow 路径请求原生 1920×1080 MJPG，用原分辨率保存棋盘帧，沿用 0.019 m 格宽、模糊和姿态去重规则。用 T 采训练图、V 采独立验证图、Q 结束并拟合。目标至少 20 张有效训练与 5 张验证，训练角点覆盖至少 7 格。输出在 F 盘 `Calibration/CAM-001.7/1080p/capture.*/results`，采用现有的针孔、鱼眼及独立验证报告格式。

```bash
bash vla_project/m3s/camera/cam001_7/capture.sh --1080p
```

CAM-001.8 接收原始全幅图，或与 ROI 配置一致且未缩放的原始裁剪图。使用已实拍验收的 1080p YAML 目录，提供 `--size 1920x1080 --intrinsics-dir RESULTS_DIR`。如果输入已裁剪，再传 `--roi-profile ROI_JSON`，CSV 的 u、v 同样使用该裁剪图像素。程序给角点及验证像素加回 ROI 偏移，使用全幅基准的 K、D，避免重复平移。棋盘相对相机的姿态继续与机械臂基座外参分别验收。棋盘完全可见且具备独立参考点时再执行真实外参。

## 工作空间与关节校准

[简化工作空间](workspace.json) 使用归档的 D1～D5 建立桌面、左右侧壁、后壁和隔板。MoveIt world 的桌面上表面为 Z=0，x 朝后壁，y 朝左侧，z 向上。桌板厚度采用 D7 实测 28 mm，其余壁板暂用 20 mm。基于直接落桌的安装证据，`base_support` 在加载时将官方底座碰撞网格的支撑面与桌面对齐。隔板和所有桌面碰撞对继续参与检测。D6 前沿突出形状、夹具、收纳框、线缆及人员侧边界待测。模型保留官方七个碰撞连杆与 SRDF 默认自碰撞规则。[WORKSPACE-001.5](../records/HARDWARE.md#workspace-0015--安装基准与碰撞几何复核--2026-12-16) · [MoveIt Planning Scene](https://moveit.picknik.ai/humble/doc/examples/planning_scene/planning_scene_tutorial.html)

```bash
bash vla_project/m3s/offline/run_scene_check.sh
```

脚本展开现有 Xacro 并离线构建 MoveIt 检查器。无角度参数时报告默认模型配置并注入障碍验证 link2。可传 6 个模型顺序弧度值做姿态检查，或传首尾各 6 个弧度值，按最大 0.02 rad 的关节插值步长检查整段及两端。返回码 0 代表对应离线检查通过，2 代表限位或碰撞拒绝，其他值表示工具失败。默认姿态自检的退出状态代表注入检查是否按预期检出，实际场景碰撞看输出字段。离散采样只用于离线准备，现场所需连续间隙和批准的速度值待验证。

`--audit-stdin` 批量接受每行六个模型弧度值，对每个样本报告限位、候选 TCP 边界、全连杆碰撞网格最高点、原场景碰撞和额外复查 SRDF 标为 Never 的自碰撞对。常规单点和首尾段检查也拒绝越出候选工作区的姿态。批量返回码 0 表示成功完成检查，判定查看输出。V1 的 `audit_v1.py OBSERVATION_FOLDER` 从归档预测构造区间样本，复用离线门控检查关节限位和诊断速度上限，并按场景配置哈希在原 F 盘观测目录保存报告。

[M3S-002 测量表](m3s-002-measurements.csv) 提供六轴原厂字段与 ROS2 模型顺序。现场获授权后记录零点姿态、正负方向、机械区间及重复性，保留原始弧度、SDK 弧度、模型弧度和实测物理角度。J6 另外记录 5～10 组实际开口。ENV-002 SDK `common.py` 中，M3 的 J6 指令和反馈均做 π−g 转换。原始 Web 读数仍使用固件字段。现场须确认偏置、方向和关节单位后才能生成本机映射。[原厂 JSON 接口](https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/)

原厂 ROS2 驱动订阅 `joint_states` 并调用关节发送接口，构造时开串口。后续应先隔离只读反馈主题与发送链路。URDF 提供模型位置边界，官方 MoveIt YAML 禁用了六轴的速度和加速度限制。现场安全速度与停止行为须由实测确认。原厂 SDK 的 spd 参数不能直接当成 rad/s。

## 断连、主机停止与模块复用

`OfflineGuard` 用调用方提供的经确认限位、速度及单调时钟超时检查主机侧门控。断连、过期或倒退的状态、告警、超限、缺少碰撞检查结果与操作员停止均锁存。以后接入时，使用独立定时检查和单一发送所有者，在故障时阻断发送、清空待发队列并结束会话。恢复须现场检查及新会话显式使能。已下发动作可能继续，固件停止、排队取消、失联与物理断电能力须独立实机验收。

| 既有入口 | 可复用范围与现场依赖 |
|---|---|
| `readonly_state.py` | 保留只读六轴反馈和单调接收时间。既有实测约 1 Hz，适用状态展示和静态核对。采集和运动闭环需要经验证的更高频状态与时钟映射。 |
| `roarm_moveit`、`roarm_description` | 复用模型、SRDF 和 Planning Scene。现场控制前需验证坐标、控制话题隔离、夹爪几何及全路径间隙。 |
| `vla_project/app/teleop.py` | 可复用关节名排序。MockLeaderPolicy 仅适用于离线，真机键盘 GUI 与授权门控待接。 |
| `vla_project/app/control.py` | 可复用动作有效期、关节边界、增量限制和锁存思路。现有 real 路径含 π0 契约，SmolVLA 动作映射保持原锁定状态。 |
| `state_sync.py`、`EpisodeCapture`、`DatasetAdapter` | 可复用同一时钟域匹配、失败回合记录、LeRobot 数据写入。后续同时采集图像、独立真实关节反馈及实际发送目标，按完整 Episode 划分。 |

## 离线复验入口

```bash
PYTHONPATH=vla_project/m3s/camera:vla_project/m3s/camera/cam001_7:vla_project/m3s/camera/cam001_8:vla_project/m3s/offline \
  python3 -B vla_project/m3s/offline/verify_camera_guard.py
```

命令从合成场景生成 1080p 棋盘图、拟合并核对 ROI 外参定位，随后注入各类门控故障。新证据写入 F 盘 `Calibration/CAM-001.7/1080p/synthetic-offline.*`，合成参数以独立来源标记归档。实拍加载器拒绝合成标记。
