"""采集缓冲及已有 LeRobotDataset 的交接接口。"""
from dataclasses import asdict, replace
import base64
import json
from pathlib import Path

from .control import Action
from .observation import Observation, vector


class DatasetRecorder:
    def __init__(self, width: int, capacity: int = 1024) -> None:
        if capacity <= 0:
            raise ValueError("容量必须为正")
        self.width, self.capacity = width, capacity
        self.frames: list[tuple[Observation, Action]] = []
        self.sample_clocks: list[int | None] = []

    def append(self, obs: Observation, action: Action, *, sample_monotonic_ns: int | None = None) -> None:
        obs.validate(self.width)
        vector(action.values, self.width)
        if (obs.session, obs.seq, obs.timestamp) != (action.session, action.seq, action.timestamp):
            raise ValueError("采集观测与动作标识不一致")
        if len(self.frames) >= self.capacity:
            raise OverflowError("采集缓冲已满")
        if sample_monotonic_ns is not None and (type(sample_monotonic_ns) is not int or sample_monotonic_ns < 0):
            raise ValueError("采样单调时钟必须为非负整数纳秒")
        if self.frames:
            previous_clock = self.sample_clocks[-1]
            if (sample_monotonic_ns is None) != (previous_clock is None):
                raise ValueError("同一 episode 必须使用一致的采样时钟")
            if sample_monotonic_ns is not None and sample_monotonic_ns <= previous_clock:
                raise ValueError("采样单调时钟必须严格递增")
            prior = self.frames[-1][0]
            if obs.session != prior.session or obs.seq <= prior.seq or obs.timestamp < prior.timestamp:
                raise ValueError("录制会话或采样顺序错误")
        # 拷贝字典，防止调用者改写已记录图像映射。
        metadata = obs.context
        if metadata is not None:
            metadata = replace(metadata, joints=tuple(metadata.joints), camera_ids=dict(metadata.camera_ids))
        self.frames.append((replace(obs, images=dict(obs.images), context=metadata), action))
        self.sample_clocks.append(sample_monotonic_ns)

    def write_mock(self, path: Path) -> None:
        if not self.frames or any(a.source != "mock" for _, a in self.frames):
            raise ValueError("仅允许导出明确标记的 MOCK 样本")
        with path.open("x", encoding="utf-8") as stream:
            for obs, action in self.frames:
                row = {"format": "project-mock-jsonl-v1", "source": "mock",
                       "observation.state": obs.state, "task": obs.task, "session": obs.session,
                       "seq": obs.seq, "timestamp": obs.timestamp, "action": asdict(action),
                       "observation.images": {k: {"height": f.height, "width": f.width,
                                                  "rgb": base64.b64encode(f.rgb).decode()}
                                              for k, f in obs.images.items()}}
                if obs.context is not None:
                    row["observation.context"] = asdict(obs.context)
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")


class DatasetAdapter:
    """使用已配置的 Waveshare 数据集对象。由外部显式创建，不调用上传。"""
    def __init__(self, dataset, width: int) -> None:
        self.dataset, self.width = dataset, width

    @classmethod
    def create(cls, root: Path, repo_id: str, width: int, fps: int,
               camera_shapes: dict[str, tuple[int, int]], use_videos: bool = True) -> "DatasetAdapter":
        if width not in (6, 12) or type(fps) is not int or fps <= 0 or not camera_shapes:
            raise ValueError("需要已校准的数据宽度、帧率和摄像头")
        from .teleop import JOINTS

        names = list(JOINTS) if width == 6 else [f"{arm}.{joint}" for arm in ("left", "right") for joint in JOINTS]
        features = {key: {"dtype": "float32", "shape": (width,),
                          "names": names}
                    for key in ("observation.state", "action")}
        for key, (height, width_px) in camera_shapes.items():
            if not key.startswith("observation.images.") or min(height, width_px) <= 0:
                raise ValueError("摄像头字段或尺寸无效")
            features[key] = {"dtype": "video" if use_videos else "image",
                             "shape": (height, width_px, 3), "names": ["height", "width", "channels"]}
        from lerobot.common.datasets.lerobot_dataset import LeRobotDataset
        dataset = LeRobotDataset.create(repo_id, fps, root=root, features=features,
                                        robot_type="roarm_m3", use_videos=use_videos)
        return cls(dataset, width)

    def write_episode(self, recorder: DatasetRecorder) -> None:
        if recorder.width != self.width or not recorder.frames:
            raise ValueError("数据集宽度错误或缺少 episode")
        if any(obs.context is not None and obs.context.source != "REAL_DATA" for obs, _ in recorder.frames):
            raise ValueError("正式采集拒绝非真实观测来源")
        if any(a.source != "teleop" or a.unit != "degree" or a.semantics != "absolute_joint"
               for _, a in recorder.frames):
            raise ValueError("正式采集只接受经标记的遥操作目标")
        import numpy as np
        features = self.dataset.features
        if any(tuple(features[k]["shape"]) != (self.width,) for k in ("action", "observation.state")):
            raise ValueError("官方数据集特征维度不匹配")
        # 预检整段，尽量避免格式错误造成部分写入。
        prepared = []
        first = recorder.frames[0][0]
        first_clock = recorder.sample_clocks[0]
        previous_time = None
        for index, (obs, action) in enumerate(recorder.frames):
            if obs.session != first.session or obs.seq != first.seq + index:
                raise ValueError("episode 要求同一会话内的连续帧序号")
            if previous_time is not None and obs.timestamp <= previous_time:
                raise ValueError("采样时间必须严格递增")
            # 采样时间仅在内存中用于质量检查。官方 API 用帧索引生成媒体时间。
            nominal = index / self.dataset.fps
            clock = recorder.sample_clocks[index]
            elapsed = (obs.timestamp - first.timestamp if first_clock is None else
                       (clock - first_clock) / 1e9)
            if abs(elapsed - nominal) >= 0.5 / self.dataset.fps:
                raise ValueError("实际采样偏离固定 FPS 时间线至少半帧")
            previous_time = obs.timestamp
            frame = {"observation.state": np.asarray(obs.state, dtype=np.float32),
                     "action": np.asarray(action.values, dtype=np.float32),
                     "task": obs.task}
            for key, image in obs.images.items():
                if key not in features or tuple(features[key]["shape"]) != (image.height, image.width, 3):
                    raise ValueError(f"数据集图像特征不匹配：{key}")
                frame[key] = np.frombuffer(image.rgb, dtype=np.uint8).reshape(image.height, image.width, 3).copy()
            expected = {key for key in features if key.startswith("observation.images.")}
            if set(obs.images) != expected:
                raise ValueError("数据集相机集合不匹配")
            prepared.append(frame)
        if self.dataset.episode_buffer is not None and self.dataset.episode_buffer["size"]:
            raise ValueError("官方数据集已有未处理的 episode 缓冲，拒绝混入另一段录制")
        diagnostics = self.dataset.root / "capture_diagnostics"
        diagnostics.mkdir(exist_ok=True)
        if any(diagnostics.glob("*.pending")):
            raise ValueError("存在未完成 episode，需先检查官方产物与采样记录")
        episode = self.dataset.meta.total_episodes
        record = diagnostics / f"episode_{episode:06d}.jsonl"
        pending = record.with_suffix(".pending")
        # 先保存采样记录。若官方 API 写入中断，保留 pending 阻止误追加。
        with pending.open("x", encoding="utf-8") as stream:
            for index, ((obs, _), clock) in enumerate(zip(recorder.frames, recorder.sample_clocks)):
                stream.write(json.dumps({"episode_index": episode, "frame_index": index,
                                         "seq": obs.seq, "session": obs.session,
                                         "unix_timestamp": obs.timestamp,
                                         "sample_monotonic_ns": clock}) + "\n")
        for frame in prepared:
            self.dataset.add_frame(frame)
        self.dataset.save_episode()
        pending.rename(record)


class EpisodeCapture:
    """由现场编排调用的单 episode 状态机。失败的数据保持独立。"""
    def __init__(self, adapter: DatasetAdapter, *, source: str,
                 calibration_id: str, device_id: str) -> None:
        if source not in ("real_teleop", "SYNTHETIC") or not calibration_id or not device_id:
            raise ValueError("采集须声明来源、设备和标定版本")
        self.adapter = adapter
        self.metadata = {"source": source, "calibration_id": calibration_id, "device_id": device_id}
        self.state = "WAITING"
        self.recorder = DatasetRecorder(adapter.width)

    def start(self) -> None:
        if self.state != "WAITING":
            raise ValueError("episode 已启动或结束")
        self.state = "RECORDING"

    def append(self, observation: Observation, action: Action, *, sample_monotonic_ns: int) -> None:
        if self.state != "RECORDING":
            raise ValueError("episode 未在采样")
        self.recorder.append(observation, action, sample_monotonic_ns=sample_monotonic_ns)

    def finish(self, success: bool, reason: str = "") -> None:
        if self.state != "RECORDING" or type(success) is not bool or (not success and not reason):
            raise ValueError("结束需要采集状态及明确的结果")
        root = self.adapter.dataset.root
        synthetic = root.name.startswith("SYNTHETIC_TEST") or (root / "SYNTHETIC_TEST.json").exists()
        if synthetic != (self.metadata["source"] == "SYNTHETIC"):
            raise ValueError("采集来源与目录标记不一致")
        with (root / "capture_attempts.jsonl").open("a", encoding="utf-8") as stream:
            record = {**self.metadata, "frames": len(self.recorder.frames),
                      "reason": reason, "label": "success" if success else "failure"}
            if not success:
                stream.write(json.dumps({**record, "state": "DISCARDED"}) + "\n")
                self.state = "DISCARDED"
                return
            episode = self.adapter.dataset.meta.total_episodes
            try:
                self.adapter.write_episode(self.recorder)
                stream.write(json.dumps({**record, "state": "SAVED", "episode_index": episode}) + "\n")
                stream.flush()
                self.state = "SAVED"
            except BaseException:
                self.state = "INTERRUPTED"
                raise
