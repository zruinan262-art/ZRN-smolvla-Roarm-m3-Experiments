# OFFICIAL-011 · 操作

在本机 WSL 图形终端运行下列命令。

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/start.bash
```

右侧 RoArm Task Control 面板选择 Scene 01 或 Scene 02。在 Task Command 输入
`抓取红色圆柱体` 或 `Pick the blue sphere`。Parse Command 显示解析动作、颜色、形状、
匹配对象和场景版本。Prepare Task 可直接从当前文本开始，完成筛选后显示 SAFE。
阅读目标与 Safety Status，再点 Start Task。完成后可用另一条指令抓取尚未放置的物体，
或点 Reset Scene 恢复两个初始对象。执行期间可点 Stop Task，等 STOPPED 后再重置。

手动模式使用 Target Object、Plan Task、Check Safety 和 Start Task。图形终端关闭 RViz
后，查看同一终端打印的 Evidence Directory 与退出码。启动会检查所选 ROS 域空闲。
WSL 环境可在 RViz 进程内复用 Windows 已安装的微软雅黑。无系统字体安装。
