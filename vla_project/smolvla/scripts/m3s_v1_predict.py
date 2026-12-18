"""对 F 盘的真实 V1 观测运行离线 SmolVLA 诊断。"""
import argparse
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import sys
import time
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image
import torch
from lerobot.policies.factory import make_pre_post_processors
from lerobot.policies.smolvla.configuration_smolvla import SmolVLAConfig
from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy

from offline import BACKBONE, FPS, MODEL, OUT, ROOT

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from vla_project.m3s.camera.roi import load_roi

CAM = ROOT.parent / 'Camera/CAM-001/Outputs/CAM-FAST-TRACK-003'
OBSERVATIONS = ROOT / 'outputs/SMOL-M3S-PREP-001'
TASK = 'Put the red ball into the left basket.'
WIRE_ORDER = ['base', 'shoulder', 'elbow', 'wrist_pitch', 'wrist_roll', 'gripper']
SOURCE_ORDER = ['base.pos', 'shoulder.pos', 'elbow.pos', 'wrist.pos', 'roll.pos', 'gripper.pos']
SEED = 20261216


def bound_counts(actions, lower, upper):
    outside = (actions < lower) | (actions > upper)
    return {'frames': int(outside.any(axis=1).sum()), 'per_joint': outside.sum(axis=0).tolist()}


def predict(folder, left_basket):
    destination = folder / 'offline-prediction.json'
    if destination.exists():
        raise FileExistsError(destination)
    metadata = (folder / 'observation.json').read_bytes()
    observation = json.loads(metadata)
    if observation['task'] != TASK or observation['joint_names'] != WIRE_ORDER:
        raise ValueError('unexpected V1 task or wire joint order')
    state = observation['wire_state']
    if (observation['wire_state_unit'] != 'rad' or any(
            state[key] for key in ('overcurrent', 'overtemperature', 'voltage_alarm'))):
        raise ValueError('unexpected wire unit or device alarm')
    wire = np.array(state['positions_rad'], dtype=np.float64)
    if wire.shape != (6,) or not np.isfinite(wire).all():
        raise ValueError('expected six finite wire positions')
    jpeg = (folder / 'raw.jpg').read_bytes()
    roi = load_roi(CAM / 'roi.json')
    if roi is None or roi.source_size != (1920, 1080) or roi.xywh != (800, 4, 1088, 1055):
        raise ValueError('formal CAM-001 ROI does not match V1')
    with Image.open(BytesIO(jpeg)) as image:
        pixels = roi.apply(np.asarray(image.convert('RGB'))).copy()
    front = torch.from_numpy(pixels).permute(2, 0, 1).float() / 255

    xacro = REPO / 'src/roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro'
    joints = ET.parse(xacro).findall("joint[@type='revolute']")
    limits = [joint.find('limit') for joint in joints]
    lower = np.array([float(limit.attrib['lower']) for limit in limits])
    upper = np.array([float(limit.attrib['upper']) for limit in limits])
    normalizers = json.loads((OUT / 'checkpoint-normalization.json').read_text())
    stats = normalizers['policy_preprocessor_step_5_normalizer_processor.safetensors']
    mean, std, train_min, train_max = (
        np.array(stats[f'observation.state.{stat}']) for stat in ('mean', 'std', 'min', 'max'))

    torch.set_num_threads(min(6, len(os.sched_getaffinity(0))))
    config = SmolVLAConfig.from_pretrained(str(MODEL), local_files_only=True)
    config.device = 'cpu'
    config.vlm_model_name = str(BACKBONE)
    config.load_vlm_weights = False
    policy = SmolVLAPolicy.from_pretrained(
        str(MODEL), config=config, local_files_only=True, strict=True).eval()
    pre, post = make_pre_post_processors(config, str(MODEL), preprocessor_overrides={
        'device_processor': {'device': 'cpu'},
        'tokenizer_processor': {'tokenizer_name': str(MODEL / 'tokenizer')}})

    # SDK 关系仅适用于 S 侧接口。用同一噪声比较两种未经验证的模型状态输入。
    sdk = wire.copy()
    sdk[5] = math.pi - wire[5]
    diagnostics = {}
    for name, source_state in [('wire_identity', wire), ('sdk_j6_only', sdk)]:
        torch.manual_seed(SEED)
        batch = {'task': TASK, 'observation.state': torch.tensor(source_state, dtype=torch.float32),
                 'observation.images.front': front}
        started = time.perf_counter()
        with torch.inference_mode():
            raw = policy.predict_action_chunk(pre(batch))
            processed = post(raw)
        seconds = time.perf_counter() - started
        if raw.shape != (1, 50, 6) or processed.shape != raw.shape:
            raise ValueError('unexpected checkpoint output dimensions')
        if not (torch.isfinite(raw).all() and torch.isfinite(processed).all()):
            raise ValueError('nonfinite model output')
        actions = processed[0].cpu().numpy()
        # 两个限位筛查是假设检验。模型输出保留原值，且未经部署映射。
        as_wire = actions.astype(np.float64)
        as_wire[:, 5] = math.pi - as_wire[:, 5]
        diagnostics[name] = {
            'inference_seconds': seconds, 'state_input': source_state.tolist(),
            'state_z_score': ((source_state - mean) / std).tolist(),
            'state_outside_training_minmax': ((source_state < train_min) | (source_state > train_max)).tolist(),
            'action_min': actions.min(axis=0).tolist(), 'action_max': actions.max(axis=0).tolist(),
            'urdf_outside_if_identity': bound_counts(actions, lower, upper),
            'urdf_outside_if_wire_j6': bound_counts(as_wire, lower, upper),
            'max_adjacent_step_source_units': np.max(np.abs(np.diff(actions, axis=0)), axis=0).tolist(),
            'normalized_actions': raw.tolist(), 'dataset_scale_actions': processed.tolist(),
        }
    report = dict(
        task=TASK, operator_confirmed_left_basket=left_basket,
        status='OFFLINE_DIAGNOSTIC_PRO_TO_S_MAPPING_UNVERIFIED',
        checkpoint=str(MODEL), seed=SEED, active_camera='observation.images.front',
        roi=roi.descriptor(), raw_sha256=hashlib.sha256(jpeg).hexdigest(),
        observation_sha256=hashlib.sha256(metadata).hexdigest(),
        clock_status=observation['clock_status'], host_read_delta_ns=observation['host_read_delta_ns'],
        source_order=SOURCE_ORDER, urdf_joint_order=[joint.attrib['name'] for joint in joints],
        urdf_position_limits_rad=list(zip(lower.tolist(), upper.tolist())),
        output_shape=[1, 50, 6], source_nominal_hz=FPS, diagnostics=diagnostics, actuator_commands=0)
    with destination.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
    print(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observation_folder', type=Path)
    parser.add_argument('--left-basket', choices=['upper', 'lower'], required=True)
    args = parser.parse_args()
    folder = args.observation_folder.resolve()
    if folder.parent != OBSERVATIONS:
        parser.error('use a V1 observation folder on F:')
    predict(folder, args.left_basket)


if __name__ == '__main__':
    main()
