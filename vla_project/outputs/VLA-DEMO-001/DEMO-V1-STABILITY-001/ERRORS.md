# 错误与保留证据

| 证据 | 结果 |
|---|---|
| matrix-a5BFLk | 首次启动先于覆盖层安装完成，预检退出 2。 |
| evidence/build.log | 隔离编译退出 0，WSL 时间戳偏移条目原样保留。 |
| run-JNxA0r | 第一版框架修正仍有计划残差；第三个夹爪目标 ABORTED、stalled，MTC 6、MoveIt −4。 |
| run-Z72not | 第一版有限迭代未产生完整 MTC 解，无运动。 |
| run-b6IZAC | 端点数值达到空间误差要求，但零容差关节边界检查拒绝，未运动。 |
| run-pVCYdc | 圆柱和球体均完成并通过离线审计；RViz 和 MoveGroup 关停仍返回 −11。 |
| run-mrfxhN | F05a 完成，F05b Start 二次感知拒绝，未创建该轮 Action。 |
| matrix-YNVw4Y | 五次启动均 READY，Python 视觉进程均退出 0。五次 RViz −6、MoveGroup −11，ROS 图清空。 |

OFFICIAL-009-ERR-XY-001 编号保留。历史超时、Reset 偶发失败、DDS 身份认证和权限隔离、历史用户验收缺项和正式 A/B 延期继续记录。FRICTION-001 与 Gazebo 物理夹持实验维持用户的延期决定。

run-0S0cCe 在加入逐帧诊断后完成 F05a/F05b、F07/F08，离线审计 0。该会话定位记录出现 352 条 CAMERA_INFO_UNAVAILABLE 和其他帧拒绝。后续接口直接传递已经与图像配对的 CameraInfo，TF 匹配及源时效保持有效。WSL 系统时钟相对单调时钟的后退已实测，见 evidence/clock-audit.json。

run-qOBl41 S01–S18 全部通过，Stop 两次均保存 250 ms 零关节差和 Action 清空。SAFE 旧授权及故意关闭相机的 ERROR Reset 已验证。附着恢复的第一条命令完成安全回程和规划场景解除附着，随后因相机还未收到解除附着事件而拒绝 Reset。原 ERROR、明确重试以及恢复 READY 证据均保留。管理器在已证实回程及 Action 静止后，对该明确相机拒绝做有界等待，不会重复发送前序运动。

附着 Reset 专项中，run-yh3FU4 在启动期间因过短的 500 ms 相机请求超时退出。run-vay6Yg 完成附着止动、回程及解除附着，但相机同步请求超过 500 ms，状态保持 ERROR。代码恢复原 5 秒总窗口，只对相机明确的仍有附着响应进行同步等待。

run-4esaK2 启动及筛选完成后，Start 的约 3 秒感知窗口内有 38 条 TF_UNAVAILABLE_OR_STALE，没有有效定位，授权撤销且无运动。新增独立的同戳相机变换通道，保留 /tf 广播和原时间戳校验。缺 TF 拒绝与附着 Reset 另行专项复验。

最终附着专项 run-J7m6Am 先重验缺 TF 拒绝，再完成单次 Reset。相机告知尚有附着后透明等待 3 次，随后恢复新视觉与 READY。窗口由单调时钟约束在原 5 秒服务预算内，先前回程的运动没有重发。

正式 run-YpeTvV 停在 T08。准备阶段通过并选择候选 1，Start 之前的 0.45 秒视觉保护拒绝陈旧帧，未发送该轮 MTC 或控制器目标。拒绝窗口有 18 个相机发布时戳，没有检测器发布的检测帧。定位器记录 11 次 STALE_IMAGE 和 1 次 STALE_LOCALIZATION。尚未区分图像订阅、标定接收、处理调度和时钟跳变对这一轮的具体贡献。T08 不重试，T09–T20 保留 NOT_RUN。
