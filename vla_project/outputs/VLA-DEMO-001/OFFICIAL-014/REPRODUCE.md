# OFFICIAL-014 · 复现

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-014/build.bash
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-014/run-matrix.bash
```

矩阵入口打印后台 PID 和控制目录，最终退出码在该目录 status。
独立运行证据目录为 run-*，每次生成新目录。可按 runs、swap、continuation、
newpos、safety 或 smoke 复现对应部分。默认域 101，启动前检查空闲。
在 014 目录执行 sha256sum -c acceptance-before.sha256 及 sha256sum -c SHA256SUMS。

恢复复验可用 resume 子集，在独立启动中从 F05 连续组开始，接着做新位置和 S01–S18。
display 子集仅检查 Detect & Localize 与两个图像窗，不发送运动目标。

tail 子集运行统一面板检查、F07/F08 和 S01–S18。最终组合见 matrix-results.json。
