# CAM-CAL-SEARCH-001 · 厂家内参与畸变资料

2026-12-10 Asia/Seoul · CAM-SW-001 / REV-001 · M3S-CAM-SW-001.4

| 子任务 | 证据 |
|---|---|
| CAM-CAL-SEARCH-001.1 | Yahboom 官方 USB-Camera 仓库固定提交完整列出 57 个 Blob，含 54 个 PDF。对完整树和 54 份 PDF 文本检索指定的 YAML 名、CameraInfo、K/D/R/P 字段、undistort、fisheye、OV2710 和 148°。另外核对官方中文入口、公开 Drive 补件及通用相机标定教程。 |
| CAM-CAL-SEARCH-001.2 | ROS 课程 `4.AR vision.pdf` 第 1、3、6 页说明 ROS 标定器产生 `ost.yaml` 并在范例中使用 `dofbot_visual/AR/astra.yaml`。该流程没有证明代码所用相机为 OV2710 148°，也没有公开与 CAM-001 的 PCB、镜头、实际分辨率及单机对应的数值。 |
| CAM-CAL-SEARCH-001.3 | 公开已检查的资料中适用参数为 **NOT_FOUND**。无 `FACTORY_UNIT_CALIBRATION` 或 `FACTORY_MODEL_REFERENCE`。合成夹具仅作 `SYNTHETIC_TEST`，没有采用其他摄像头的参数作为参考。 |
| CAM-CAL-SEARCH-001.4 | 没有可保存的匹配原始标定文件。参数读取、验证、转换和校正工具已准备。软件要求与校正图像分辨率匹配。同一成像区域且已明确像素坐标变换时，才可由变换关系推导新 K；裁剪主点偏移、宽高比变化、传感器模式/视场变化需要单独确认。 |
| CAM-CAL-SEARCH-001.5 | 一代单摄像头流程可使用原始 RGB。棋盘格和实机人工内参标定为 `DEFERRED_BY_USER`。厂商标称 −17% 记为商品规格。 |

公开文档也未找到 CAM-001 输出已完成畸变校正的型号特定证据。中文百度网盘发行入口要求用户提取码，该包的内容范围仍待核对。厂商资料缺失时工具返回 `CALIBRATION_NOT_AVAILABLE`。[固定提交](https://github.com/YahboomTechnology/USB-Camera/tree/f94594b01a29296a36164873849219c4a50f7c65) · [中文资源入口](https://admin.yahboom.com/study_module/USB-camera) · [通用 ROS 标定教程](https://www.yahboom.com/build.html/?cid=524&id=5061)

DOFBOT-Pi 与 DOFBOT Jetson Nano 的 Yahboom 官方仓库递归树也无指定标定文件名或 OV2710 路径命中。DOFBOT-Pi 官方产品说明对应 30 万像素机型，本轮没有沿用其相机参数。检查结果记入 F 盘 `Tests/calibration-repo-crosscheck.log`。[DOFBOT-Pi](https://github.com/YahboomTechnology/dofbot-Pi/tree/287f3789d9fe6460ccef2797f4249850d4f80990) · [DOFBOT Jetson Nano](https://github.com/YahboomTechnology/dofbot-jetson_nano/tree/b99be3c177c516476d28264cdd38f5813ab630fe)

