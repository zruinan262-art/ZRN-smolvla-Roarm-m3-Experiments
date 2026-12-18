# 复现命令

先运行 cd ~/roarm_ws/vla_project/outputs/VLA-DEMO-001/DEMO-V1-STABILITY-001，以下命令从该目录执行。

- bash build.bash 编译独立覆盖层。
- bash start.bash 启动本机 RViz 合成视觉和 Mock。
- bash run-matrix.bash pair 用单圆柱和单球复验。
- bash run-matrix.bash continuation 复验两个连续抓放顺序。
- bash run-matrix.bash cold-five 独立启动和关停五次。
- bash run-matrix.bash safety 复验 S01–S18。
- bash run-stress.bash 使用 stress-cases.json 运行 T01–T20。
- python3 transform_audit.py 在已 source ROS Humble 和基础工作区后离线重建十轮。
- python3 timing_audit.py TASK_DIRECTORY 关联 MTC 分段、Action 状态及反馈。
- sha256sum -c SHA256SUMS 核对本轮归档。

run-matrix.bash 的即时状态表示已派发。实际结果读取 matrix-* 目录的 status 及 run-* 的 exit-codes.log、process-exits.tsv 和 audit.jsonl。
