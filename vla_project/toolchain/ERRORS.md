# 错误与恢复

- F 盘默认沙箱只读。限定审批后通过指定目录写入软件与报告。
- 初次从现有 shell 运行 pytest 自动加载了 ROS2 launch_testing 并缺少 YAML。独立入口用 `-I` 并关闭自动插件加载，保留原 ROS2 配置。常规退出 0，特意打开预期失败的独立探针退出 1。
- Pinocchio 3.8.0 初次解析到 URDFDOM 6，缺 `liburdfdom_sensor.so.4.0`。仅在 kinematics 环境换为 cmeel-urdfdom 4.0.1、cmeel-tinyxml2 10.0.0。随后 xacro 也需从官方 Humble setup 获得正确 Python 路径。两项均恢复。
- ROS 官方 deb 的 HTTPS 证书名与请求主机不匹配。保留 TLS 验证，改用发布页 SHA256 核验的 PlotJuggler 3.17.2 与 Humble 桥接 AppImage。两份 Ubuntu 依赖下载留下未采用的 .partial 文件，未安装。
- PlotJuggler AppImage 只捆绑 xcb。布局初版的容器名称与上游 `Main Window` 不符，已修正。WSLg 根窗口抓图失败，改用应用窗口。
- 默认沙箱 NVML 返回 255。宿主只读 nvidia-smi 及 nvtop snapshot 返回 0。
- 独立 GitHub 官方端点返回 401。现有 Codex GitHub 连接器的公开文件、仓库及固定提交调用成功。没有更改连接器权限。
- Rerun 原生 Viewer 默认渲染缺 R32Float。限定回环的软件 Vulkan 回退载入 RRD 后遇 WSLg 连接重置。SDK、完整 RRD 与 CLI 重读结果已通过。
- PlotJuggler 实时初次打开了默认 Foxglove 对话框。将启动插件限制为官方 PlotJuggler Bridge 与 ROS2 parser，随后界面收到合成主题。
