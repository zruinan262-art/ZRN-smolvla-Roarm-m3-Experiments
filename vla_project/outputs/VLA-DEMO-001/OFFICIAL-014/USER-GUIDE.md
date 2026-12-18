# OFFICIAL-014 · 本机视觉 Mock

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-014/start.bash
```

界面标明 SYNTHETIC_RENDERED_RGB 和 MOCK KINEMATIC EXECUTION。选择 Scene，
用 Detect & Localize 查看最新检测，用 Parse Command 查看匹配。输入中文或英文，
点 Prepare Task，等待 SAFE 后点 Start Task。RGB 与 Detection 图均来自 ROS 图像话题。
Stop Task 取消运行，确认静止后可 Reset Scene。连续抓放无需重置，但每次均重新感知。

DEMO-V1 可在另行用户验收时按同一流程核对脚本启动、授权前不运动、完整抓放、
非目标保留、Stop 与 Reset，再由用户按安排录制。本次不启动录制或最终验收。
