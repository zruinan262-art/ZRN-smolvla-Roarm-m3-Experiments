# OFFICIAL-012-FAST-TRACK-001 · 2026-12-04 Asia/Seoul

从 OFFICIAL-011.7 COMPLETED / DEVELOPMENT_VERIFIED 恢复。其 763 项 SHA256 均通过，
用户独立界面验收仍未执行。OFFICIAL-012.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
最终证据为 run-BIFYRb。独立 ROS 域 99，关闭后节点和 Action 图为空。

采用 A，项目自有透视光线求交，成像标明 SYNTHETIC_RENDERED_RGB。Gazebo Classic、
现代渲染库和 ROS 图像组件仅作只读调查。实际组件和 GZ-FAST 历史证据见 components.log。
固定斜上方相机光心 (0.68,0.28,0.46) m，朝向 (0.30,0.00,0.16) m，
fx=fy=420 px，cx=159.5、cy=119.5 px，畸变为零。
实际 TF 为 world 到 roarm_vision/camera/optical_frame。
最终 V01 四元数 XYZW 为 [-0.3952874120333358, -0.7822706145142773, 0.4297117693202973, 0.2171366916554244]，
首帧时间戳 1796360422532829760 ns。
内外参完整矩阵和编码见 run-BIFYRb/V01/camera.json。

图像与标定分别在 /roarm_vision/camera/image_raw、/roarm_vision/camera/camera_info。
结果在 /roarm_vision/detections，掩膜和标注在 /roarm_vision 下。检测与渲染分别
运行。V14 实际检测订阅只含 Image、CameraInfo，真值模块导入为零、Action 端点为零。
场景真值只在渲染及评分使用。算法和阈值见 DESIGN.md 与 acceptance.json。

## 正式 V01–V14

| 用例 | 评分帧数 | 正确匹配 | 预期且实际 UNKNOWN | 确定类别最大误差 px | 接收 FPS | 源 FPS | P95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V01 | 8 | 16 | 0 | 0.387 | 15.280 | 15.105 | 2.430 |
| V02 | 8 | 16 | 0 | 0.368 | 15.073 | 14.987 | 2.299 |
| V03 | 8 | 16 | 0 | 0.444 | 15.150 | 15.130 | 1.744 |
| V04 | 8 | 16 | 0 | 0.387 | 14.934 | 14.857 | 2.089 |
| V05 | 8 | 16 | 0 | 0.068 | 14.903 | 14.912 | 1.703 |
| V06 | 8 | 8 | 0 | 0.387 | 14.859 | 14.880 | 1.692 |
| V07 | 8 | 8 | 0 | 0.068 | 14.936 | 14.999 | 2.163 |
| V08 | 8 | 0 | 0 | - | 15.030 | 15.006 | 1.399 |
| V09 | 8 | 16 | 0 | 0.387 | 14.905 | 14.940 | 2.003 |
| V10 | 8 | 16 | 8 | 0.068 | 15.002 | 14.936 | 1.916 |
| V11 | 8 | 8 | 8 | - | 14.944 | 15.004 | 1.726 |
| V13 | 90 | 180 | 0 | 0.387 | 14.996 | 14.996 | 1.931 |

178 张评分图像，匹配 316 次，漏检 0、误检 0。颜色
316/316 正确，球体/圆柱确定分类 300/300，
预期 UNKNOWN 16/16。
中心误差均值 0.217 px、最大 0.444 px。
全评分帧处理耗时中位数 1.530 ms、P95 1.947 ms。连续 V13 的 90 帧接收
14.996 FPS、处理 P95 1.931 ms、最大源时间戳间隔
70.790 ms。

V12 无首帧时为 NO_IMAGE，暂停后 522.924 ms 标记失效。
实际接收 12 张重复旧时间戳图像，记录
9 个空失效心跳和零过期有效检测。恢复后采到
3 张新有效帧。V14 数据隔离审计通过。

## 入口、失败及边界

- 构建 `bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/build.bash` 退出 0。
- 矩阵 `bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/run-matrix.bash`。
  run-HbyXTg 退出 1，run-tbVtVd、run-IBNyeu 退出 0，后者监视器关停有 -9。
  run-LMPaoU 因 V12 的观察窗超时退出 1。最终 run-BIFYRb 退出 0，
  相机、检测器与监视器均退出 0，ROS 域 99 图为空。
- 截图位于 run-BIFYRb/V01、V02、V03、V10、V11 的 monitor.png
  以及 V12/stale-monitor.png。原图、红蓝与合并掩膜及标注以每帧 PNG 归档。
- 指标范围为固定视角的合成矩阵。真实图像、其他视角及三维定位仍待验证。
  前次 V10 短窗口到达速率异常与各次问题均保留于 ERRORS.md。
- GPU_PAUSED_BY_USER 持续有效。停在 OFFICIAL-012.8，OFFICIAL-013 未启动。
