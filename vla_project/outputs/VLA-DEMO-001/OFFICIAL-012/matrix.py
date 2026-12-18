"""在独立 ROS 域中验收 ROS 数据链、停帧保护、视觉和进程隔离。"""
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import time

import cv2
from cv_bridge import CvBridge
import numpy as np
import rclpy
from sensor_msgs.msg import CameraInfo, Image
from tf2_msgs.msg import TFMessage
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_srvs.srv import SetBool

from launch_local import child
from roarm_vision_interfaces.msg import DetectionFrame
from scoring import score
from render import EYE, FRAME, ROTATION
from wire import INFO, RAW, RESULT, ROOT, VIEWS, stamp_ns


class Matrix:
    def __init__(self, directory):
        self.directory = directory
        self.node = rclpy.create_node("vision_matrix")
        self.frames = []
        self.raw_arrivals = []
        self.views = {}
        self.info = {}
        self.transforms = {}
        self.node.create_subscription(TFMessage, "/tf_static", self.record_tf,
            QoSProfile(depth=8, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.bridge = CvBridge()
        self.cfg = json.loads(Path("acceptance.json").read_text())
        self.node.create_subscription(DetectionFrame, RESULT,
            lambda msg: self.frames.append((time.monotonic(), msg)), 64)
        self.node.create_subscription(CameraInfo, INFO,
            lambda msg: self.info.update({stamp_ns(msg.header): msg}), 32)
        for topic in [RAW, *(ROOT+"/"+view for view in VIEWS)]:
            self.node.create_subscription(Image, topic,
                lambda msg, name=topic: self.record_image(name, msg), 32)

    def record_image(self, topic, msg):
        stamp = stamp_ns(msg.header)
        self.views[topic, stamp] = msg
        if topic == RAW:
            self.raw_arrivals.append((time.monotonic(), stamp))

    def record_tf(self, msg):
        for transform in msg.transforms:
            self.transforms[transform.child_frame_id] = transform

    def complete_bundle(self, stamp):
        return stamp in self.info and all((topic, stamp) in self.views
                          for topic in [RAW, *(ROOT+"/"+v for v in VIEWS)])

    def camera_transform(self):
        self.pump(lambda: FRAME in self.transforms)
        transform = self.transforms[FRAME]
        t = transform.transform.translation
        q = transform.transform.rotation
        x,y,z,w = q.x,q.y,q.z,q.w
        rotation = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                             [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                             [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        assert transform.header.frame_id == "world" and np.allclose(rotation, ROTATION)
        assert np.allclose([t.x,t.y,t.z], EYE)
        return dict(tf_parent=transform.header.frame_id, optical_frame=FRAME,
                    tf_stamp_ns=stamp_ns(transform.header), t_world_optical=[t.x,t.y,t.z],
                    q_world_optical_xyzw=[x,y,z,w], r_world_optical=rotation.tolist(),
                    r_optical_world=rotation.T.tolist(), t_optical_world=(-rotation.T@EYE).tolist())

    def pump(self, predicate, timeout=8):
        end = time.monotonic()+timeout
        while time.monotonic() < end:
            rclpy.spin_once(self.node, timeout_sec=.04)
            if predicate():
                return
        raise TimeoutError("Timed out waiting for ROS matrix condition")

    def valid(self, since):
        return [(clock, msg) for clock, msg in self.frames
                if msg.frame_status == "VALID_FRAME" and stamp_ns(msg.header) > since]

    def image_set(self, directory, frames):
        for i, (_, result) in enumerate(frames):
            stamp = stamp_ns(result.header)
            try:
                self.pump(lambda: self.complete_bundle(stamp))
            except TimeoutError as error:
                missing = [topic for topic in [RAW, *(ROOT+"/"+v for v in VIEWS)]
                           if (topic, stamp) not in self.views]
                raise RuntimeError(f"Incomplete bundle at {stamp}; missing {missing}; info={stamp in self.info}") from error
            raw = self.views[RAW, stamp]
            info = self.info[stamp]
            assert (raw.width, raw.height, info.width, info.height) == (320, 240, 320, 240)
            assert raw.header == result.header == info.header
            for view in ("raw", *VIEWS):
                topic = RAW if view == "raw" else ROOT+"/"+view
                img = self.views[topic, stamp]
                assert img.header == result.header
                enc = "mono8" if img.encoding == "mono8" else "bgr8"
                assert cv2.imwrite(str(directory/f"{i:03d}-{view}.png"), self.bridge.imgmsg_to_cv2(img, enc))
            if i == 0:
                (directory/"camera.json").write_text(json.dumps(dict(
                    k=list(info.k), p=list(info.p), r=list(info.r), d=list(info.d),
                    width=info.width, height=info.height, image_encoding=raw.encoding,
                    frame_id=raw.header.frame_id, first_image_stamp_ns=stamp, **self.camera_transform()), indent=2))

    def capture(self, directory, name):
        def find():
            output = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)
            hits = [line.split()[0] for line in output.splitlines() if '"RoArm Vision - SYNTHETIC_RENDERED_RGB"' in line]
            return hits[0] if len(hits) == 1 else None
        self.pump(find, 12)
        window = find()
        output = subprocess.check_output(["xwininfo", "-id", window], text=True)
        dimensions = [re.search(key+r":\s+(\d+)", output)[1] for key in ("Width", "Height")]
        subprocess.run([sys.executable, "capture.py", window, str(directory/name), *dimensions], check=True)

    def emit(self, case, report):
        print(json.dumps({"case": case, **report}), flush=True)

    def run_case(self, case, count, performance=False):
        folder = self.directory/case
        folder.mkdir()
        # 使用真实时间边界，避免前一场景仍在 DDS 队列中的图像混入本轮。
        since = self.node.get_clock().now().nanoseconds
        self.transforms.clear()
        encoding = "bgr8" if case == "V09" else "rgb8"
        source_case = "V01" if performance else case
        with child(folder/"camera.log", "node_main.py", "camera",
                   "--case", source_case, "--encoding", encoding, "--matrix"):
            self.pump(lambda: any(self.complete_bundle(stamp_ns(msg.header))
                                  for _, msg in self.valid(since)), 12)
            first = next(stamp_ns(msg.header) for _, msg in self.valid(since)
                         if self.complete_bundle(stamp_ns(msg.header)))
            startup_incomplete = sum(stamp_ns(msg.header) < first for _, msg in self.valid(since))
            self.pump(lambda: len(self.valid(first-1)) >= count, 15)
            selected = self.valid(first-1)[:count]
            self.image_set(folder, selected)
            if case in ("V01", "V02", "V03", "V10", "V11"):
                self.capture(folder, "monitor.png")
        details = []
        missed = false = 0
        for clock, result in selected:
            rows, missing, spurious = score(source_case, result.detections)
            details.append(dict(stamp=stamp_ns(result.header), arrival_monotonic=clock, fps=result.receive_fps,
                                ms=result.processing_ms, rows=rows, missed=missing, false_positive=spurious))
            missed += missing
            false += spurious
        fps = (count-1)/(selected[-1][0]-selected[0][0])
        timings = [row["ms"] for row in details]
        classified = [m for row in details for m in row["rows"]]
        color_correct = sum(d["expected_color"] == d["color"] for d in classified)
        shape_correct = sum(d["expected_shape"] == d["shape"] for d in classified)
        center = [d["error_px"] for d in classified if d["expected_shape"] != "UNKNOWN"]
        statuses_ok = all(d["status"] == ("UNKNOWN" if d["expected_shape"] == "UNKNOWN" else "VALID")
                          for d in classified)
        stamps = [row["stamp"] for row in details]
        gaps = np.diff(stamps)/1e6
        p95 = float(np.percentile(timings, 95))
        ok = (not missed and not false and statuses_ok and color_correct == shape_correct == len(classified)
              and max(center, default=0) <= self.cfg["baseline_max_center_error_px"]
              and all(gaps > 0))
        if performance:
            ok &= (fps >= self.cfg["performance_min_fps"] and p95 <= self.cfg["performance_max_p95_ms"]
                   and max(gaps) <= 2*1000/15)
        (folder/"frames.json").write_text(json.dumps(details, indent=2))
        self.emit(case, dict(ok=bool(ok), frames=count, matched=len(classified), missed=missed,
            false_positive=false, color_correct=color_correct, shape_correct=shape_correct,
            unknown=sum(d["status"] == "UNKNOWN" for d in classified), center_max_px=max(center, default=None),
            center_mean_px=float(np.mean(center)) if center else None, fps=fps, median_ms=median(timings),
            p95_ms=p95, max_stamp_gap_ms=float(max(gaps)), encoding=encoding,
            startup_incomplete=startup_incomplete))
        return ok

    def request(self, endpoint, value):
        client = self.node.create_client(SetBool, ROOT+"/test/"+endpoint)
        assert client.wait_for_service(timeout_sec=3)
        result = client.call_async(SetBool.Request(data=value))
        self.pump(result.done)
        assert result.result().success
        self.node.destroy_client(client)

    def outage(self):
        folder = self.directory/"V12"
        folder.mkdir()
        since = self.node.get_clock().now().nanoseconds
        with child(folder/"camera.log", "node_main.py", "camera", "--case", "V01", "--matrix"):
            self.pump(lambda: len(self.valid(since)) >= 4)
            initial_count = len(self.valid(since))
            self.request("pause", True)
            began = time.monotonic()
            self.pump(lambda: any(t >= began and m.frame_status == "STALE_IMAGE" for t,m in self.frames), 3.)
            stale = [(t,m) for t,m in self.frames if t >= began and m.frame_status == "STALE_IMAGE"][0]
            self.request("replay", True)
            self.request("pause", False)
            replay_start = time.monotonic()
            deadline = replay_start+.85
            self.pump(lambda: time.monotonic() > deadline, 1.2)
            window = [m for t,m in self.frames if t >= stale[0]]
            replayed = [stamp for t,stamp in self.raw_arrivals if replay_start <= t <= deadline]
            assert len(replayed) >= 8 and len(set(replayed)) == 1
            assert replayed[0] == stamp_ns(stale[1].header)
            assert window and all(m.frame_status == "STALE_IMAGE" and not m.detections for m in window)
            self.capture(folder, "stale-monitor.png")
            self.request("replay", False)
            recovery_time = self.node.get_clock().now().nanoseconds
            self.pump(lambda: len(self.valid(recovery_time)) >= 3)
            startup = any(m.frame_status == "NO_IMAGE" and not m.detections for _,m in self.frames)
            ok = startup and stale[0]-began <= self.cfg["stale_test_max_seconds"]
            (folder/"stale-frames.json").write_text(json.dumps([
                dict(status=m.frame_status, stamp_ns=stamp_ns(m.header), detections=len(m.detections))
                for m in window], indent=2))
            self.emit("V12", dict(ok=ok, startup_no_image=startup, initial_valid_frames=initial_count,
                invalid_frames=len(window),
                stale_after_ms=(stale[0]-began)*1000, recovery_frames=3, replay_seconds=.85,
                replayed_raw_frames=len(replayed), replayed_stamp_ns=replayed[0],
                stale_effective_detections=0))
            return ok

    def isolation(self):
        raw = self.node.get_subscriber_names_and_types_by_node("opencv_detector", "/")
        user = {name: kinds for name, kinds in raw if name != "/parameter_events"}
        assert user == {RAW: ["sensor_msgs/msg/Image"], INFO: ["sensor_msgs/msg/CameraInfo"]}, user
        imports = subprocess.check_output([sys.executable, "-c",
            "import detector_node,sys; print([x for x in ('render','scoring','camera_node') if x in sys.modules])"],
            text=True).strip()
        assert imports == "[]"
        goals = self.node.get_service_names_and_types()
        assert not any("/_action/" in name or "planning_scene" in name for name,_ in goals)
        self.emit("V14", dict(ok=True, subscriptions=user, truth_imports=[], action_endpoints=0))
        return True


def main():
    directory = Path(sys.argv[1])
    rclpy.init()
    matrix = Matrix(directory)
    try:
        with child(directory/"detector.log", "node_main.py", "detector"), child(directory/"monitor.log", "monitor.py"):
            matrix.pump(lambda: any(m.frame_status == "NO_IMAGE" for _,m in matrix.frames))
            verdicts = []
            for i in range(1, 12):
                verdicts.append(matrix.run_case(f"V{i:02d}", matrix.cfg["known_case_frames"]))
            verdicts.append(matrix.outage())
            verdicts.append(matrix.run_case("V13", matrix.cfg["performance_frames"], True))
            verdicts.append(matrix.isolation())
        return int(not all(verdicts))
    finally:
        matrix.node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
