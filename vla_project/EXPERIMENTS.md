## M2-FAST-TRACK-015-016 / M2-016-GOAL-001 · 2026-12-19 KST

已结束。36 条示教，H5 恢复 632 个训练窗口，ABC 1977、D 699、E 577。明显释放主边 3/24。第二轮 CPU 新增 1200 步，D 最佳 800。共同五步 E 历史复评 MAE 第一轮 2.726°、第二轮最佳 2.224°，保持 0.932°。J6 平均误差下降，明显闭合命中 6/14 降至 2/14。颜色未通过，左右方向有信号，不能证明稳定选择。六任务 Bullet 动力学成功 0/21。红球左框展示第 1 次，接近但未触指。运动学对照另计，第一轮 11.27 mm 穿球，第二轮 88.81 mm，均不能视为抓取。现有结果不支持上实机。

存档 F:/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-016/。入口 index.html，报告 reports/report.md，三维回放在页面内，动作专家 checkpoints/step-0800，代码 vla_project/smolvla/m2_016/。旧 M2-015 诊断及 M2-012～014 均保留。

暂停点为完成第二轮离线复评和挑战归档。建议先补充 12 条同场景换指令、明显开合、遮挡少的对照示教，每任务 2 条，保留 F 布局用于未来独立评估。补采、第三轮训练和实机均未启动。Demo V1 FROZEN，Action Adapter LOCKED，CLOUD-PAUSE-001 有效。

---

## CLOSE-001 · Demo V1 Final Archive · 2026-12-08

CLOSE-001 / COMPLETED · DEMO-V1 / FROZEN · NEXT_TASK / CLOSE-002 — English Technical Report

[最终开发及人工实验结果](outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/04_EXPERIMENT_RESULTS.md)

## DEMO-V1-BUGFIX-002 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

EXP-003 最低验收通过。Scene A 红圆柱、Scene B 四物体分别完成抓放并返回 Home。Scene C 拒绝并复位，执行中 Stop 后复位，EXP-001/002 切换和指令解析冒烟通过。

[专项报告及证据](outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-002/REPORT.md)

## DEMO-V1-BUGFIX-001 · FAST-TRACK · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

正常 RViz 专项 A–H 通过。红圆柱三次、蓝球一次、四物体分类和 Scene B 避障均完成。Scene C 拒绝、Stop、Home 复位和旧授权拒绝通过。

[专项报告与证据](outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 / OPT-010 · FINAL-UI-LAYOUT · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

保存 RViz 最终默认比例，扩大任务树名称列，完成六行控制按钮与状态区布局。
默认左、中、右实测 420/822/540 px。保留原视觉、规划和安全逻辑。
完成三实验切换和 EXP-001 蓝球抓放冒烟，复核授权、停止、复位与 ROS 图清理。
开发验收 DEVELOPMENT_VERIFIED。精确暂停点为
PENDING_FINAL_UI_ACCEPTANCE_AND_VIDEO_RECORDING。

[交付报告](outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 / OPT-008–009 · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

OPT-008 将 RViz 左栏由 599 px 缩到 300 px，中央场景由 633 px 增到
932 px。右侧保持 550 px，双预览保持 247 × 170。Qt 超宽内容通过滚动
视口访问，分隔条可拖动，重启恢复布局。视觉及安全授权冒烟通过。
本地版本归档范围为当前版源码、脚本、配置和本轮专属档案。
暂停点为 PENDING_USER_ACCEPTANCE，等待最终人工验收及视频录制。

[交付报告](outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。 DEVELOPMENT_VERIFIED，PENDING_USER_ACCEPTANCE。

EXP-001 四物体通过，EXP-002 四槽与取消/复位证据归档，EXP-003 A/B/C 和额外蓝球避障通过。

[交付报告](outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-VISUAL-CONSISTENCY-001 · 2026-12-06

实验回归和七场景截图已归档。

[本轮报告、证据和暂停点](outputs/VLA-DEMO-001/DEMO-V1-VISUAL-CONSISTENCY-001/REPORT.md)

---

## DEMO-V1-EXTENSION-001 / FAST-TRACK · 2026-12-06

视觉、队列、障碍与控制的最低功能矩阵、实际坐标、规划与 FCL 量测、失败和关停异常，见本轮独立报告和原始证据。既有 ACC、OFFICIAL 和稳定版历史编号保留。

[本轮报告与暂停点](outputs/VLA-DEMO-001/DEMO-V1-EXTENSION-001/REPORT.md)

---

## DAY-CLOSE-20261205 · 当前记录

本次仅归档用户操作和核查历史证据完整性。昨日两份收尾及稳定性归档共 2,183 条 SHA-256 校验通过。

12 月 4 日程序证据保留原判定。DEMO-V1-STABILITY-001 的 T01–T07 通过，T08 因 STALE_VISION 在运动前拒绝，T09–T20 为 NOT_RUN。MoveGroup 与 RViz 关停异常沿用历史记录。该压力复验停在 DEMO-V1-STABILITY-001.7，用户决定停止续跑。今日工程检查限于文件完整性和可见进程，未重跑功能用例。

今日 ACC-004 的 COMPLETED 据用户报告的截图状态登记，属于 Mock 界面结果。ACC-003.8 由用户确认实际试录播放。截图和试录文件本轮未定位。

[当日归档及证据范围](daily_logs/2026-12-05.md)

---

## DAY-CLOSE-20261202 · 当前状态

- PROJECT_STATUS = PAUSED_BY_USER
- LAST_COMPLETED_TECH_REVIEW = PHASE-02 / RECOVERY-005 / 001.5-R.15
- HISTORICAL_SPHERE_LOAD_TRANSFER = BLOCKED
- CYLINDER_DESIGN = DESIGN_UPDATED / NOT_RUN
- GPU_STATUS = GPU_PAUSED_BY_USER
- EFFORT_STATUS = PROPOSED / NOT_AUTHORIZED；Velocity 同样未授权。
- NEXT_TASK = PHASE-02 / 官方尺寸圆柱体建模及位置控制物理抓取诊断。

D01-REV-002 改用直径 20 mm、高 50 mm 的红蓝圆柱体，各一、初始各 10 g，中心距 100 mm。保留一台 RoArm-M3-S、方案 A 平面台 220×340 mm、台面 Z=190 mm、重力 9.81 m/s² 和原接触参数。Scene-001 红左蓝右，Scene-002 蓝左红右。D06-REV-001 将现行正式目标改为物体实际抬升至少 30 mm、连续 3 仿真秒无外部支撑并自然释放。每版各 5 次，至少 4 次成功（80%）。V2 未授权。

本轮仅离线收尾和只读检查。停止开发，等待用户明确恢复指令。禁止自动进入 R.16、001.2 或 PHASE-03。以下原有球体、100 mm、Effort 提议与早期状态均为历史记录。

[现行设计](demo/DECISIONS.md) · [恢复点](demo/NEXT_TASK.md)

---

## PHASE-02-RECOVERY-005 · 2026-12-02

001.5-R.10–R.15 离线技术路线评审完成。现行首次 10 mm 无支撑载荷转移仍为 **BLOCKED**；准确暂停点为 **001.5-R.15 等待用户选择并授权**。优先评估 C（独立 J6 Effort），建议项目自有单轴控制器作为实施候选，已安装 Effort GripperActionController 仅可作为将来有安全监督的空载接口对照。B（位置加接触反馈）为备用。仍保留 D01-REV-001、方案 A 平面台、SeededJTC 与原始机械、夹爪和碰撞几何。J1–J5 继续使用已验收位置轨迹基线。

本轮只做离线审查、计算和归档。未切换控制接口，未启动仿真，未执行 Effort/Velocity、V2、GPU、实机、安装、上传、官方源码修改或 Git commit/push。GPU_PAUSED_BY_USER。001.5-R.16–R.19 已制定但未授权、NOT_RUN。未进入 001.2 或 PHASE-03。

[实验与设计](demo/EXPERIMENTS.md) · [暂停点](demo/NEXT_TASK.md)

## PHASE-02-RECOVERY-004 · 2026-12-02

保持 D01-REV-001、方案 A 平面台面、SeededJTC、官方原始机械结构与 0.6 rad/s J6 稳态/差分保护。001.5-R 历史分析、坐标系修正、空载对照及微量起抬证据已归档。两条空载轨迹代入原相同的手臂目标、时长与 J6 保持值均通过。空世界移去台面与球体，异常范围收敛至带球接触、桌面约束或直接位置写入的耦合，精确归因未定位。

20 mm 加深组历史预夹持的球侧固定/运动压向力约 0.02594/0.01683 N。坐标及符号统一后，两侧竖直合力 −0.00855 N，桌面 +0.10567 N。此时主要由桌面提供承载。保留 10 g 和原摩擦配置。详见新证据 LOAD_MECHANISM.md。

**BLOCKED：首次 10 mm 无支撑载荷转移。** 继续保持 GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码或结构均未在本轮授权。未进入 001.2 与 PHASE-03。

[实验与结果](demo/EXPERIMENTS.md) · [恢复点](demo/NEXT_TASK.md)

## PHASE-02-RECOVERY-003 · 2026-12-02 当前状态

采用 D01-REV-001 方案 A，保护 RECOVERY-002 的 SeededJTC、地面下移 2 mm、定时轨迹和逐物理步速度门控。控制器启动验收结论保留。重新计算的 30、24、20 mm 姿态均在台面通过无接触下探及 ≥1 仿真秒连续双侧接触，其中 30 mm 左右位置均有实测。球体仍由台面支持。

当前 **BLOCKED / 001.4.7 → 001.5 的首次 10 mm 悬空诊断**。首次起抬的 J6 逐物理步差分超限，均确认取消。30 mm 延长起抬至 6.7 仿真秒仍超限。无有效抬升，后续 30/50/100 mm、3 仿真秒保持、自然释放与正式验收尚未执行。没有进入 001.2 或 PHASE-03。

本轮仅本地隔离仿真，保留官方原始夹爪、运动链和碰撞几何。GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码和更换控制路线均不在本轮授权内。

[实验](demo/EXPERIMENTS.md) · [恢复点](demo/NEXT_TASK.md) · [SeededJTC](demo/physics/SEEDED_JTC.md)

## PHASE-02-RECOVERY-002 · 2026-12-02 当前状态

001.4.3-R 启动与低幅轨迹恢复验收通过。项目自有 SeededJTC 在控制器激活时将最新 position state 预填到已借用的 position command，再调用原 JTC。安装的 GazeboSystem、controller_manager 和 JTC 源码及官方 RoArm-M3 结构保持。采用空世界 2 mm 地面修正，在三个独立启动各通过 ≥5 仿真秒稳态，低幅完成和取消回执通过。两种方案 A 完整平面场景均通过独立整机无目标稳态；继续使用 D01-REV-001。现场备用控制路线未启用。

整机稳态和低幅控制的通过范围由证据限定。原 0.4 秒开夹出现原生位置差分超速，两次均确认取消。按物理步差分重新计时后开展接近对照。完整抓取状态见该回合实验档。保持 GPU_PAUSED_BY_USER，未进入 001.2 或 PHASE-03。V2、云端、真实机械臂、安装、上传、Git commit/push、修改官方源码与几何均未授权。

### 物理阶段实际暂停点

001.4.3-R 控制器接管与低幅轨迹通过，001.4.3-R.7 两种方案 A 整机静止通过。后续暂停于 **001.4.7 稳定双侧夹持未通过**。30 mm 左右位置原 0.4 s 开夹均触发速度差分保护并确认取消。按 100 Hz 控制更新与 1 ms 物理步间隔重新计时后，首次 15 mm 预接近在对齐阶段碰球。提高为 35 mm 后，左右两组都完成接近和闭合，J6 约 0.8→0.46 rad、11.686 仿真秒；保持窗口双侧接触均为 0 帧，球分别横移约 11.734 mm 和 11.768 mm，CONTACT_FAIL。24 mm 左位候选完成开夹与高位对齐，下降时固定侧 link5 意外接触球，取消已确认，未闭合。20 mm 候选和摩擦/质量波动试验 NOT_RUN，先解决接近及闭合几何再做下一组。001.5 分段抬升、100 mm、3 秒保持和释放 NOT_RUN。无有效实际抬升，正式验收计数 0。未进入 001.2 或 PHASE-03。

[恢复点](demo/NEXT_TASK.md) · [故障与实验](demo/EXPERIMENTS.md)

## PHASE-02-RECOVERY-001 · 当前状态

平面工作台使用 D01-REV-001。双场景静止、桌面接触、外力脉冲后自由滚动及冷启动复位通过无臂诊断，整机动态净空待验。当前 **BLOCKED / 001.4.3-R**。历史和当前空世界均在 J6 控制器加载前出现启动超速。地面下移 2 mm 后，所采样的早期原生超速消失，控制器接管附近仍出现位置跳变。JTC 激活参考参数对照也未通过。所有试次无 Action 目标，未执行夹持、抬升、保持、释放或视觉。

本轮仅本地 V1 仿真与项目自有代码。GPU_PAUSED_BY_USER 持续有效。保持 V2、云端、实机、安装、外传、Git commit/push 与官方源码、夹爪几何修改权限边界。

[修订记录](demo/DECISIONS.md) · [试验证据](demo/EXPERIMENTS.md) · [恢复点](demo/NEXT_TASK.md)

## VLA-DEMO-001 / PHASE-02 · 2026-12-01 当前状态

PHASE-02 已执行并停在 **BLOCKED · 001.4.3 启动位置控制速率**。001.1.1–001.1.4 已生成独立场景、双球和限位台，双场景无臂静止正对照通过。整机静止与动态干涉验收仍待验证。001.4.1–.2 完成原始碰撞网格和球体几何筛查；001.4.3 的全位置控制启动反馈超速，即使移除工作台和球体仍复现。已停止全部运动诊断，未发送 Action 目标。001.4.4–.7 的动态部分与 001.5.2–.7 均 NOT_RUN，001.5.1 仅完成离线受限姿态计算。未冻结验收配置，未进入 001.2 或 PHASE-03。

本轮用户授权 001.1 → 001.4 → 001.5 的本地 V1 仿真和项目自有代码。保持 GPU_PAUSED_BY_USER，V2、云连接、实机、安装、外部上传、Git commit/push 及修改官方源码/夹爪碰撞几何均未获本轮授权。所有新试验为 DIAGNOSTIC_ONLY。历史 PHASE-01 与之前授权记录保留。

[本地诊断与证据](demo/EXPERIMENTS.md) · [准确恢复点](demo/NEXT_TASK.md)

## VLA-DEMO-001 / PHASE-01 · 2026-12-01 当前状态

PROJECT-PAUSE-002 对本地 Demo V1 的开发暂停已解除。用户正式授权 V1，本轮授权执行范围为 PHASE-01 的本地只读审计及档案更新。D00–D08 已定稿，PHASE-01 已完成，当前停在 PHASE-02（限位工作台与官方夹爪真实物理抓取开发）开始前。V1 的 001.1–001.9 尚未执行；001.10–001.12 待独立授权。VLA-DEV-011 主线仍暂缓。GPU_PAUSED_BY_USER 继续有效。云控制台当前状态未复核。实机未获授权。

本轮禁止安装、启动仿真或控制、连接云端 GPU、修改官方源码、对外上传及 Git commit/push。历史暂停和授权条款见下文。

[最终决策](demo/DECISIONS.md) · [实验与复用审计](demo/EXPERIMENTS.md) · [开发暂停点](demo/NEXT_TASK.md)

以下保留历史条款与记录。

# 实验档案

实验模板包括编号、日期、目标、命令与退出状态、涉及文件、原始输出、结论、状态、问题、下一步。历史实验参见 [ROS2 档案](../archive/learning_records/EXPERIMENTS.md)。

## VLA-001-02 只读环境盘点

2026-11-29。系统、命令发现及 GPU 探测均为只读。下列数字依次对应命令与输出标签，主目录已脱敏。

```bash
# 1
cat /etc/os-release
# 2
python3 --version
# 3
bash -c 'source /opt/ros/humble/setup.bash && printenv ROS_DISTRO'
# 4
lscpu
# 5
free -h
# 6
df -h .
# 7
nvidia-smi
# 8
command -v nvcc conda mamba micromamba uv
# 9
python3 -B - <<'PY'
import importlib.util
for name in ('venv','ensurepip','torch','lerobot','transformers','accelerate','datasets','safetensors'):
    spec = importlib.util.find_spec(name)
    print(name, spec.origin if spec else 'not found')
PY
# 10
for p in "${CONDA_PREFIX:-}" "${VIRTUAL_ENV:-}" ~/miniconda3 ~/anaconda3 ~/miniforge3 ~/mambaforge ~/.conda/envs .venv venv /opt/conda; do if [ -n "$p" ] && [ -d "$p" ]; then ls -d -- "$p"; fi; done
# 11
ls -l -- /dev/dxg /usr/lib/wsl/lib/libcuda.so.1 /usr/lib/wsl/lib/nvidia-smi
# 12
nvidia-smi --version
# 13
python3 -m pip --version
# 14
printf 'CONDA_PREFIX=%s\nVIRTUAL_ENV=%s\n' "${CONDA_PREFIX:-}" "${VIRTUAL_ENV:-}"
```

```text
[1]
PRETTY_NAME="Ubuntu 22.04.5 LTS"
NAME="Ubuntu"
VERSION_ID="22.04"
VERSION="22.04.5 LTS (Jammy Jellyfish)"
VERSION_CODENAME=jammy
ID=ubuntu
ID_LIKE=debian
HOME_URL="https://www.ubuntu.com/"
SUPPORT_URL="https://help.ubuntu.com/"
BUG_REPORT_URL="https://bugs.launchpad.net/ubuntu/"
PRIVACY_POLICY_URL="https://www.ubuntu.com/legal/terms-and-policies/privacy-policy"
UBUNTU_CODENAME=jammy
[exit=0]
[2]
Python 3.10.12
[exit=0]
[3]
humble
[exit=0]
[4]
Architecture:                            x86_64
CPU op-mode(s):                          32-bit, 64-bit
Address sizes:                           39 bits physical, 48 bits virtual
Byte Order:                              Little Endian
CPU(s):                                  16
On-line CPU(s) list:                     0-15
Vendor ID:                               GenuineIntel
Model name:                              12th Gen Intel(R) Core(TM) i5-12500H
CPU family:                              6
Model:                                   154
Thread(s) per core:                      2
Core(s) per socket:                      8
Socket(s):                               1
Stepping:                                3
BogoMIPS:                                6220.82
Flags:                                   fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov pat pse36 clflush mmx fxsr sse sse2 ss ht syscall nx pdpe1gb rdtscp lm constant_tsc rep_good nopl xtopology tsc_reliable nonstop_tsc cpuid tsc_known_freq pni pclmulqdq vmx ssse3 fma cx16 pcid sse4_1 sse4_2 x2apic movbe popcnt tsc_deadline_timer aes xsave avx f16c rdrand hypervisor lahf_lm abm 3dnowprefetch ssbd ibrs ibpb stibp ibrs_enhanced tpr_shadow ept vpid ept_ad fsgsbase tsc_adjust bmi1 avx2 smep bmi2 erms invpcid rdseed adx smap clflushopt clwb sha_ni xsaveopt xsavec xgetbv1 xsaves avx_vnni vnmi umip waitpkg gfni vaes vpclmulqdq rdpid movdiri movdir64b fsrm md_clear serialize ibt flush_l1d arch_capabilities
Virtualization:                          VT-x
Hypervisor vendor:                       Microsoft
Virtualization type:                     full
L1d cache:                               384 KiB (8 instances)
L1i cache:                               256 KiB (8 instances)
L2 cache:                                10 MiB (8 instances)
L3 cache:                                18 MiB (1 instance)
NUMA node(s):                            1
NUMA node0 CPU(s):                       0-15
Vulnerability Gather data sampling:      Not affected
Vulnerability Ghostwrite:                Not affected
Vulnerability Indirect target selection: Not affected
Vulnerability Itlb multihit:             Not affected
Vulnerability L1tf:                      Not affected
Vulnerability Mds:                       Not affected
Vulnerability Meltdown:                  Not affected
Vulnerability Mmio stale data:           Not affected
Vulnerability Old microcode:             Not affected
Vulnerability Reg file data sampling:    Vulnerable: No microcode
Vulnerability Retbleed:                  Mitigation; Enhanced IBRS
Vulnerability Spec rstack overflow:      Not affected
Vulnerability Spec store bypass:         Mitigation; Speculative Store Bypass disabled via prctl
Vulnerability Spectre v1:                Mitigation; usercopy/swapgs barriers and __user pointer sanitization
Vulnerability Spectre v2:                Mitigation; Enhanced / Automatic IBRS; IBPB conditional; PBRSB-eIBRS SW sequence; BHI BHI_DIS_S
Vulnerability Srbds:                     Not affected
Vulnerability Tsa:                       Not affected
Vulnerability Tsx async abort:           Not affected
Vulnerability Vmscape:                   Not affected
[exit=0]
[5]
               total        used        free      shared  buff/cache   available
Mem:           7.6Gi       922Mi       4.1Gi        32Mi       2.6Gi       6.5Gi
Swap:          2.0Gi          0B       2.0Gi
[exit=0]
[6]
Filesystem      Size  Used Avail Use% Mounted on
/dev/sdd       1007G  6.5G  950G   1% ~/roarm_ws
[exit=0]
[7]
Failed to initialize NVML: GPU access blocked by the operating system
Failed to properly shut down NVML: GPU access blocked by the operating system

[exit=255]
[8]
[exit=1]
[9]
venv /usr/lib/python3.10/venv/__init__.py
ensurepip not found
torch not found
lerobot not found
transformers not found
accelerate not found
datasets not found
safetensors not found
[exit=0]
[10]
[exit=0]
[11]
ls: cannot access '/dev/dxg': No such file or directory
-r-xr-xr-x 4 nobody nogroup 175360 Jan 20  2026 /usr/lib/wsl/lib/libcuda.so.1
-r-xr-xr-x 2 nobody nogroup 845304 Jan 20  2026 /usr/lib/wsl/lib/nvidia-smi
[exit=2]
[12]
Failed to initialize NVML: GPU access blocked by the operating system
Failed to properly shut down NVML: GPU access blocked by the operating system

[exit=255]
[13]
pip 22.0.2 from /usr/lib/python3/dist-packages/pip (python 3.10)
[exit=0]
[14]
CONDA_PREFIX=
VIRTUAL_ENV=
[exit=0]
```

盘点已记录，GPU/CUDA 动态支持仍未验证，见 [环境结论](ENVIRONMENT.md)。

## VLA-001 初始化及验收

- VLA-001-01 读取 AGENTS.md 和学习暂停点，用 git status 保存基线。
- VLA-001-03 用 python3 - 创建八个子目录及十五份文档。文件使用 x 模式保护已有内容。
- VLA-001-04 回写四份学习档案并核对项目文件。首次链接检查将源码中的索引语法误识别为链接，限定 Markdown 路径后复核通过。14 份根档案、8 个子目录、1 份报告框架、15 个待完成日程及 7 项风险均通过。本次只读环境盘点中 GPU/CUDA 动态支持未验证。下一任务 VLA-002。

## VLA-002.2 Waveshare LeRobot 获取与兼容性检查

2026-11-29。克隆前确认目标目录不存在。执行 `git clone https://github.com/waveshareteam/lerobot.git ~/lerobot_waveshare`，退出 0。目标与 ROS2 工作空间分离。克隆结束后执行 `git branch --show-current`、`git log -1 --format='%H%n%aI%n%cI%n%s'`、`git remote get-url origin` 和 `git --no-optional-locks status --short --branch`，均退出 0。

- 分支 main，HEAD `39be85cdae8652aff83336e45f18e65693721f92`，origin 为 https://github.com/waveshareteam/lerobot.git。作者和提交时间同为 2025-08-06T13:48:16+08:00，提交说明 Update pyproject.toml。
- 初次轮询时克隆仍在进行，HEAD 尚不可用。克隆结束后分支和提交均可读，工作区干净。
- 使用 `rg --files`、`rg -n`、`nl -ba ... | sed -n ...` 检查布局、配置、数据集、策略工厂、适配器和 CLI 入口。最初尝试现代 src/lerobot 路径及 lerobot/configs/control.py 均未找到，随后定位本提交实际布局 `lerobot/` 和 `lerobot/common/robot_devices/control_configs.py`。检索无命中返回 1。没有检出 Git 跟踪的 requirements 或锁文件。
- 克隆完成后的额外 `git -C ~/lerobot_waveshare ls-remote --heads origin` 退出 128，默认沙箱无法解析 github.com。本地克隆 refs、HEAD 和静态结论可用。两份 Waveshare Wiki 在浏览工具中返回 403，已保留索引。
- 已验证源码与版本证据。Python 环境实际安装、GPU/CUDA、相机、串口、训练和模型推理仍未验证。

### 兼容性对照

| 检查项 | 静态结果及位置 |
| --- | --- |
| Python 与项目版本 | pyproject.toml:22、35，LeRobot 0.1.0，Python >=3.10 |
| PyTorch 与 CUDA | pyproject.toml:64、72–73、100，torch>=2.2.1、torchvision>=0.21.0、opencv-python>=4.9.0，roarm extra 固定 roarm-sdk==0.1.0。README.md:104–116 有 CUDA 示例，当前分支没有锁定 CUDA wheel 版本 |
| 数据集 | lerobot/common/datasets/lerobot_dataset.py:76 为 v2.1，datasets/utils.py:50–57 为 JSONL 元数据、分 episode Parquet、可选 MP4 或 PNG |
| 适配与配置 | lerobot/common/robot_devices/robots/roarm_m3.py:39–59，robots/configs.py:497–535，robots/utils.py:62–63、81–84 |
| Leader/Follower | roarm_m3.py:39–59、123–157、205–242、243–281，同一 SDK 类分别放入角色字典，Leader 读取，同名 Follower 写入；观察者读取 Follower |
| 动作与反馈 | roarm_m3.py:74–85、165–203、243–281，声明 action/state 六维 float32，名称 1–6，发送前转 int32；SDK generate.py:136–157 支持度制读取与写入，顺序 base、shoulder、elbow、wrist、roll、hand |
| 摄像头 | robots/configs.py:518–533 默认 OpenCV laptop=0、phone=2，30 FPS、640×480；roarm_m3.py:62–70、187–201 形成 observation.images.<键> |
| 遥操作、录制、回放 | lerobot/scripts/control_robot.py:229、240、339、367–379 |
| 可视化 | lerobot/scripts/visualize_dataset.py:195、279，visualize_dataset_html.py:390、462 |
| 训练 | lerobot/scripts/train.py:109、286。README.md:101–120 示例为 ACT |
| 推理及评估 | control_robot.py:270 和 README.md:122–143 为录制模式加载实际机器人策略；lerobot/scripts/eval.py:457、470–474 是环境评估 |
| Policy | lerobot/common/policies/factory.py:35–73，有 ACT、pi0、TDMPC、Diffusion、VQ-BeT。无 SmolVLA、pi0.5 注册或源码命中。pi0 extra 声明 transformers>=4.48.0（pyproject.toml:88） |
| 双臂与 Leader 复用 | 支持角色字典和同名 Leader→Follower 遥操作。roarm_m3.py:258–264 未递增 to_idx，第 2 个 Follower 切片为空，且 :74–85 固定六维。无已验证 RoArm 联合控制。相同硬件若能正常提供反馈与受控动作，可按 Follower 角色重新配置，但真实 Leader 供电、固件与驱动能力未验证 |
| Mock | robots/configs.py:535 有 mock 字段，roarm_m3.py:39–59 构造未据此切换 SDK。通用测试有 mock，tests/utils.py:34–36 从 available_robots 构造测试矩阵，lerobot/__init__.py:179 的清单未列 RoArm。禁止把 mock=True 视为串口隔离 |

### 路线决策

采用路线 B。优先用 Waveshare 单臂录制链验证最小样本，再在固定版本的上游 SmolVLA 环境验证数据集格式转换、字段、任务文本、相机映射及离线动作输出。先做软件内往返和离线推理，再决定保留薄桥接还是移植 RoArm 适配器，避免先做大规模移植。ACT 可作为采集和控制基线。pi0 有静态入口，资源与运行兼容性未验证。路径需要以一条样本贯通验收；必要时单独评估上游适配成本。双臂先独立或交替，联合动作须先修复并验证形状、切片和碰撞防护。

默认录制 `push_to_hub=True`（control_configs.py:70，control_robot.py:331–332）。后续获准执行时显式关闭上传，并核对训练配置与跟踪服务。RoarmRobot 构造即实例化 SDK，串口可能早于 connect() 打开。相对动作限幅默认 None（robots/configs.py:503）。硬件验收需另行授权。

源码证据 [项目元数据](https://github.com/waveshareteam/lerobot/blob/39be85cdae8652aff83336e45f18e65693721f92/pyproject.toml#L20-L100)、[RoArm 适配器](https://github.com/waveshareteam/lerobot/blob/39be85cdae8652aff83336e45f18e65693721f92/lerobot/common/robot_devices/robots/roarm_m3.py#L39-L281)、[Policy 工厂](https://github.com/waveshareteam/lerobot/blob/39be85cdae8652aff83336e45f18e65693721f92/lerobot/common/policies/factory.py#L35-L73)、[数据集格式](https://github.com/waveshareteam/lerobot/blob/39be85cdae8652aff83336e45f18e65693721f92/lerobot/common/datasets/lerobot_dataset.py#L76)。

## VLA-002.2-2 远程证据与历史版本核对

本地核对 `git branch --show-current`、`git rev-parse HEAD HEAD:pyproject.toml`、`git hash-object pyproject.toml` 均退出 0。main，HEAD 39be85cdae8652aff83336e45f18e65693721f92；提交树及工作区的 pyproject Blob 同为 20d269343f8a38569fd89044a98767bb5cc9ff02，与用户转述的远程 Blob 完全匹配。远程 HEAD 未提供，匹配范围为该文件。复用现有仓库。

GH-005、GH-006、GH-007 均为用户报告的 ChatGPT GitHub 插件公开读取成功记录。逐编号仓库对应关系未提供，按一组来源登记。用户提供的远程证据：Waveshare pyproject 为 0.1.0、Python >=3.10、torch>=2.2.1、torchvision>=0.21.0、roarm-sdk==0.1.0；factory.py:45–48、53–56 为 ACT、pi0，无原生 SmolVLA；robots/configs.py:497–499 注册 RoArm，README 使用 control_robot.py、train.py、ACT。HF main 快照为 0.7.1、Python >=3.12、torch>=2.7,<2.16.0，有 SmolVLA extra；configuration_smolvla.py:30、42 报告 50 个动作步及 32 维上限。HF main 快照归为用户提供的远程证据。

## VLA-003.1 至 VLA-003.3 环境准备

2026-11-29 至 2026-11-30 本地续接。目标为固定源码、只读 GPU 盘点及创建独立环境。

- VLA-003.1-01 执行 `gh api repos/huggingface/lerobot/git/ref/tags/v0.3.3 --jq '.object | {type,sha}'` 与 `gh api repos/huggingface/lerobot/commits/v0.3.3 --jq '{sha,date:.commit.committer.date}'`。默认访问退出 1，批准后两条均退出 0，tag 直接指向 commit b883328e6c95681ca90a18b102e4ae5e1f91e2bf，时间 2025-08-06T18:29:48Z。
- VLA-003.1-02 `git clone --depth 1 --branch v0.3.3 https://github.com/huggingface/lerobot.git ~/lerobot_v033` 退出 0。`git rev-parse HEAD v0.3.3^{commit}` 和 `git describe --exact-match --tags HEAD` 均退出 0，核对 HEAD、tag 与远程一致。pyproject Blob 为 4696a2ae6e24533c88bd21495ff99337a771b77a。分离 HEAD 干净。
- VLA-003.1-03 `rg -n` 核对上游 pyproject.toml:28、32、77–79、98、122 和 SmolVLA configuration_smolvla.py:25、31、43。Waveshare 及上游数据加载器各在第 76 行定义 v2.1。上游第 105–112 行加载 tasks、episodes 与 episode stats，格式标签一致支持直接尝试，尚无真实样本读回验收。
- VLA-003.2-01 `nvidia-smi` 默认沙箱退出 255，单次批准后退出 0。NVSMI 590.57，驱动 591.86，CUDA 驱动支持上限 13.1，4096 MiB。`nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader` 批准后退出 0，完整型号 NVIDIA GeForce RTX 3050 Ti Laptop GPU。`free -h`、`df -h .` 退出 0，内存 7.6 GiB、可用 6.4 GiB、Swap 2.0 GiB，Linux 工作区文件系统 1007G、已用 6.7G、可用 949G（续接快照）。
- VLA-003.3-02 `env -u PYTHONPATH -u PYTHONHOME /usr/bin/python3 -m venv ~/vla_envs/waveshare ~/vla_envs/smolvla` 退出 0。两边以隔离模式确认 Python 3.10.12、pip 22.0.2 位于各自环境，sys.base_prefix=/usr，user site 禁用且 include-system-site-packages=false。`python -I -m pip check` 均退出 0，仅检查基础包。pip 缓存警告仍出现，未改权限。两边 pip list 仅列 pip 22.0.2 和 setuptools 59.6.0。
- VLA-003.3-03 用环境 Python 的 `-I -` 执行直依赖版本范围比较，退出 0。ffmpeg CLI 不存在，动态库 ABI 后续实测。Humble 与系统 Python 3.10.12 复查退出 0。

依赖完整求解、CUDA 张量、视频解码、episode 读回、模型权重与实际推理均未验证。本地先评估单臂小批量推理，4 GiB 条件下保留 CPU 离线对照；微调规划云端，等待另行授权，尚无付费或上传操作。

## VLA-003.3-04 当日收尾复验

归档日期 2026-11-29。用 `git rev-parse HEAD` 核对 Waveshare，以上游 `git rev-parse HEAD 'v0.3.3^{commit}'` 核对锁定版本；两个工作区状态干净。加载 Humble 与 install/setup.bash，检查 ROS_DISTRO、系统 Python、`ros2 pkg prefix roarm_driver`，退出 0，输出 humble、Python 3.10.12、`~/roarm_ws/install/roarm_driver`。分别用各环境 Python 的 `-I` 检查 sys.executable、sys.prefix、sys.base_prefix 和用户 site，读取 pyvenv.cfg，再用 `-I -m pip --version`、`-I -m pip --no-cache-dir check` 和 `list --format=freeze` 复核，均退出 0。唯有 pip 与 setuptools 基础包。GPU 沿用 VLA-003.2 实测，今天收尾未复跑。结论为**已验证**，完整成果见 [日报](daily_logs/2026-11-29.md)。

## VLA-DEV-001 · DAY-01 工程框架

标准库验收共 29 项，28 通过、0 失败、1 跳过。单臂 MOCK 最后动作六维均 +0.03，双臂左六维 +0.03、右六维 −0.03。均为 mock_unit。实际命令与退出状态见 [DAY-01](daily_logs/2026-11-30.md#vla-dev-001-工程开发)。

## VLA-DEV-002 · DAY-01

ENV-002 执行 29 项测试，28 通过，真实 IPv4 TCP 一项跳过。单臂及双臂 MOCK 均各 3 步。运行检查、官方数据集检查、仅取权重配置的入口分别因缺 torch、NumPy、huggingface_hub 退出 2。见 [DAY-01](daily_logs/2026-11-30.md#vla-dev-002-运行环境建设)。

## VLA-DEV-002.2 · 长期授权后复验

ENV-002：unittest 29 项、28 通过、1 跳过；单臂及双臂 MOCK 各 3 步成功。官方模块、v2.1 数据集、配置下载入口分别缺 torch、numpy、huggingface_hub，均退出 2。见 [DAY-01](daily_logs/2026-11-30.md)。

## VLA-003.4 与 VLA-DEV-002.3–002.8 · 2026-11-30

| 编号 | 目的、命令与实际结果 | 状态 |
| --- | --- | --- |
| VLA-003.4 | `bash scripts/install_runtime.sh local PYTHON SOURCE /tmp/vla-sbx005-install --apply` 从固定 Waveshare 提交生成独立归档，解析并安装 CPU 依赖。退出 0 | 已验证 |
| VLA-DEV-002.3 | `dpkg-query -W ffmpeg libavcodec58 libavformat58 libavutil56` 确认 Ubuntu 包版本。将 wheel 提供的 FFmpeg 放入 ENV-002 的 PATH，实际执行 libsvtav1 单帧编码和 PyAV MPEG-4 往返。退出 0 | 已验证 |
| VLA-DEV-002.4 | `python -B -m scripts.check_runtime` 验证官方 π0 配置和策略类、CPU 张量、OpenCV、RoArm SDK 受限导入和视频。补 pytest 后退出 0 | 已验证 |
| VLA-DEV-002.5 | `python -B -m scripts.check_dataset datasets/SYNTHETIC_TEST_dev002` 用固定 Waveshare 的官方 LeRobotDataset v2.1 写入并读回。1 episode、6 帧、1 Parquet、1 AV1 MP4。另跑 `--images-only`，两次成功运行均退出 0 | 已验证 |
| VLA-DEV-002.6 | 固定 revision 的 config.json 下载、Hub LFS 元数据核对与官方离线配置解析通过。解析输出 `pi0 cpu 50`。真实权重和推理留到 VLA-DEV-003 | 已验证 |
| VLA-DEV-002.7 | `python -I -m pip check`、29 项 unittest 和单臂/双臂 MOCK TCP 各 3 步均退出 0。已记录 133 个包版本 | 已验证 |
| VLA-DEV-002.8 | 归档权限、配置、环境、错误、数据集、测试和下一阶段入口。禁止实机或上传的长期边界仍适用 | 已完成 |

脚本、版本锁、数据集和 π0 配置路径见 [运行环境](RUNTIME_SETUP.md) 和 [数据档案](DATASET.md)。问题和处理见 [错误档案](ERRORS.md)。下一步见 [NEXT_TASK](NEXT_TASK.md)。

版本锁实际重放：在独立工作目录对固定源码以 PIP_CONSTRAINT 进行 dry-run，退出 0。130 个解析包版本全部与锁一致，锁另列出 pip、setuptools 和 wheel。最终视频在独立 Python 进程离线重开并读回第 6 帧，退出 0。ROS2 的 roarm_driver 安装前缀仍可查询。

## VID-001 至 VID-006 · 2026-11-30 · 用户独立 Ubuntu 终端

来源为用户在本轮提供的真实终端摘要。原始终端退出状态与完整命令行未随摘要提供，以下保留原编号、已知命令和用户报告的结果。

| 编号 | 用户终端报告 |
| --- | --- |
| VID-001 | `sudo apt-get install -y ffmpeg`。新增 28 包，下载 49.4 MB、7 秒，新增磁盘占用 82.9 MB。系统路径 `/usr/bin/ffmpeg`，4.4.2-0ubuntu0.22.04.1，支持 libaom-av1、libx264、libx264rgb。缺 libsvtav1，保留该系统版本。 |
| VID-002 至 VID-003 | 架构 x86_64，Jammy 候选 FFmpeg 为 4.4.2，仓库有 SVT-AV1 相关包。Waveshare `video_utils.py` 默认 libsvtav1，含 `-svtav1-params` 和 `fast-decode`。单装 SVT-AV1 库不会改变已有 FFmpeg 的编译能力。 |
| VID-004 第一次 | John Van Sickle 7.0.2，`~/vla_tools/ffmpeg`，39.9 MB、7 秒，MD5 通过。缺 libsvtav1，判定不满足项目默认编码要求。 |
| VID-004 第二次 | BtbN GPL，61.8 MB、3 秒，FFmpeg N-129398-gbfce5ca571-20261129，SVT-AV1 v4.3.0-152-g5fdf6b2f3。工具位于 `/home/robotuser/vla_tools/ffmpeg_btbn/bin/{ffmpeg,ffprobe}`。下载归档本地 SHA256 为 `ecb39b6d8ca4d5abca4726c916a8d69b91b80f0031c2b36915c5f0f7dd6c13a7`。未对照发布者可信校验值。 |
| VID-005 至 VID-006 | BtbN libsvtav1 编码与解码 PASS，`fast-decode=1`、preset 10、CRF 30、yuv420p、320×240、10 FPS、2 秒、实际 20 帧。ffprobe 为 AV1。系统版本保留。preset 10 的视觉伪影警告须在正式采集前重新评估。 |

## VID-007 · Codex 独立验收

- `bash scripts/with_ffmpeg.sh auto|btbn|system COMMAND` 三个配置均退出 0。auto 选 ENV-002 9.0.2 和系统 ffprobe 4.4.2。BtbN 两个命令同为 N-129398-gbfce5ca571-20261129。system 两个命令都来自 /usr/bin。
- 临时 HOME 只放备用路径，auto 退出 0 并选 BtbN。正常 HOME 恢复后仍首选 ENV-002。BtbN 用临时 PATH 单帧测试 `-preset 10 -crf 30 -svtav1-params fast-decode=1` 退出 0，并复现视觉质量警告。
- `sha256sum -c SHA256.local.txt` 退出 0，确认 BtbN 归档符合用户本地记录。该结果未验证发布者来源。
- PyAV 17.1.0 探测 libsvtav1 编码器，使用 libdav1d 读回既有 AV1 6 帧，退出 0。编解码进程使用 wheel 链接库，与外部 FFmpeg 路径无关。
- `bash scripts/with_ffmpeg.sh auto ... -m scripts.check_runtime` 退出 0，PyAV MPEG-4 往返和主用 PATH 验收通过。沿用既有官方视频数据集，未重复创建。

## VLA-DEV-002 最终关闭、002.9 和 003 准备 · 2026-11-30

| 任务 | 本轮结果 | 状态 |
| --- | --- | --- |
| 002 最终关闭 | 沿用上一轮 29/29、两种 MOCK TCP、pip check、130 个解析包和 3 个构建工具的锁及官方 v2.1 视频数据集读回。只核对锁和已有数据，无重复安装。 | 已完成 |
| 002.9 | 6/12 维各两 episode 离线写读，媒体 timestamp 每段从 0 开始。重复时间、采样偏移和跳号被拒，训练入口仍拒绝合成标记。 | 已验证 |
| 003.1、003.4 | 官方 config/策略类与空特征实测；小型 safetensors 严格加载，坏哈希、缺键、多余键、错形状和非法统计均被拒。 | 框架已验证，真实权重待验证 |
| 003.2 | 匿名 API 返回 manual gate，固定文件 HEAD 为 HTTP 401，未使用凭据。离线缓存引用校验已测试。 | 方案已完成，授权缓存待验证 |
| 003.3 | cp310 x86_64 cu126 wheel 索引核实。CUDA 服务启动无 checkpoint 时拒绝。GPU 查询在本地沙箱受限。 | 方案已完成，云端待验证 |
| 003.5、003.6 | 现有回环、错误、超时、重复和断线测试通过；离线 RGB 冒烟输入和 reset 用六维、十二维替身验证。 | 接口已验证，真实推理待验证 |
| 003.7 | 下载前本地检查退出 0，配置、固定权重元数据、约 1.01 TB 空闲确认。严格 readiness 因无授权 tokenizer 缓存和 CUDA/BF16 退出 2。零支出。 | 前置检查框架已验证 |

最终回归使用 ENV-002、清除 PYTHONPATH/PYTHONHOME 并设置离线 Hub/Datasets 后，`python -B -m unittest discover -s tests -v` 退出 0，35/35 通过，0 失败，0 跳过。安装元数据与 133 项版本锁逐项一致，上一轮的锁重放和合成视频验收记录保留。所有 shell 脚本通过 bash -n。ros2-humble 的 HEAD 为 b792457，工作区相对 origin 跟踪分支领先 1；官方源码状态保持干净。

## VLA-DEV-003.8、003.9、004.1、005 · 2026-11-30

| 编号 | 目的及命令 | 退出与输出 | 验收与后续 |
| --- | --- | --- | --- |
| 003.8 | `python -B -m scripts.fetch_pi0 models/pi0_old_8f50aac --plan` 与 `--verify-only` | plan 0，目标/部分缓存均不存在，空闲 1013759127552 B；verify-only 2，缺文件 | 无权重流量；启动需获得独立授权 |
| 003.9 | `python -B -m scripts.check_tokenizer models/tokenizer_cache/hub` | 2，六个候选文件均缺 | 门控准入仍待用户在私有终端完成，无真实 PaliGemma token 或缓存命中 |
| 003.8–003.9 | `python -B -m unittest discover -s tests -p test_acquisition.py -v` | 0，2 项通过，无失败或跳过 | 合成 safetensors 与合成双语 tokenizer 测试通过。验证复用、坏文件拒绝和离线编码，真实模型仍待验收 |
| 004.1 | 公开只读 Runpod 费率、GPU 目录、存储及 CLI 文档 | 核对两款公开参考价和停止/删除行为，未登录账户 | 计划完成；库存、模板、实际报价和带宽留待下单前复核；004.2–004.4 未开始真实 CUDA 和模型实验 |
| 005 | `sed` / `rg` 只读核对 ROS2 驱动、SDK 0.1.0 和项目适配器 | 0。确认静态六通道、rad/degree 转换入口，SDK 构造器打开串口 | 单臂到货清单完成；零点、符号、量程、相机及急停待到货并独立授权 |

涉及脚本、合成回归和档案。云端支出 0 KRW，未创建或计费任何实例或卷。

## VLA-DEV-006 · DAY-01 本地综合验收

验收标准为固定官方源码及环境版本匹配，真实模型仅做文件级校验，MOCK、合成和现场实验分别记录。

| 项目 | 实际命令及退出 | 证据范围 |
| --- | --- | --- |
| VID-001–007 | 历史记录见上。本轮 `with_ffmpeg.sh auto` 内 ffmpeg/libsvtav1 编码两帧，ffprobe 和 ffmpeg 解码退出 0 | ENV-002 FFmpeg，系统 ffprobe 返回 av1,2。BtbN、系统和 John Van Sickle 的历史证据保留，PyAV 与 CLI 区分 |
| 002.9 | `python -B -m unittest discover -s tests -v` 最终退出 0 | 6/12 维两个 episode 的官方 API 读回、中文/英文、媒体时间、单调 sidecar、模拟中断阻断均通过。真实传感器对时待验 |
| 003.1–003.7 | 只读 rg 官方建模/数据 API、项目 policy/control/hardware，退出 0 | 固定配置、224×224 图像 resize、32 内部维度、50 默认 chunk、严格 loader。项目每请求 reset 后取首动作，完整 chunk 连续控制尚未验。真实 CUDA、RoArm 归一化、载入及推理仍待验 |
| 003.9 | Hub SDK whoami 成功，固定受限文件元数据返回 403；check_tokenizer 退出 2 | 支持网页待审批报告，当前没有真实 tokenizer 或许可下载。合成 acquisition 双语、48 长度右 padding、mask、显式截断诊断通过 |
| 004.1 部署与接口准备 | bash -n、cloud_artifacts.sh backup/restore、stop_cloud.sh 指向本地 MOCK，退出 0 | 归档 SHA256 及字节比对通过，MOCK 服务按 SIGTERM 退出 143。AutoDL 实机未执行 |
| 005 | 核对 SDK/ROS2，维护硬件和训练清单 | 静态/准备，未开串口。训练需真实 episode 和 CUDA |
| 工程回归 | `python -B -m unittest discover -s tests -v` 退出 0 | 40/40，0 失败，0 跳过。保留原 29 工程、2 Acquisition 及 9 运行契约测试 |
| 单/双臂模拟 | `python -B -m app --config config/mock.json --steps 3 --loopback tcp` 及 mock_dual.json，均 0 | localhost TCP 6/12 维各完成 3 步。覆盖安全停止、过期、重复、断线、无效报文与大小限制 |
| 环境 | `python -I -m pip check`、AST/JSON/锁核对、`git diff --check`、ROS2 prefix、源码 HEAD check，均 0 | 25 AST、7 JSON、133 实装包一致。Waveshare 和 LeRobot 参考源码干净。ENV-003 的 pip 22.0.2、setuptools 59.6.0 保留 |

第一次综合回归发现新增采样列表未与帧一起追加，38 项执行出现 10 个错误（含 subtest）。补齐后再跑上述 40 项全过。后续为 003.8 文件验收、003.9 门控通过后的离线验证、004.1 AutoDL 实时实例和权限。

## VLA-DEV-003.8 · 完整固定权重已验证 · 2026-11-30


- `env -u PYTHONPATH -u PYTHONHOME HF_HUB_DISABLE_XET=1 HF_HUB_ENABLE_HF_TRANSFER=0 ~/vla_envs/waveshare/bin/python -B -m scripts.fetch_pi0 models/pi0_old_8f50aac --download-weights`。13:43:59 开始，13:53:03.695 文件写完，约 544 秒、25.8 MB/s（按命令时间和 mtime 估算），13:53:19 脚本退出 2。权重传输 1 次，观测到 0 次传输失败、0 次续传，没有下载分片。错误来自完整文件 mmap 触及内存限制，出现于大小及 SHA256 检查之后。
- 修改验收入口使用流式 SHA256 与长度受限的 JSON header 读取，校验 dtype、shape、偏移连续性及 payload 大小，未重下。
- `cmp config/pi0-pre-migration-config.json models/pi0_old_8f50aac/config.json` 退出 0。真实头部有 vision_tower 437、language_model 164、gemma_expert.model 163 个张量，未发现归一化键，原始配置的输入输出 feature 空。必须取得有效 RoArm 统计和绑定并完成云端严格加载。本机没有加载完整模型。
- 修复后 006 回归退出 0，40/40。另运行 `with_ffmpeg.sh auto ... -m scripts.check_runtime` 退出 0，PyAV MPEG-4 往返与 SVT-AV1 能力通过。

文件落盘与低内存完整性验收均通过，003.8 已验证。真实断点续传、真实模型和 GPU 兼容性尚未验证。

## VLA-DEV-007 · 2026-11-30 第二阶段

编号对应见 ARCHITECTURE。MAN-003 保留既有 HTTP 403 及用户 PENDING，本轮未轮询。
执行器为 ENV-002 Python，数据证据为 MOCK/SYNTHETIC，官方源只读。

| 编号 | 实际命令与退出 | 实际验收 |
| --- | --- | --- |
| 007.2 | unittest 集成用例，退出 0 | 旧 ID、过期、单位错误、推理中停机、TCP 超时/断线与双臂部分发送均锁存停止。官方队列调用次数仅使用替身验证 |
| 007.3 | check_hardware --config config/device_calibration.json，退出 0；check_camera_file 既有合成 MP4 --sample sample.png，退出 0 | 无可见串口/摄像头，模板 locked；离线 64×64 RGB、声明/解码 6/6、10 FPS、帧差 0 |
| 007.4 | rehearse outputs/VLA-DEV-007.f5EUGC/leader --mode teleop，退出 0 | 9 周期/9 动作、6D 逆序名称与 rad→degree、正常停止，日志逐项复验符合目标。限位/步幅/非法数据/读断开被拒 |
| 007.5 | check_data_quality datasets/SYNTHETIC_TEST_dev002，退出 0；单元测试实际官方 API，退出 0 | 旧合成视频 1 ep / 6 帧 / 10 FPS / 6D / 64×64，无旧 sidecar。另一个新合成案例试验失败放弃，再保存 1 episode 3 帧，有实际单调 sidecar，可离线读回 |
| 007.6 | train_one_step --preflight，退出 2 | 按预期拒绝未绑定的 checkpoint/数据集、无固定 tokenizer 与无 CUDA。无训练启动、无真实指标 |
| 007.7 | rehearse outputs/VLA-DEV-007.f5EUGC/single 与 dual --width 12，均退出 0 | 各 9 周期/9 动作、4 个 chunk，0 重复。锚点 0/3/6/7。任务切换后旧序列被清空，双臂左右目标各自不同。MOCK 正常 STOPPED |
| 007.8 | 逐行读取三组 cycles.jsonl，退出 0 | MOCK P95 单臂 1.742 ms、双臂 1.522 ms、Leader 0.262 ms。性能为本机整周期测量，空白科研模板已建立 |
| 007.9 | project_backup.sh 与 cloud_artifacts.sh restore、cmp、tar 排除检查，退出 0 | /tmp/vla-007-backup.bLXtDH/source.tgz 185931 B，SHA256 检查 OK；控制器、133 项版本锁、忽略规则比对通过，归档未含模型、视频或数据 |

综合 unittest 退出 0，共 50 通过、0 失败、0 跳过。30 Python AST、8 JSON、shell 验证、133 个安装版本及 pip check 全通过。官方 Waveshare/上游工作树干净，ROS2 b792457 跟踪源码无差异，ENV-003 检查原版本保持。输出目录分别为 outputs/VLA-DEV-007.f5EUGC（最终端到端和综合日志）及 outputs/VLA-DEV-007.gKs9vj（离线视频、质量报告）。本轮云端费用 0 KRW。下一步见 NEXT_TASK。

## VLA-DEV-003.9 · 审核通过后恢复（2026-11-30）


目的为验证门控状态、最小文件缓存、双语编码及固定 π0 文本预处理。仓库 `google/paligemma-3b-pt-224`，revision `35e4f46485b4d07967e7e9935bc3786aad50687c`。此前 403 属于审核通过前的历史结果。本次 HEAD 同时核对了 revision 和文件大小。其余四个候选仅查元数据，分别为 special_tokens_map.json（607 B）、added_tokens.json（24 B）、config.json（1027 B）、tokenizer.model（4264023 B）。

下载路径为 `models/tokenizer_cache/hub/models--google--paligemma-3b-pt-224/snapshots/35e4f46485b4d07967e7e9935bc3786aad50687c/` 下的各文件。

| 文件 | 字节 | SHA256 | SDK 下载加本地校验耗时（秒） |
| --- | ---: | --- | ---: |
| tokenizer.json | 17549604 | `ef6773c135b77b834de1d13c75a4c98ab7a3684ffd602d1831e1f1bf5467c563` | 1.916 |
| tokenizer_config.json | 39968 | `3259402b1d1802e02417d7bff75a889ec61d359d15be6050a957b307c48edbbe` | 0.428 |

| 指令 | 非 padding Token IDs | Mask 1 / 0 数量 |
| --- | --- | --- |
| 抓取红色积木。 | `[2, 238029, 235855, 63862, 237570, 236154, 235362, 108]` | 8 / 40 |
| Pick up the red block. | `[2, 21585, 908, 573, 3118, 3963, 235265, 108]` | 8 / 40 |
| Pick up the red block and put it in the tray. | `[2, 21585, 908, 573, 3118, 3963, 578, 2507, 665, 575, 573, 24655, 235265, 108]` | 14 / 34 |
| 抓取红色积木并放入托盘。 | `[2, 238029, 235855, 63862, 237570, 236154, 236203, 117217, 237815, 237311, 235362, 108]` | 12 / 36 |

GemmaTokenizerFast，pad ID 0，固定源码返回两组 [4, 48] Tensor，ID 为 torch.int64，mask 为 torch.bool。四句去除特殊 token 后逐字解码为原句加一个换行。已经带换行的输入输出一致。官方超长单句保留 363 token，另行显式截断得到相同的前 48 个 token。中文编码验收范围为 tokenizer 和文本预处理，任务执行能力待验证。

SDK 访问及下载退出 0。独立进程设置 HF_HUB_OFFLINE=1、TRANSFORMERS_OFFLINE=1，按固定目录和官方仓库 ID 加载并调用固定源码的 prepare_language，退出 0。将 blobs、snapshots、refs/main 归档并解包到独立缓存后复跑退出 0，除路径外 JSON 完全一致。两次专项均通过。详细命令见 [命令档案](../archive/learning_records/COMMANDS.md)，原始证据见 `outputs/VLA-DEV-003.9/`。

首次 unittest 退出 1（47 通过，3 错误，0 跳过），默认 Hugging Face datasets 缓存路径只读。将 HF_HOME 指向临时可写目录后退出 0（50 通过，0 失败，0 跳过）。ENV-002 pip check 退出 0。Waveshare 与上游 LeRobot 工作树干净且提交一致。ROS2 跟踪源码相对 b792457 无差异，ENV-003 仅 pip 22.0.2 和 setuptools 59.6.0。Git diff --check 退出 0。

验证状态为已验证。涉及 scripts/check_tokenizer.py、上述两个缓存文件及项目档案。此前验收的 π0 权重沿用，真实严格加载和 CUDA 待独立验证。本轮云端支出 0 KRW。下一项云端实验为 VLA-DEV-004.1（实例和费用范围确认，AutoDL 租用暂缓）；获独立授权后，实际 CUDA 验证从 VLA-DEV-004.2 开始。到货线继续 VLA-DEV-005，学习线从 VLA-L01-EXP03.1 恢复。当前无需人工操作。

## VLA-DEV-008 · 真实模型运行前最终本地准备（2026-11-30）

目的为冻结首次真实 GPU 验收顺序，核对固定权重兼容性及 RoArm 部署边界。复用 003.8 的完整 SHA256/文件头、003.9 的真实 tokenizer 与最小缓存、007.1 的六维证据、007 的 50 项基线，以及 004.1/005 的部署和到货档案。新增编号已搜索确认可用。以下命令从项目目录运行，PY 为 ENV-002 的 python。完整输出见 `outputs/VLA-DEV-008/`。

| 编号 | 执行命令、涉及文件及实际输出 | 状态 |
| --- | --- | --- |
| 008.1 | `cmp config/pi0-pre-migration-config.json models/pi0_old_8f50aac/config.json` 退出 0。配置 SHA256 为 `88699a427debc8a23494b4e1ec787acaba9612fde1962e48aeb33fb5e5c517ff`。`"$PY" -B outputs/VLA-DEV-008/static-audit.py` 指定固定源码 PYTHONPATH、可写临时 HF_HOME 与离线变量，退出 0。逐键、shape、dtype 与历史清单一致，777 个 F32 | 静态已验证 |
| 008.2 | 审阅官方 factory/train/normalize 和项目 app/checkpoint.py、app/teleop.py、train_one_step.py。用 `"$PY" -B -` 直接调用 inspect_checkpoint，断言空特征被 RoArm schema 拒绝，测试退出 0。默认 `"$PY" -B -m scripts.load_model --preflight` 按预期退出 2，尚未配置 checkpoint/revision。更新 TRAINING | 准备已完成，训练及部署未验证 |
| 008.3 | `PYTHONPATH="$HOME/lerobot_waveshare" "$PY" -B -m scripts.check_tokenizer models/tokenizer_cache/hub` 退出 0，真实双语 8/8/14/12 token，结果 [4,48]，ID int64、mask bool。空和空白拒绝，48 接受，49/363 拒绝，两文件 SHA256 与 003.9 一致。真实缓存加轻量模型替身通过实际 PI0PolicyAdapter.predict，官方 prepare_language 接受 8/8/48，拒绝空、空白和 49，动作方法仅被调用三次，退出 0，见 adapter-language.log。修改适配器、缓存预检与相关测试 | 已验证 |
| 008.4 | 固定 PYTHONPATH、HF_HUB_CACHE 后运行 `"$PY" -B -m scripts.load_model --base-checkpoint models/pi0_old_8f50aac --source "$HOME/lerobot_waveshare"`，原生 CUDA/BF16 门控退出 2。全部脚本 `bash -n` 通过。临时根下 `cloud_artifacts.sh backup/restore` 与 `cmp` 均 0，恢复文件与原输出逐字相同。更新 DEPLOYMENT | 本地门控与恢复已验证，AutoDL 未验证 |
| 008.5 | 复用 HARDWARE_ONBOARDING 和官方 RoArm 源码。更新到货执行顺序，保留现场入口和实机授权门控。未连接设备 | 方案已完成，现场未验证 |
| 008.6 | 独立可写 HF_HOME、HF_DATASETS_CACHE 与离线变量下，`bash scripts/with_ffmpeg.sh auto "$PY" -B -m unittest discover -s tests -v` 退出 0，50/50，0 失败，0 跳过，4.786 s。三个既有用例维持原覆盖并适配新门控，其中两例增加拒绝断言。ENV-002 `python -I -B -m pip check` 退出 0、133 包与锁逐项一致，ENV-003 `pip list --format=freeze` 退出 0，原 pip 22.0.2/setuptools 59.6.0。两官方仓库 `git rev-parse HEAD` 与 `git status --porcelain` 均 0，提交为固定版本且干净。ROS2 `git diff --exit-code b792457 -- src` 和 `git diff --check` 均 0 | 已验证 |


配置为单观测、224×224 resize/pad、48 token、32 维 state/action 内部宽度、1024 投影宽度、50 步 chunk、10 次去噪、eager、cache 开。原始 features 为空，统计张量 0 个。官方 select_action 要求图像及 action features，按真实宽度裁切并反归一化。本项目原始 base GPU 入口独立验证内部计算；无真实 RoArm 统计时部署保持锁定。固定 loader 默认 strict=false，项目加载强制 strict=true。safetensors 按共享存储处理 alias，再对其余缺键和额外键报错。CUDA 上的实际 strict、混合 dtype、显存峰值、形状及数值有限性待验。训练还需审计全量 metadata 统计与训练子集统计的差异。

问题与处理。首次静态检查命中默认缓存不可写警告，改用临时 HF_HOME 后重跑 0。首次临时版本比对脚本退出 1，改用隔离解释器、规范化包名及明确锁文件后一致，退出 0。没有重新安装、重新下载或重新编译。

下一步为获准后 VLA-DEV-004.2 第 1 阶段。运行前需 004.1 的 AutoDL 决策，当前暂停。硬件走 005/MAN-007。云端支出 0 KRW。

## VLA-DEV-004.1 · Vast.ai 实际验收（2026-11-30 19:56 KST）


本次助手仅进行本地档案与脚本只读核对及进度归档。004.2 项目 venv、BF16、strict、推理均未验证。费用快照约 $0.06，助手本轮新增云端支出 $0。原 50 项本地回归沿用，未重跑。用户预算边界和下一阶段见 [部署](DEPLOYMENT.md)。

## VLA-DEV-004.2 · Vast.ai 停机准备（2026-11-30）

2026-11-30，目的为完成 Vast.ai 停机准备。004.2.1 保留 004.1 用户实测证据，生成 A/D 归档和 A–E 清单。归档 sha256sum -c、tar 恢复、恢复缓存的 check_tokenizer 均退出 0。004.2.2/004.2.3 检查安装与诊断接口，更新 load_model 的保留峰值；bash -n、三个 CLI --help、五轮 CPU/替身显存报告检查均 0。50 项历史基线保留。证据在 outputs/VLA-DEV-004.2/。无实例操作、传输和新增云端支出。下一步见 NEXT_TASK。

## VLA-DEV-004.2.1 · 正式实验门控（2026-11-30）


## SSH-006–008 · 00000000 与正式 GPU 暂停点


## VLA-DEV-004.2.1 · 新预算预检结果（2026-11-30）

新累计上限为 6 h、GPU $10、总额 $15，限继续 00000000。CODEX_VERIFIED：Windows BatchMode SSH 在线，远端 A 24741 B 与哈希匹配，退出 0（4.05 秒）。PowerShell 仅查配置文件与该项目备份文件名，退出 0，配置存在、匹配备份 0。A/D 本地哈希与 A 的 SSH-007 回传对照通过。证据见 vla_project/outputs/VLA-DEV-004.2/budget-preflight/004.2.1.txt。缺少累计时长、费率与最新账单，部署 BLOCKED。已请求用户核实，并在不能立即核账时先停机保留。当前 Inactive 未确认。

## VLA-DEV-004.2 · FAST 实际验收（2026-11-30）

按用户当轮指示跳过等待控制台数据，复用在线 00000000；6 h/$10/$15 上限未调整，实际账单未核实。FAST-001：A 解包、B 干净固定 worktree、D 校验及恢复、独立 Python 3.10.12 venv、68 B 持久化标记完成。FAST-002：固定依赖安装、pip check、CUDA 实算 14、同步后 BF16 矩阵全部 16、FFmpeg/libsvtav1、π0 导入和离线 Tokenizer 已通过。FAST-003：Windows SCP 实测约 0.368 MB/s，按采样估计尚需约 10.55 h，超过累计 6 h 上限。已停止对应 Windows SCP，保留 82378752 B 部分文件。FAST-004 未执行。FAST-005 环境证据和依赖锁回传、SHA256 校验与恢复通过，已请用户控制台 Stop 并保留磁盘，Inactive 待确认。证据见 outputs/VLA-DEV-004.2/fast-20261130/。

## VLA-DEV-004.2.3 · FAST-003B

已登记仅对实例 00000000 的固定 π0 匿名下载授权。旧 SCP 部分文件保留。本地匿名 HEAD 退出 0，302、固定 revision、大小和 LFS SHA256 一致。云端测速与下载暂待启动前控制台状态和剩余窗口确认。证据见 vla_project/outputs/VLA-DEV-004.2/fast-003b/public-head.txt。roarm-sdk 在云端 π0 extra 缺失，按需安装待处理。VLA-DEV-009 外部遥操作与人工接管 DEFERRED。VLA-L01.17.6 暂停。

## VLA-DEV-004.2.3 · FAST-003B/004 实际验收

现有 00000000 环境恢复通过。16 MiB 云端测速退出 0，HTTP 206、3.907 MB/s。固定权重经 SDK 匿名下载 202.44 s，69.18 MB/s，流式 SHA256 与固定哈希一致。真实 strict 一次加载 71.77 s，缺键/额外键均 0，实际共享参数一致。五轮 REAL_MODEL_INFERENCE 输出 float32 [1,50,32]、有限、各 10 次去噪。采样首轮 0.521 s、热轮中位 0.272 s。已回传并本地验证归档。证据见 vla_project/outputs/VLA-DEV-004.2/fast-003b/。停机已请求，Inactive 待确认，累计账单待核。RoArm 实机和六维验收未执行，VLA-DEV-009 DEFERRED，理论继续暂停。

## DAY-01 收尾 · CLOSE-001–006

PERF-001–003 已分编号归档于 [RESULTS](RESULTS.md#day-01--性能验收)。原始 JSON、CSV、下载日志和回传校验沿用 FAST 实验目录。CLOSE 阶段仅做本地档案复核。

## DAY-02.04.1–.9 / DAY-03.01–.08 · 2026-12-01

真实合成 π0 SSH 通信五轮及异常通信验收已验证。探针和转发已结束，实例仍运行。随后完成单臂、双臂、采集与专家训练的到货前准备及三类 MOCK。实际条目、限制和证据见 daily_logs/2026-12-01.md 与 daily_logs/2026-12-02.md。

## VLA-DEV-011.1–.10 · 路线 C

证据在 outputs/VLA-DEV-011/。011.1–.2 的 6/12D 名称、来源、单位和动作语义通过离线测试。011.3–.4 实际 CPU 源码与 Tokenizer 验收，采样、反归一化系数使用 SYNTHETIC_TEST 替身。011.5–.7 用真实本地 Gazebo 与 TCP 测试正常 FIFO、任务切换、错维、断链和主动停止。两路 action 均确认取消。011.8 资源检查 3，空的真实服务配置拒绝启动。011.9 设备枚举未见目标节点，标定无填值。011.10 回归及历史证据校验保存在对应日志。

实际命令：scripts/run_route_c.sh 输出目录、ENV-002 下 unittest discover -s tests -v、scripts.route_c_pi0_probe、scripts.route_c_preflight、scripts.check_hardware。真实服务和 training preflight 仅验证当前锁定的拒绝路径。原 GZ-FAST-009 与 DAY-02.04 清单复核通过。未提交或推送。


## OFFICIAL-007-CLOSE · 2026-12-02 · 用户独立验收

用户于 2026-12-02 明确反馈，已亲自完成官方 RoArm-M3 MTC Pick & Place，独立验收成功。OFFICIAL-007 = PASS / USER_VERIFIED。OFFICIAL-FIRST-001 = COMPLETED。验收证据为用户明确反馈。本条未登记用户独立运行的 Action 日志、截图、具体时刻或 UUID。

项目状态为 PAUSED_BY_USER，GPU 状态为 GPU_PAUSED_BY_USER。OFFICIAL-008 = CANDIDATE / NOT_RUN，是收到明确恢复指令后的候选恢复点。

[验收与复用基线](outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/REPORT.md#official-007-close--2026-12-02--用户独立验收) · [OFFICIAL-008 候选计划](outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/OFFICIAL-007-CLOSE/OFFICIAL-008-PLAN.md)。此前暂停点仍作为历史记录。


## OFFICIAL-008 · 2026-12-02 · 官方 mock 桌面抓放

OFFICIAL-008.1–.6 完成。台面 Z=0.15 m，圆柱初始底面 Z=0.15 m，释放后底面 Z=0.1501001573 m。首次完整执行为 SUCCEEDED / SUCCESS (1)，圆柱仍在绿色台面有效范围内。
OFFICIAL-008.7 的独立验收说明已备，等待用户操作。自动运行停止，GPU_PAUSED_BY_USER。OFFICIAL-007 仍为 PASS / USER_VERIFIED。
[运行及故障证据](outputs/VLA-DEMO-001/OFFICIAL-008/REPORT.md) · [独立验收](outputs/VLA-DEMO-001/OFFICIAL-008/REPRODUCE.md)。


## OFFICIAL-008-CLOSE · 2026-12-02 · 独立验收收尾

OFFICIAL-008 = COMPLETED，OFFICIAL-008.7 = PASS / USER_VERIFIED。用户确认 #2、#3、#6、#7、#8、#9 执行成功。已报告执行成功率 6/6，覆盖率 6/10。#1 仅为 RViz 预览疑似侵入，#4、#5、#10 未验证。

[全部解、Cost、用户观察与冻结基线](outputs/VLA-DEMO-001/OFFICIAL-008-CLOSE/USER-ACCEPTANCE.md) · [OFFICIAL-009 候选计划](outputs/VLA-DEMO-001/OFFICIAL-008-CLOSE/OFFICIAL-009-PLAN.md)。

PAUSED_BY_USER，GPU_PAUSED_BY_USER。OFFICIAL-009 = CANDIDATE / NOT_RUN，等待用户明确授权后从 OFFICIAL-009.1 恢复。


## OFFICIAL-009 · 圆柱体与球体对照计划补充

OFFICIAL-009-A 为圆柱体主线，沿用 OFFICIAL-009.1–.7。新增 OFFICIAL-009-B.1–.7
球体对照候选，先完成 A 再执行 B，建议正式对照每组 5 次独立尝试并纳入失败样本。
OFFICIAL-008 冻结基线和历史 Gazebo 球体物理夹持失败记录保留。
[对照计划与源码核对](outputs/VLA-DEMO-001/OFFICIAL-009-AB-PLAN/PLAN.md)。

仅归档计划，OFFICIAL-009 = CANDIDATE / NOT_RUN。PAUSED_BY_USER，
GPU_PAUSED_BY_USER。等待明确授权后从 OFFICIAL-009.1 恢复。


## OFFICIAL-009-A · 2026-12-02 · 圆柱体安全路径

OFFICIAL-009.1–.6 完成。Mock 首次开发验收及三次独立复验均成功。30 mm 抬升、
放置后沿 world +Z 撤离和任务 Action 均获验证。最小非接触采样净空为 3.547 mm。
离散碰撞检查有分辨率限制，历史 #1 仍为疑似侵入，实际轨迹缺失。
[实验记录](outputs/VLA-DEMO-001/OFFICIAL-009-A/REPORT.md) · [OFFICIAL-009.7 独立验收](outputs/VLA-DEMO-001/OFFICIAL-009-A/REPRODUCE.md)。

已停止自动开发，等待用户独立验收。OFFICIAL-009-B.1–.7 保持 NOT_RUN，
GPU_PAUSED_BY_USER。OFFICIAL-008 基线和历史证据继续保留。


## OFFICIAL-009.7-PREP · 基础版用户独立验收

OFFICIAL-009.1–.6 为 COMPLETED，四轮开发验证保留。OFFICIAL-009.7 为
WAITING_USER_VERIFICATION，尚未独立运行。采用单窗口 RViz 基础版，保留
Motion Planning 与 Motion Planning Tasks。双终端命令、记录器、FK 与关停日志见
[用户教程](outputs/VLA-DEMO-001/OFFICIAL-009.7-PREP/USER-VERIFICATION.md)。新增 [OFFICIAL-009-ERR-XY-001](outputs/VLA-DEMO-001/OFFICIAL-009.7-PREP/OFFICIAL-009-ERR-XY-001.md)，四轮已报告放置
XY 误差均值 26.7745 mm，尚未解决。GPU_PAUSED_BY_USER，OFFICIAL-009-B.1–.7 NOT_RUN。


## OFFICIAL-009.7-RECOVERY-001 · OFFICIAL-009.7-ERR-001

用户现场确认 .7.1 基础版 RViz 双面板、单 MoveGroup 与三个 active 控制器。
.7.2 因用户终端缺少 rg 提前退出，原 observe.jsonl 已有完整关节反馈，未运行抓取。
冻结入口保留。追加入口使用 GNU grep，并区分匹配、无匹配与工具或文件错误。
[新验收流程](outputs/VLA-DEMO-001/OFFICIAL-009.7-RECOVERY-001/USER-VERIFICATION.md)必须使用新证据目录，原用户首次失败记录保留。

OFFICIAL-009.1–.6 COMPLETED，OFFICIAL-009.7 WAITING_USER_VERIFICATION，
OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。等待用户亲自重试。


## OFFICIAL-009-UI-001 · RoArm Task Control

本机 Mock 在同一 RViz 增加五按钮。具有独立管理器、原安全筛选和单 MoveGroup。
已验证真实 GUI 开始与停止，以及三轮服务驱动的抓放与重置。用户最新 OFFICIAL-009.7
原始程序证据通过离线复算，完整抓放视觉确认未明确反馈，历史状态不代签。
[开发与测试报告](outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/REPORT.md) · [用户独立验收](outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/USER-GUIDE.md)。

恢复点 OFFICIAL-009-UI-001.8，自动运行已停止，等待用户亲自操作。
OFFICIAL-009.1–.6 保持 COMPLETED，OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。


## DAY-CLOSE-20261203 · 收尾与暂停

OFFICIAL-007、008 已完成且经用户验收。OFFICIAL-009.1–.6 和 UI-001.1–.7 已完成。OFFICIAL-009.7 程序验收通过，完整抓放视觉确认待明确反馈。 三轮 Mock 抓放与重置、GUI 取消及恢复、回归和失败证据按原实验证据存档。

PAUSED_BY_USER / GPU_PAUSED_BY_USER。恢复点 OFFICIAL-009-UI-001.8，WAITING_USER_VERIFICATION。OFFICIAL-009-B NOT_RUN，XY 专项仍 OPEN。[收尾记录](outputs/VLA-DEMO-001/DAY-CLOSE-20261203/REPORT.md)。

## OFFICIAL-009-UI-001.8-CLOSE · 2026-12-03

用户反馈原文“我已经操作完了，非常完美。”已归档。最新独立运行 `official009-ui-run-RsD3qV` 核实 Plan Task → Check Safety → Start Task 及一轮成功抓放。第二轮、执行中 Stop Task 与 Reset Scene 缺少本次独立记录。 首轮 FK 抬升 30.010291 mm、撤离 30.010624 mm，采样最小净空 5.39405 mm，Action=4、MoveIt=1、home_ok=true。XY 偏差约 11.339 mm。

现行暂停点为 OFFICIAL-009-UI-001.8 · **EVIDENCE_INCOMPLETE / PAUSED_BY_USER**，等待用户下一步指令。OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。XY 放置偏差、异常关停、DDS 权限隔离保持 OPEN。本次确认用户 RViz2 会话仍在运行，进程由用户保留。[独立验收归档](outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-CLOSE/REPORT.md)。

## OFFICIAL-009-UI-001.8-FINAL-CLOSE · 2026-12-03

用户反馈“完成了。”已保存。RsD3qV 确认五按钮、一轮完整抓放、取消及重置重试；第二次启动被取消，仍缺第二轮完整抓放。状态为 EVIDENCE_INCOMPLETE / PAUSED_BY_USER。用户会话仍运行，等待正常关闭。OFFICIAL-009-B.1–.7 NOT_RUN，GPU_PAUSED_BY_USER，UI-002 仅归档方案。[验收归档](outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-FINAL-CLOSE/REPORT.md)。

## OFFICIAL-009-B-FAST-TRACK-001 · 2026-12-03

用户解除圆柱完整用户验收作为球体开发前置门槛。OFFICIAL-009-UI-001.8 仍为 EVIDENCE_INCOMPLETE。B.1–.6 本机 Mock 首次及三轮开发复验通过，一次中断和全部失败证据保留。OFFICIAL-009-B.7 用户入口已准备，等待用户独立验收。正式 A/B 各五轮延期，UI-002 只保留计划，GPU_PAUSED_BY_USER。 四轮安全筛选净空均 5.39405 mm，抬升 30.007285–30.010291 mm、撤离 30.010624 mm，MTC=4/MoveIt=1、home_ok=true，放置终态无附着。最终取消与重置复验通过。[球体开发验收](outputs/VLA-DEMO-001/OFFICIAL-009-B/REPORT.md)。

## OFFICIAL-009-UI-002-FAST-TRACK-001 · 2026-12-04

球体 OFFICIAL-009-B.7 已按 run-JU7cby 登记 COMPLETED / USER_VERIFIED。[球体验收归档](outputs/VLA-DEMO-001/OFFICIAL-009-B.7-CLOSE/REPORT.md)。圆柱 UI-001.8 仍为 EVIDENCE_INCOMPLETE。

UI-002.1–.4 完成，在独立域 96 的同一 RViz、管理器和 Mock 中通过 T01–T14 与四轮交替抓放。UI-002.5 已准备统一入口，当前暂停等待用户独立验收。正式 A/B 延期，GPU_PAUSED_BY_USER。保留 XY 偏差、Reset 偶发超时、关停异常与 DDS 权限问题。[统一实验归档](outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/REPORT.md)。

HUM-030.1–.5 为理论初步学习，HUM-030.6–.10 后续。[学习与实现依据](outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/HUM-030.md)。

## OFFICIAL-010-FAST-TRACK-001 · 2026-12-04

OFFICIAL-009-UI-002.5 = USER_ACCEPTANCE_SKIPPED_BY_USER，UI-002.1–.4
和 T01–T14 开发证据保留。[用户授权记录](outputs/VLA-DEMO-001/OFFICIAL-009-UI-002.5-SKIP/REPORT.md)。

OFFICIAL-010.1–.7 本机 Mock 开发验证完成。Scene 01/02 双物体共存，T01–T12
通过，四轮指定目标抓放与两个连续顺序均已用运行反馈与 CDR 核实。离线非目标碰撞
负例被拒绝，执行期间选择锁定，Stop 后恢复两物体。当前停在 OFFICIAL-010.7，
等待用户下一步指令。正式 A/B 延期，GPU_PAUSED_BY_USER，未进入 OFFICIAL-011。
[实验记录](outputs/VLA-DEMO-001/OFFICIAL-010/REPORT.md)。

## DAY-CLOSE-20261204 · KST 12 月 3 日夜间至 12 月 4 日凌晨

现行状态 PAUSED_BY_USER，暂停在 OFFICIAL-010.7 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-009-UI-001.8 保持 EVIDENCE_INCOMPLETE，OFFICIAL-009-B.7 为 COMPLETED / USER_VERIFIED，UI-002.1–.4 开发通过，UI-002.5 USER_ACCEPTANCE_SKIPPED_BY_USER。OFFICIAL-011 仅登记计划，GPU_PAUSED_BY_USER。[收尾总览](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/SUMMARY.md) · [实验及失败记录](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/EXPERIMENTS.md) · [下一阶段](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/NEXT_TASK.md)。

## OFFICIAL-011-FAST-TRACK-001 · 2026-12-04

规则解析接入已知双物体场景。运行 OFFICIAL-011 矩阵的最终状态为 0，域 98 图为空。
T01–T04 为场景独立抓放，T05、T06 各连续两轮。8 次抓放均有 Action、FK、候选净空、
无附着及非目标位置证据。另有正例 16、负例 20、专项控制检查 6。
索引 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/REPORT.md`。

## OFFICIAL-012-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-011.7 恢复，前一阶段用户独立界面验收仍未执行。采用独立透视软件渲染
和 OpenCV 二维检测。OFFICIAL-012.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
V01–V14 通过，最终证据为
`vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/run-BIFYRb/`。
178 张评分图像、316 次匹配、零漏检、零误检。首轮证据不齐与关停异常已归档。
本轮无运动、实机、Gazebo 或云端 GPU。现停在 OFFICIAL-012.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER，OFFICIAL-013 未启动。

## OFFICIAL-013-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-012.8 COMPLETED / DEVELOPMENT_VERIFIED 恢复。OFFICIAL-013.1–.8
COMPLETED / DEVELOPMENT_VERIFIED。最终 L01–L15 全通过，147 张正式评分图像、
289 个有效世界中心估计、5 个预期 UNKNOWN，漏定位和误定位均为 0。
整体 XY 均值 0.526 mm、RMSE 0.655 mm、P95 1.070 mm、最大 1.235 mm。
实际证据在 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-013/run-AX2ORh/`。
首次失败与修复保存在同阶段 ERRORS.md。VIS-001.1–.8 为工程知识条目，
个人学习进度仍未登记。项目暂停于 OFFICIAL-013.8，PAUSED_BY_USER /
GPU_PAUSED_BY_USER，OFFICIAL-014 未启动。历史独立界面验收状态保留。

## OFFICIAL-014-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-013.8 恢复。OFFICIAL-014.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
合成视觉引导本机 Mock 完成十次指定抓放和 S01–S18；第一、第二连续顺序、独立新位置、
量化误差和安全拒绝记录见 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-014/REPORT.md`。
分批证据、失败和修复记录悉数保留。视觉释放位置使用实际附着变换与具时序的反馈 FK。
最终 ROS 域 101 清空，关停异常及历史用户验收缺项保留。项目暂停于 OFFICIAL-014.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER。DEMO-V1 仅准备计划，未开始最终验收或 π0 推理。

## DAY-CLOSE-20261204-PM · 2026-12-04

用户明确要求下午收尾。OFFICIAL-011.1–.7、012.1–.8、013.1–.8、014.1–.8
保留 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-010–014 共 8,295 项冻结证据
重新核验通过；014 三会话十轮指定抓放及 S01–S18 已离线逐项核实。
保留历史用户验收状态、失败与关停问题。VIS-001.1–.8 与 HUM-030 原编号保留，
工程验证与个人学习分别登记。域 98–101 未发现业务端点；目标状态 UNKNOWN。
暂停点 OFFICIAL-014.8，PAUSED_BY_USER / GPU_PAUSED_BY_USER。
NEXT_TASK 为 DEMO-V1 最终验收准备。最终验收、录制和 π0 VLA 推理未启动。
收尾证据 `vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204-PM/`。


## DEMO-V1-STABILITY-001 · 2026-12-04

从 OFFICIAL-014.8 和下午收尾恢复本机合成视觉 Mock。放置根因、变换和
历史逐轮证据已复算。六组配对开发用例平均放置 XY 从 17.147195 mm 降至
0.167193 mm，最大降至 0.231939 mm。S01–S18 通过，附着 Reset 最终单次输入恢复 READY。
正式同会话 T01–T07 通过，T08 在重新感知处以 STALE_VISION 拒绝，无运动。
T09–T20 NOT_RUN。五次冷启动均 READY，MoveGroup 与 RViz 关停异常保留。
停在 DEMO-V1-STABILITY-001.7 BLOCKED / STALE_VISION_BEFORE_MOTION。
GPU_PAUSED_BY_USER，FRICTION-001 和 Gazebo 暂缓，用户验收状态保留。
证据位于 `vla_project/outputs/VLA-DEMO-001/DEMO-V1-STABILITY-001/`。


## CLOSE-001.VERIFY · Demo V1 补充归档校验 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。
最终视频已完成；固定开发基准为 DEMO-V1-BUGFIX-002 / `ceeda4f440eba004cb675a566b88c5091695d7a4`。成片与完整原片元数据、SHA256及全片软件解码通过，BUGFIX-002 的 6,308 项证据本轮重新校验全部通过。
本条是归档结果，不覆盖原始开发失败、用户验收缺项或个人学习进度。未重跑实验、启动ROS/GPU、上传、提交或push；未修改实验功能及原片。
归档索引：`vla_project/outputs/VLA-DEMO-001/CLOSE-001/`；完整双视频/源码/历史证据归档：`F:\Robot_Videos\Demo_V1\CLOSE-001_Demo_V1_20261208`。最终副本状态以该目录 `VERIFICATION.json` 为准。

EXP-001 Vision-Guided Pick and Place；EXP-002 Automatic Object Sorting；EXP-003 Obstacle Avoidance。前两项本轮不重跑；BUGFIX-002 仅做冒烟。EXP-003 既有最低开发验收为 Scene A 一次、Scene B 四物体分别通过、Scene C 拒绝/复位及 Stop/Reset 通过；不能推断首轮成功率。详见归档 ARCHIVE-REPORT.txt 与 BUGFIX-002 原报告。
