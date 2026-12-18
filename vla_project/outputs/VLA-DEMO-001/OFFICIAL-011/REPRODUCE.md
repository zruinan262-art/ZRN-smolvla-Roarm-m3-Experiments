# OFFICIAL-011 · 重现

从项目根目录执行。build.bash 只构建 OFFICIAL-011 的 overlay。start.bash 启动 Mock。
run-matrix.bash 启动 RViz 与服务端集成测试，返回后台进程 PID 与控制目录。
矩阵最终退出码保存在该目录的 `status`。等待该文件生成，再检查 `console.log` 和实际运行证据。

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/build.bash
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/run-matrix.bash
```

矩阵默认跑完整覆盖。可传入 `parsing`、`runs` 或 `safety` 复现对应子集。
`run-*/development.log` 记录服务请求、判定和无运动断言。
`run-*/audit.jsonl` 基于实际 FK、Action、所选轨迹和 CDR 输出结果。审核退出码见
`run-*/exit-codes.log`。测试每次生成新目录，先前失败和取消证据留在原路径。
在 OFFICIAL-011 目录执行 `sha256sum -c SHA256SUMS` 校验交付文件。
