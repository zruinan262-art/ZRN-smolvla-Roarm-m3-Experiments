# OFFICIAL-008.2 · 坐标核对

基线由固定提交 40dbd84b553695212fab713e8465f817ba95454d 的 MTC 源码与 YAML 确定。
官方 run.launch.py 只声明 exe，参数 YAML 路径固定。本目录独立 launch 复用官方
get_moveit_config 和 pick_place，可显式选择项目自有 YAML。

以 T 表示绿色桌面上表面高度，单位为 m。三个姿态的参考系均为 world。
createTable 从桌面高度减去桌厚的一半，因此桌中心为 (0.3, 0, T−0.05)。
台面有效范围 x ∈ [0.1, 0.5]、y ∈ [−0.25, 0.25]。半径 0.01 m 的圆柱
在初始及放置 XY 均完全位于台面范围内，至最近台边的净距分别为 0.19 m、
0.04 m。createObject 给底面参数加半高，初始中心为 (0.3, 0, T+0.025)。
GeneratePlacePose 的目标中心为 (0.2, 0.2, T+0.0251)，目标底面为 T+0.0001。
该几何关系还需用实际运行场景确认。

GenerateGraspPose 围绕圆柱轴按 15° 采样。ComputeIK 以手爪 hand_tcp 的
[-0.03, 0, 0] m 偏置定义 IK 帧。接近方向沿 hand_tcp 正 X，放置下降沿 world
负 Z。官方抬升、碰撞规则、姿态与控制参数均由原版可执行程序处理。
首个候选 T=0，仅把 object_pose.z 和 place_pose.z 从 0.2 改为 0，保留桌面与偏移。
