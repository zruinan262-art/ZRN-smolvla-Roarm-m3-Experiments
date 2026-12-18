# OFFICIAL-011 · 错误与遗留项

| 记录 | 实际现象 | 修复与证据 |
| --- | --- | --- |
| OFFICIAL-011-ERR-001 | 初始构建脚本向上少回溯一级，找不到主 workspace 的 install/setup.bash，退出 1 | 修正 overlay 到主工作空间的相对路径。保留 build-path-error.log。 |
| OFFICIAL-011-ERR-002 | 首次编译会话因守护进程重启而中断 | 保留 build-daemon-interrupted.log。重新运行隔离构建。 |
| OFFICIAL-011-ERR-003 | SolidPrimitive 的 ROS BoundedVector 不能从私有基类直接转为 std::vector | 通过迭代器显式拷贝几何尺寸。保留 build-bounded-vector-error.log、build-bounded-vector-exit，最终 build-exit 为 0。 |
| OFFICIAL-011-ERR-004 | run-FONJsY 的 RViz 首帧晚于旧 15 秒窗口探测，测试未开始，矩阵退出 1 | 窗口等待改为最多 90 秒，补充 DDS 图就绪重试。WSL 中文字形仅引用既有主机字体。原始启动、关停与测试日志保留。 |
| OFFICIAL-011-ERR-005 | run-FONJsY 在提前关停时 MoveGroup -11、RViz -6 | 关停日志保留，MoveGroup/RViz 上游关停缺陷仍未修复。 |

仍保留历史放置 XY 偏差、控制器偶发超时或中止、Reset 偶发超时、异常关停及 DDS 权限隔离问题。
域与回环限制用于本机实验隔离。正式 A/B、真实夹持及历史 UI-001.8 用户验收缺项继续单列。

OFFICIAL-011-ERR-006。部分离线审计初次读到 observe.jsonl 尾部记录器的关停回溯，
错误地按 JSON 解码，退出 1。审计器现在仅解码带数值时间戳的观测行。
`audit-observer-error.log` 与每个原观察日志保留原文。此修复没有改变采样或验收判据。

OFFICIAL-011-ERR-007。验收会话 run-8f6gkz 完成所有断言后，关停时 MoveGroup 和
RViz2 都退出 -11。完整 launch.log、ROS 日志和进程退出行保留。launch 管线、
测试进程、离线审计和清空图检查均退出 0。关停异常仍开放。
