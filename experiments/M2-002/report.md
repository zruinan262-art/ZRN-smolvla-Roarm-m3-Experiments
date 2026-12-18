# M3S-SMOL-TRAIN-002.7-M2-002 · 2026-12-18 KST

[整臂待机页](http://127.0.0.1:55907/) · [核对记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-002/checks/verification.json) · [单槽软件检查](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-002/checks/tmpp1esmerl/829baa18314d40eab5669e0967ba4e5f/summary.json)

采用整臂路线，撤销 J1 单独卸力方案。M2_002_BLOCKED_TORQUE_MOVEMENT_RISK。用户有断电下坠史。禁止在当前条件下试卸力、复位、恢复扭矩、拖动或直接运行 SDK 拖动例程。

1. 接口核对。官方 [SDK](https://github.com/waveshareteam/waveshare_roarm_sdk/blob/d9893632aa7f5a9cb283136ab024faf3143ea7db/roarm_sdk/generate.py#L77-L85) 的 torque_set 由 common.py 映射到 T210，cmd 0 禁用、1 使能。[拖动入口](https://github.com/waveshareteam/waveshare_roarm_sdk/blob/d9893632aa7f5a9cb283136ab024faf3143ea7db/roarm_sdk/roarm.py#L204-L224) 会请求卸力，未调用。参阅[厂家注意事项](https://docs.waveshare.net/RoArm-M3/Precautions-Before-Use/)。
2. [本地厂家 0.84 示例](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L123-L163) 由 uart_ctrl.h 第 184 行将 T210 交给广播地址 254。禁用前先执行 Move_to_location，涉及主动写位置、肩部随动舵机与夹爪。使能分支直接 EnableTorque，未见同步当前位置为目标。板端实际版本和舵机内部行为未确认。RoArm-M3_example.ino 第 121 行有启动定位，不能承诺掉线伴随复位时机械臂不动。
3. 在 smolvla/m2_002 用 python3 -B test_whole.py 和 Node 语法检查验证独立按钮、权限、手动停止及原档案单槽保存和三维文件生成。复用 m2_001 的记录器，只将编号参数化。手停进入待处理，失联与超时锁存故障，均无控制写入、重连或恢复扭矩回调。窗口仍有 5 秒记录上限。Windows 隔离入口 open_whole.py 只转接原预览，界面可见，未打开串口，未执行回放，新增真实示教 0。
4. 下一步先核实真实板卡和舵机版本，由厂家确认无主动定位的卸力途径、恢复前旧目标的处理和掉线复位行为。独立承托、防坠及恢复行为须在安全条件下另行验收，现场确认与专项授权前不开放扭矩与实机记录。软件停止不能制动。
