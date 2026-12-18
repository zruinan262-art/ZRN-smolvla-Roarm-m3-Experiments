"""固定 π0 checkpoint 的文件和张量契约。"""
import hashlib
import json
from pathlib import Path
import re
import struct
from math import prod

from .observation import vector

BASE_REVISION = "8f50aacbe079a026391616cf22453de528f2a873"
BASE_SIZE = 14_005_620_648
BASE_SHA256 = "229db1ecbab7025e02a6bc7e251dce6ca2a8102351b78ada462d2a5a46440b72"
TOKENIZER_REPO = "google/paligemma-3b-pt-224"
TOKENIZER_REVISION = "35e4f46485b4d07967e7e9935bc3786aad50687c"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024**2), b""):
            digest.update(block)
    return digest.hexdigest()


def read_tensor_header(path: Path) -> dict:
    size = path.stat().st_size
    # 旧 safe_open 即使只查询 shape，也会映射整份权重。这里只读取文件头。
    with path.open("rb") as stream:
        size_field = stream.read(8)
        if len(size_field) != 8:
            raise ValueError("safetensors 缺少文件头长度")
        header_bytes = struct.unpack("<Q", size_field)[0]
        if not 0 < header_bytes <= min(16 * 1024**2, size - 8):
            raise ValueError("safetensors 文件头长度无效")
        raw = stream.read(header_bytes)
    if len(raw) != header_bytes or not raw.startswith(b"{"):
        raise ValueError("safetensors 文件头无效")
    header = json.loads(raw)
    metadata = header.pop("__metadata__", {})
    if not isinstance(metadata, dict) or any(not isinstance(value, str) for value in metadata.values()):
        raise ValueError("safetensors 元数据无效")
    dtype_bytes = {"BOOL": 1, "U8": 1, "I8": 1, "I16": 2, "U16": 2, "F16": 2,
                   "BF16": 2, "I32": 4, "U32": 4, "F32": 4, "I64": 8, "U64": 8, "F64": 8}
    tensors, offsets = {}, []
    for name, entry in header.items():
        shape, dtype = entry["shape"], entry["dtype"]
        start, end = entry["data_offsets"]
        if (not isinstance(shape, list) or any(type(x) is not int or x < 0 for x in shape)
                or type(start) is not int or type(end) is not int or not 0 <= start <= end
                or dtype not in dtype_bytes or end - start != prod(shape) * dtype_bytes[dtype]):
            raise ValueError(f"safetensors 张量范围或 dtype 无效：{name}")
        offsets.append((start, end))
        tensors[name] = {"shape": shape, "dtype": dtype}
    cursor = 0
    for start, end in sorted(offsets):
        if start != cursor:
            raise ValueError("safetensors 张量范围有间隙或重叠")
        cursor = end
    if cursor != size - 8 - header_bytes:
        raise ValueError("safetensors 负载大小不匹配")
    if not tensors:
        raise ValueError("safetensors 无张量")
    return tensors


def inspect_checkpoint(path: Path, revision: str, width: int, binding: dict) -> tuple[Path, dict]:
    cfg_path, weights = path / "config.json", path / "model.safetensors"
    if not cfg_path.is_file() or not weights.is_file():
        raise ValueError("本地检查点缺少 config.json 或 model.safetensors")
    size, digest = binding.get("weight_size_bytes"), binding.get("weight_sha256")
    if revision == BASE_REVISION and (size, digest) != (BASE_SIZE, BASE_SHA256):
        raise ValueError("上游 revision 必须匹配固定大小和 LFS SHA256")
    if type(size) is not int or size <= 0 or weights.stat().st_size != size:
        raise ValueError("权重大小与审阅的清单不一致")
    config = json.loads(cfg_path.read_text(encoding="utf-8"))
    inputs, outputs = config.get("input_features", {}), config.get("output_features", {})
    cameras = {key for key in inputs if key.startswith("observation.images.")}
    if (width not in (6, 12) or config.get("type") != "pi0"
            or config.get("adapt_to_pi_aloha") or config.get("use_delta_joint_actions_aloha")
            or config.get("empty_cameras", 0)
            or (config.get("max_state_dim"), config.get("max_action_dim")) != (32, 32)
            or set(inputs) != cameras | {"observation.state"} or set(outputs) != {"action"}
            or inputs["observation.state"] != {"type": "STATE", "shape": [width]}
            or outputs["action"] != {"type": "ACTION", "shape": [width]}):
        raise ValueError("π0 输入、状态和动作 schema 与 RoArm 契约不匹配")
    names = binding.get("joint_names")
    stats_source = binding.get("stats_source")
    if (not cameras or cameras != set(binding.get("camera_fields") or [])
            or not isinstance(names, list) or len(names) != width
            or any(not isinstance(name, str) or not name.strip() for name in names)
            or len(set(names)) != width
            or binding.get("stats_reviewed") is not True
            or not isinstance(stats_source, str) or not stats_source.strip()
            or any(inputs[key].get("type") != "VISUAL"
                   or len(inputs[key].get("shape", [])) != 3
                   or inputs[key]["shape"][0] != 3
                   or any(type(n) is not int or n <= 0 for n in inputs[key]["shape"])
                   for key in cameras)
            or config.get("normalization_mapping") !=
               {"VISUAL": "IDENTITY", "STATE": "MEAN_STD", "ACTION": "MEAN_STD"}):
        raise ValueError("须审阅相机、关节顺序及匹配训练分布的归一化统计")
    config_digest = binding.get("config_sha256")
    for file, expected in ((cfg_path, config_digest), (weights, digest)):
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected) or sha256(file) != expected:
            raise ValueError(f"{file.name} SHA256 与审阅的清单不一致")
    return weights, {name: tuple(item["shape"]) for name, item in read_tensor_header(weights).items()}


def verify_statistics(binding: dict, width: int) -> dict:
    from .teleop import JOINTS

    path = binding.get("stats_file")
    if not path:
        raise ValueError("缺少匹配的训练统计文件")
    path = Path(path).expanduser()
    if sha256(path) != binding.get("stats_sha256"):
        raise ValueError("训练统计 SHA256 不匹配")
    record = json.loads(path.read_text())
    names = binding.get("joint_names")
    if width == 6:
        expected = list(JOINTS)
    elif width == 12:
        expected = [f"{arm}.{joint}" for arm in ("left", "right") for joint in JOINTS]
    else:
        raise ValueError("仅支持六维或十二维训练统计")
    if names != expected:
        raise ValueError("训练部署关节名称、顺序或左右前缀不符合绑定")
    if (record.get("source") != "real_teleop" or not record.get("dataset_version")
            or record["dataset_version"] != binding.get("stats_source")
            or record.get("joint_names") != binding.get("joint_names")
            or not record.get("calibration_id")
            or record["calibration_id"] != binding.get("calibration_id")):
        raise ValueError("训练统计的来源、关节或标定不匹配")
    stats = record["features"]
    if set(stats) != {"observation.state", "action"}:
        raise ValueError("训练统计字段不匹配")
    for values in stats.values():
        vector(values["mean"], width)
        if any(std < 1e-6 for std in vector(values["std"], width)):
            raise ValueError("训练统计标准差过小或非法")
    return stats


def check_shapes(shapes: dict, model_state: dict) -> None:
    # 共享张量的某些别名可能按 safetensors 规则省略。严格加载器负责判定缺键。
    unexpected = sorted(shapes.keys() - model_state.keys())
    mismatched = sorted(name for name in shapes.keys() & model_state.keys()
                        if shapes[name] != tuple(model_state[name].shape))
    if unexpected or mismatched:
        raise ValueError(f"权重张量不兼容：多余键={unexpected}，形状不符={mismatched}")


def verify_tokenizer_cache() -> None:
    from huggingface_hub import try_to_load_from_cache

    for name in ("tokenizer.json", "tokenizer_config.json"):
        cached = try_to_load_from_cache(TOKENIZER_REPO, name, revision="main")
        if (not isinstance(cached, str) or Path(cached).parent.name != TOKENIZER_REVISION
                or not Path(cached).is_file()):
            raise ValueError(f"官方 tokenizer 的 main 缓存缺少固定 revision 的 {name}")
