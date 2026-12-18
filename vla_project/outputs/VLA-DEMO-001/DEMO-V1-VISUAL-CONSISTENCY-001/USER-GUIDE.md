# Demo V1 视觉一致性版操作指南

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/DEMO-V1-VISUAL-CONSISTENCY-001/start.bash
```

等 READY。RGB Image 和 Detection Image 显示同一时刻、同一尺寸的
原图和标注图。切换和复位后等两幅图同时恢复。可以通过 Detect & Localize
查看四色形状组合的实际检测和坐标。

- EXP-001 选择 Scene 01 或 Scene 02，输入 `Pick and place the red cylinder.`
  或 `把蓝色球体放到目标区域。`。也可选择红色球体或蓝色圆柱。
  点 Prepare Task，等 SAFE，观察青色路径，点 Start Task，等 COMPLETED。
- EXP-002 选择 Scene 01 或 Scene 02，输入 `Sort all objects by color.`
  或 `按颜色分类所有物体。`。准备达到 SAFE 后点击 Start Task 一次。
  左右区域的槽位带 OBJ 编号。等 Completed 4；也可在途中按 Stop Task，
  等 STOPPED 后按 Reset Scene。
- EXP-003 Scene A 正常抓放，Scene B 检查橙色箱体和青色绕行轨迹后显式
  Start。Scene C 使用红圆柱指令并 Prepare，应安全拒绝。按 Reset Scene
  可还原当前布局。

关闭 RViz 或在启动终端按 Ctrl+C 退出。终端会显示实际会话的 Evidence
Directory。当前等待用户亲自进行界面与操作验收。
