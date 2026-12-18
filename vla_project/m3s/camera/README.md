# CAM-001 independent software

Use Python 3.10+ with NumPy, OpenCV and PyYAML. SciPy is unnecessary for these tools. WSL system Python already has these libraries. A Windows GUI preview needs a build with OpenCV HighGUI. Python programs in this directory have no dependency on the robot driver or on an active ROS graph.

## Capture and diagnostics

For authorized future hardware testing, use `--live` with a device index. Auto selects DirectShow on Windows and V4L2 on Linux. An explicit Windows option is `--backend msmf`. For offline work use `--video path/to/source.avi`, which requires a regular file. Defaults are 640×480, 20 FPS and MJPG. The requested and returned settings are recorded separately. YUV requests use YUY2 on Windows and YUYV on Linux unless a specific FourCC is selected. The camera backend decodes frames to BGR. Use RGB for LeRobot.

- `python -B camera_config.py --config default_camera.json` displays the validated profile.
- `python -B camera_check.py --video SYNTHETIC.avi --rgb` checks a decoded frame and reports negotiated format.
- `camera_preview.py` previews decoded video. Use `--headless` for offline diagnostics on systems without a display.
- `camera_capture.py` accepts one of `--image capture.png` or `--record capture.avi`. Set `--frames N` for recording length.
- `camera_fps_test.py`, `camera_stability_test.py`, and `camera_timestamp_check.py` report arrival times and intervals. Use `--frames N --log new-log.json`. Offline arrival rate measures decoding speed. Video PTS measures the file timeline when exposed by the backend. Live missing-frame counts are estimates from gaps. A failed read returns exit 2, preserves completed frame timestamps and releases the source and any video writer. Hardware-origin timestamps and definitive USB drop counts require backend-specific evidence.

## Calibration

`load_camera_calibration.py`, `validate_camera_calibration.py`, `convert_camera_info.py`, `undistort_preview.py`, and `calibration_report.py` accept `--calibration path`. JSON and YAML support ROS CameraInfo matrices and explicit OpenCV pinhole/fisheye layouts. Specify `--source` and `--evidence` if absent in the original data. Use `--resolution WIDTH HEIGHT` to validate an expected resolution. Missing data returns `CALIBRATION_NOT_AVAILABLE`. The CameraInfo conversion places message fields in `camera_info` and provenance beside it. Set ROS header time and frame ID at publication. `undistort_preview.py --image source.png --output comparison.png` produces a side-by-side comparison using the calibrated dimensions. Resolution, ROI and nontrivial binning mismatches require an explicitly validated transform for the same imaging region. There is no automatic intrinsic rescaling.

## Windows and WSL

| | A · USB/IP into WSL | B · Windows capture and shared mailbox |
|---|---|---|
| Data path | USB/IP, UVC/V4L2, OpenCV or LeRobot OpenCVCamera | DirectShow or MSMF, OpenCV, dedicated local NTFS directory, WSL reader |
| Latency | Fewer user-space copies. USB transfer compatibility and jitter require physical measurement. | Additional raw copies and polling. Latest-frame semantics keep queue depth bounded. |
| Complexity | usbipd-win provisioning and WSL USB/UVC compatibility. | Windows Python/OpenCV and shared directory setup. Transport binds no network ports. |
| Sync | Camera receipt and robot state can share WSL monotonic time. | Each side uses local monotonic timing. Bridge clocks before matching samples. |
| Resources | USB link and decode/processing CPU. | About 18.4 MB/s raw payload at 640×480 RGB and 20 FPS before filesystem overhead. |
| LeRobot | Native one-camera config if V4L2 mode negotiates. | Use the reader and single-camera dataset adapter. |

For B, one producer owns one mailbox path. Use an NTFS directory readable and writable by both processes, and give Windows and WSL their respective path representations. For example, the Windows process uses `python local_frame_transport.py publish PATH --video SYNTHETIC.avi --frames 8`, and WSL uses `python3 local_frame_transport.py receive PATH`. The mailbox atomically replaces the previous frame, carries stream ID and sequence, and rejects malformed frames. A receiver should discard unchanged sequence numbers, count gaps within the same stream, reset on a stream ID change, and reject stale data. Store producer wall and monotonic clocks and receiver arrival clocks. For real synchronization, exchange timestamped request/ack samples between Windows and WSL on this shared local path, estimate clock offset by the midpoint of the best round trips and retain half-RTT uncertainty. Re-estimate periodically and after sleep or clock steps. Pair image and state only after mapping to a common clock and checking skew plus uncertainty. USB acquisition latency remains a separate measurement. The mailbox carries time samples, and cross-clock offset estimation is a commissioning step.

## Single-camera SmolVLA data path

`single_camera_interface.py` prepares the existing LeRobot 0.6.2 input contract for `LeRobotDataset.add_frame`. The experiment uses one `observation.images.camera` image in HWC RGB uint8 and float32 named `observation.state` and `action` vectors. The writer receives a `task` string. LeRobot computes `frame_index`, `episode_index`, and dataset `timestamp` from its episode buffer and configured dataset FPS. Preserve real capture and joint timestamps in an independent log and verify pairing before buffering. Raw RGB is valid for the planned experiment with consistent training and inference image geometry, RGB order, and matching checkpoint preprocessing. The new schema is separate from the frozen dual-camera model. Use the model's configured preprocessing to get normalized float CHW/BCHW tensors for policy use. Capture dimensions/FPS and joint/action ordering remain subject to the hardware acceptance and experiment configuration.

Run `python3 -B test_offline.py` from this directory. The fixture calibration and video are synthetic and temporary.
