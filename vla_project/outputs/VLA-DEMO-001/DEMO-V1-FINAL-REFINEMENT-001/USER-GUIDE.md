# 用户验收

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

在本机 1920 × 1080 WSL 图形桌面退出旧 Demo，再执行

```bash
cd ~/roarm_ws/vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001
sha256sum -c SHA256SUMS
bash start.bash
```

如果本目录还没有 workspace/install，先运行 `bash build.bash`。
保留启动终端，运行证据写入终端给出的本版本 run-*。退出使用 Ctrl+C。

1. 确认右侧 RGB Image 和 Detection Image 等大并排，图像完整。确认
   Experiment、Scene、Task Command、任务按钮、状态区可用。
2. EXP-001 在 Task Command 依次填写 Pick and place the red sphere.、
   把蓝色球体放到目标区域。、Pick and place the red cylinder.、
   Pick and place the blue cylinder.。每次点 Prepare Task，等待 SAFE，
   核对 Selected Target 后点 Start Task。检查抬升、放置和 Home，
   每件后点 Reset Scene。蓝圆柱用 Scene 02。先以红圆柱指令将该场景的红圆柱搬离，
   再执行蓝圆柱指令。其余三件可在 Scene 01 独立验收。
   准备过程中可查看已获准路径。若安全筛选拒绝候选，可重新 Prepare Task。
3. EXP-002 输入 Sort all objects by color.，Prepare Task 后 Start Task，
   检查四个目标和两色区域。Reset Scene 后再启一轮，在搬运开始时点 Stop Task，
   等待 STOPPED 后 Reset Scene。
4. EXP-003 在 Scene A 用蓝球指令完成一次。切到 Scene B，检查彩色障碍与
   完整轨迹，执行蓝球抓放。切到 Scene C，使用红圆柱指令 Prepare Task，
   检查无执行授权，再 Reset Scene。场景切换时查看两幅预览同步更新。
5. 对照 evidence/ 中原版与新版抬升截图、STL/FK 正侧投影和量测 JSON，
   记录用户观察与截图对应的任务及场景。

## 历史布局 · OPT-008

OPT-008 的启动默认左栏为 300 px。Displays 与 Motion Planning
使用左下标签切换，Motion Planning Tasks 在下方。内容宽于视口时
可水平滚动，也可以拖动左栏与中央场景之间的分隔条。右侧控制区及
两张图像的显示尺寸保留。详见 REPORT.md 与 evidence/opt-008/。

## 最终界面 · OPT-010

在 1920 × 1080 本机桌面执行本目录的 bash start.bash。可用窗口
最大化按钮增大中央区域，拖动左、右分隔条调宽。左侧 Task Tree
可滚动，悬停在阶段名称上查看完整名称。候选解和 Properties 在下方。
右侧按钮共六行，Prepare Task 使用浅绿色。准备完成后以状态区
Safety Status 与 Start Task 的可用状态确认执行许可。
任务录制前按本指南完成三个实验的用户验收。
