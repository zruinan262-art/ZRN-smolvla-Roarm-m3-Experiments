"""独立评分器和测试源。定位节点由独立 ROS 进程启动。"""
import copy
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import time

import cv2
import numpy as np
import rclpy
from rclpy.action.graph import get_action_names_and_types
from rclpy.duration import Duration
from rosidl_runtime_py.convert import message_to_ordereddict
from sensor_msgs.msg import CameraInfo, Image
from tf2_msgs.msg import TFMessage

from camera import Camera, make_frame
from roarm_vision_interfaces.msg import Detection, DetectionFrame, LocalizationFrame
from scoring import score
from sessions import participants
from wire import INFO, LOCALIZATION, MARKERS, OPTICAL, RAW, RESULT, ROOT, WORLD, stamp_ns


def json_safe(value):
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple,list)):
        return [json_safe(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def stamp(time_msg):
    return time_msg.sec*10**9+time_msg.nanosec


def dump(path, item):
    path.write_text(json.dumps(json_safe(item), ensure_ascii=False, indent=2, allow_nan=False)+"\n")


class Matrix:
    def __init__(self, directory):
        self.directory = directory
        self.config = json.loads(Path("scenarios.json").read_text())
        self.node = Camera("localization_matrix")
        self.results, self.raw, self.annotated, self.detections, self.transforms, self.info = {}, {}, {}, {}, {}, {}
        self.events = []
        self.node.create_subscription(LocalizationFrame, LOCALIZATION, self.result, 64)
        for kind, topic, store in ((Image, RAW, self.raw), (Image, ROOT+"/annotated", self.annotated),
                                    (DetectionFrame, RESULT, self.detections), (CameraInfo, INFO, self.info)):
            self.node.create_subscription(kind, topic,
                lambda msg, target=store: target.update({stamp_ns(msg.header): msg}), 64)
        self.node.create_subscription(TFMessage, "/tf", self.receive_tf, 64)
        self.inject = self.node.create_publisher(DetectionFrame, RESULT, 32)

    def receive_tf(self, msg):
        for tf in msg.transforms:
            self.transforms[stamp_ns(tf.header)] = tf

    def result(self, msg):
        now = time.monotonic()
        self.events.append((now, msg))
        if msg.frame_status == "LOCALIZED_FRAME" or stamp_ns(msg.source_header) not in self.results:
            self.results[stamp_ns(msg.source_header)] = (now, msg)

    def spin(self, until, timeout=7.):
        deadline = time.monotonic()+timeout
        while not until():
            left = deadline-time.monotonic()
            if left <= 0:
                raise TimeoutError("ROS acceptance wait timed out")
            rclpy.spin_once(self.node, timeout_sec=min(left, .015))

    def record(self, case, **values):
        print(json.dumps(dict(case=case, **values), allow_nan=False), flush=True)

    def publish_frames(self, frames):
        sent = []
        due = time.monotonic()
        for frame in frames:
            self.spin(lambda: time.monotonic() >= due)
            sent.append(stamp_ns(self.node.send(frame)))
            # 发生调度延迟时，不用紧接的突发帧追赶之前的期限。
            due = time.monotonic()+1/15.
        return sent

    def bundles_ready(self, stamps):
        return all(all(ns in obj for obj in (self.results, self.raw, self.annotated,
                                             self.detections, self.transforms, self.info)) for ns in stamps)

    def saved_frame(self, path, index, ns, truth, match):
        result = self.results[ns][1]
        assert stamp(result.tf_timestamp) == ns
        assert result.source_header == self.info[ns].header == self.raw[ns].header == self.detections[ns].header
        for suffix, message in (("raw", self.raw[ns]), ("annotated", self.annotated[ns])):
            assert cv2.imwrite(str(path/f"{index:03d}-{suffix}.png"),
                               self.node.bridge.imgmsg_to_cv2(message, "bgr8"))
        dump(path/f"{index:03d}.json", dict(
            detection=message_to_ordereddict(self.detections[ns]),
            localization=message_to_ordereddict(result),
            camera_info=message_to_ordereddict(self.info[ns]),
            tf=message_to_ordereddict(self.transforms[ns]),
            evaluation_only_truth=truth, score=match))

    def positive(self, case, frames, threshold, occluded=False, performance=False):
        folder = self.directory/case
        folder.mkdir()
        sent = self.publish_frames(frames)
        try:
            self.spin(lambda: self.bundles_ready(sent))
        except TimeoutError:
            dump(folder/"incomplete.json", [
                {"stamp_ns": ns, "missing": [name for name in
                    ("results","raw","annotated","detections","transforms","info")
                    if ns not in getattr(self, name)],
                 "localization_status": self.results[ns][1].frame_status if ns in self.results else None}
                for ns in sent])
            raise
        samples, arrivals, times = [], [], []
        unknown = 0
        for i, (ns, frame) in enumerate(zip(sent,frames)):
            arrived, msg = self.results[ns]
            assert msg.frame_status == "LOCALIZED_FRAME", msg.frame_status
            assert np.allclose(np.array(msg.t_world_camera).reshape(4,4)[:3,:3], frame.rotation, atol=1e-7)
            assert np.allclose(np.array(msg.t_world_camera).reshape(4,4)[:3,3], frame.eye, atol=1e-7)
            k = msg.camera_k
            assert (k[0], k[4], k[2], k[5]) == frame.intrinsics
            try:
                matches = score(frame.objects, msg.estimates, occluded)
            except AssertionError:
                self.saved_frame(folder, i, ns, frame.objects, [])
                raise
            for item in matches:
                item["stamp_ns"] = ns
            samples.extend(matches)
            arrivals.append(arrived)
            times.append(msg.processing_ms)
            unknown += sum(row.localization_status == "UNKNOWN_SHAPE" for row in msg.estimates)
            self.saved_frame(folder, i, ns, frame.objects, matches)
        fps = (len(arrivals)-1)/(arrivals[-1]-arrivals[0]) if len(arrivals) > 1 else None
        xy = max(row["xy_mm"] for row in samples)
        p95 = float(np.percentile(times, 95))
        passed = (xy <= threshold and
                  (not performance or (fps >= self.config["performance_min_fps"] and
                                       p95 <= self.config["performance_p95_ms"])))
        # 轮廓质心与经外参变换的真值中心投影的差值仅用在评分报告中。
        pixel_errors = []
        for row, frame in zip(samples, [f for f in frames for _ in range(1 if occluded else 2)]):
            optical = frame.rotation.T@(np.array(row["truth"])-frame.eye)
            fx,fy,cx,cy = frame.intrinsics
            uv = np.array([fx*optical[0]/optical[2]+cx, fy*optical[1]/optical[2]+cy])
            difference = np.array(row["pixel"])-uv
            row["centroid_delta_px"] = difference.tolist()
            pixel_errors.append(float(np.linalg.norm(difference)))
        dump(folder/"scores.json", dict(samples=samples, milliseconds=times, arrivals=arrivals))
        self.record(case, pass_=passed, images=len(frames), valid=len(samples), unknown=unknown,
                    missed=0, wrong=0, xy_max_mm=xy, centroid_max_px=max(pixel_errors),
                    fps=fps, p95_ms=p95, source_max_gap_ms=float(np.diff(sent).max()/1e6))
        assert passed, (case, xy, fps, p95)
        return sent[-1]

    def camera_audit(self, ns):
        msg = self.results[ns][1]
        tf = self.transforms[ns]
        assert tf.header.frame_id == WORLD and tf.child_frame_id == OPTICAL
        world_camera = np.asarray(msg.t_world_camera).reshape(4,4)
        camera_world = np.linalg.inv(world_camera)
        r = world_camera[:3,:3]
        k = np.asarray(msg.camera_k).reshape(3,3)
        assert np.allclose(world_camera@camera_world, np.eye(4))
        assert np.allclose(r.T@r, np.eye(3)) and abs(np.linalg.det(r)-1) < 1e-8
        tests = []
        for u,v in ((159.5,119.5),(0.,0.),(319.,239.),(182.25,91.8)):
            cam_ray = np.linalg.solve(k, [u,v,1.])
            world = world_camera @ [*cam_ray,.0]
            world_point = world_camera @ [*(.6*cam_ray),1.]
            pixel = k@(camera_world@world_point)[:3]
            error = float(np.linalg.norm(pixel[:2]/pixel[2]-[u,v]))
            assert error < 1e-8
            tests.append(dict(pixel=[u,v], camera_ray=cam_ray.tolist(), world_ray=world[:3].tolist(),
                              round_trip_error_px=error))
        assert np.allclose(tests[0]["camera_ray"], [0.,0.,1.])
        assert tests[1]["camera_ray"][0] < 0 and tests[1]["camera_ray"][1] < 0
        assert tests[2]["camera_ray"][0] > 0 and tests[2]["camera_ray"][1] > 0
        assert np.allclose(np.cross(r[:,0],r[:,1]),r[:,2])
        assert np.dot(r[:,2],[.30-.68,-.28,.16-.46]) > 0
        dump(self.directory/"camera-model.json", dict(
            T_world_camera=world_camera.tolist(), T_camera_world=camera_world.tolist(),
            rotation_determinant=float(np.linalg.det(r)), camera_info=message_to_ordereddict(self.info[ns]),
            tf=message_to_ordereddict(tf), rays=tests))

    def fixture(self, status, frame, *, tf_mode="valid", info_mode="valid", uv=(159.5,119.5),
                rotation=None, origin=None, stale=False, foreign=False):
        clock = self.node.get_clock().now()
        actual = (clock-Duration(seconds=.65) if stale else clock).to_msg()
        _, ci, tr = self.node.messages(frame, actual)
        if foreign:
            ci.header.frame_id = "fixture_wrong_frame"
        if info_mode == "bad":
            ci.k[0] = 0.
        if rotation:
            tr.transform.rotation.x,tr.transform.rotation.y,tr.transform.rotation.z,tr.transform.rotation.w = rotation
        if origin:
            tr.transform.translation.x,tr.transform.translation.y,tr.transform.translation.z = origin
        if tf_mode == "old":
            tr.header.stamp = (clock-Duration(seconds=.65)).to_msg()
        if tf_mode != "missing":
            self.node.tf.sendTransform(tr)
        if info_mode != "missing":
            self.node.info.publish(ci)
        d = Detection(detection_id=123, color="red", shape="cylinder",
                      center_u=float(uv[0]), center_v=float(uv[1]), detection_status="VALID")
        msg = DetectionFrame(header=ci.header, frame_status="VALID_FRAME", detections=[d])
        offset = len(self.events)
        self.inject.publish(msg)
        key = stamp(actual)

        def matching():
            return next((m for _,m in self.events[offset:] if stamp_ns(m.source_header)==key and
                         (m.frame_status == status or
                          any(r.localization_status == status for r in m.estimates))), None)

        self.spin(matching)
        result = matching()
        assert not any(r.localization_status == "VALID" for r in result.estimates)
        assert all(not np.isfinite([r.estimated_x,r.estimated_y,r.estimated_z]).any() for r in result.estimates)
        return dict(expected=status, output=message_to_ordereddict(result),
                    injected_detection=message_to_ordereddict(msg),
                    injected_tf=message_to_ordereddict(tr) if tf_mode != "missing" else None,
                    injected_camera_info=message_to_ordereddict(ci) if info_mode != "missing" else None)

    def negatives(self, frame):
        # 停帧之后，在已有正式检测时间戳上观察失效输出。
        offset = len(self.events)
        self.spin(lambda: any(m.frame_status in ("STALE_IMAGE", "STALE_LOCALIZATION")
                              for _,m in self.events[offset:]), 3.)
        outage = next(m for _,m in self.events[offset:] if m.frame_status in ("STALE_IMAGE","STALE_LOCALIZATION"))
        assert not outage.estimates
        blocked = [
            self.fixture("STALE_DETECTION", frame, stale=True),
            self.fixture("TF_UNAVAILABLE_OR_STALE", frame, tf_mode="old"),
            self.fixture("TF_UNAVAILABLE_OR_STALE", frame, tf_mode="missing"),
            self.fixture("TF_FRAME_MISMATCH", frame, foreign=True)]
        dump(self.directory/"L10.json", dict(outage=message_to_ordereddict(outage), blocked=blocked))
        self.record("L10", pass_=True, status=outage.frame_status, rejected=len(blocked))
        blocked = [self.fixture("CAMERA_INFO_UNAVAILABLE", frame, info_mode="missing"),
                   self.fixture("INVALID_CAMERA_INFO", frame, info_mode="bad")]
        dump(self.directory/"L11.json", blocked)
        self.record("L11", pass_=True, rejected=len(blocked))
        half = 2**-.5
        blocked = [
            self.fixture("INVALID_PIXEL", frame, uv=(float("nan"), 20.)),
            self.fixture("INVALID_PIXEL", frame, uv=(320., 120.)),
            self.fixture("PARALLEL_RAY", frame, rotation=(0.,half,0.,half)),
            self.fixture("NONPOSITIVE_LAMBDA", frame, rotation=(0.,0.,0.,1.)),
            self.fixture("OUTSIDE_TABLE", frame, rotation=(1.,0.,0.,0.), origin=(.505,0.,.46))]
        dump(self.directory/"L12.json", blocked)
        self.record("L12", pass_=True, rejected=len(blocked))

    def isolation(self):
        def relevant(node):
            return dict((name,types) for name,types in self.node.get_subscriber_names_and_types_by_node(node,"/")
                        if name != "/parameter_events")
        actual = relevant("plane_localizer")
        assert actual == {RESULT:["roarm_vision_interfaces/msg/DetectionFrame"], INFO:["sensor_msgs/msg/CameraInfo"],
                          "/tf":["tf2_msgs/msg/TFMessage"]}, actual
        assert relevant("opencv_detector") == {RAW:["sensor_msgs/msg/Image"], INFO:["sensor_msgs/msg/CameraInfo"]}
        imports = subprocess.check_output([sys.executable, "-c",
            "import localizer,sys; print([n for n in ('camera','scoring','render','matrix') if n in sys.modules])"],
            text=True).strip()
        actions = get_action_names_and_types(self.node)
        assert imports == "[]" and not actions
        self.record("L15", pass_=True, subscriptions=actual, detector_subscriptions=relevant("opencv_detector"),
                    truth_modules=[], actions=actions)

    @staticmethod
    def window(match):
        listing = subprocess.check_output(["xwininfo","-root","-tree"], text=True)
        values = [line.split()[0] for line in listing.splitlines() if match in line and '"' in line]
        return values[0] if len(values)==1 else None

    def screenshot(self, frame, label, match):
        self.spin(lambda: self.window(match), 55.)
        ident = self.window(match)
        output = subprocess.check_output(["xwininfo","-id",ident], text=True)
        dims = [re.search(key+r":\s+(\d+)",output)[1] for key in ("Width","Height")]
        self.publish_frames([frame]*10)
        proc = subprocess.Popen([sys.executable,"capture.py",ident,str(self.directory/label),*dims])
        while proc.poll() is None:
            self.publish_frames([frame]*3)
        assert proc.returncode == 0

    def run(self):
        baseline = make_frame()
        self.spin(lambda: self.node.raw.get_subscription_count() >= 3 and
                          self.node.info.get_subscription_count() >= 3 and
                          self.inject.get_subscription_count() >= 2, 25.)
        self.publish_frames([baseline]*4)
        for i in range(1,6):
            frame = baseline if i == 1 else make_frame(f"V{i:02d}")
            ns = self.positive(f"L{i:02d}", [frame]*5, self.config["xy_baseline_mm"])
            if i == 1:
                self.camera_audit(ns)
                self.screenshot(frame, "localization-monitor.png", "RoArm Localization - SYNTHETIC_RENDERED_RGB")
                self.screenshot(frame, "rviz-localization.png", "localization.rviz")
        limit = self.config["xy_variation_mm"]
        self.positive("L06", [make_frame(xy=xy) for xy in self.config["L06"]]*2, limit)
        path = self.config["L07"]
        self.positive("L07", [make_frame(xy=xy) for xy in np.linspace(path["start"],path["end"],path["frames"])],
                      limit)
        self.positive("L08", [make_frame("V09")]*5, limit)
        self.positive("L09", [make_frame("V10")]*5, limit, occluded=True)
        self.negatives(baseline)
        self.positive("L13", [make_frame(xy=row["xy"],eye=row["eye"],look=row["look"],
                                         intrinsics=row["k"]) for row in self.config["L13"]]*3, limit)
        self.positive("L14", [baseline]*self.config["performance_frames"], limit, performance=True)
        self.isolation()


def main():
    directory = Path(sys.argv[1])
    rclpy.init()
    matrix = Matrix(directory)
    try:
        with participants(directory):
            matrix.run()
    finally:
        matrix.node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
