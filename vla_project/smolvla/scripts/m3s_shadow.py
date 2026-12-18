"""M3S-PHONE-001 的本地旁观进程。输入为已落盘的观测，输出仅供诊断。"""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys
import time

# 模型与预处理器只从本地 V1.4 使用过的快照加载。进程没有设备地址或运动接口。
CACHE = '/mnt/f/VLA_Resources/SmolVLA/cache'
os.environ.update(HF_HOME=CACHE+'/huggingface', MPLCONFIGDIR=CACHE+'/matplotlib',
                  HF_HUB_OFFLINE='1', HF_DATASETS_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', CUDA_VISIBLE_DEVICES='', TOKENIZERS_PARALLELISM='false')
import numpy as np
from PIL import Image
import torch
from m3s_v1_predict import (BACKBONE, CAM, MODEL, TASK, WIRE_ORDER, SEED, ROOT,
                            SmolVLAConfig, SmolVLAPolicy, load_roi, make_pre_post_processors)

SESSIONS = ROOT/'outputs/M3S-PHONE-001'
FRONT = 'observation.images.front'
MAX_DELTA = 50_000_000  # 只约束主机接收时差，不保证曝光与舵机采样同步。


def checked_input(job):
    meta = json.loads((job/'observation.json').read_bytes())
    data = (job/'raw.jpg').read_bytes()
    if (meta['task'] != TASK or meta['image_resolution'] != [1920, 1080] or
            hashlib.sha256(data).hexdigest() != meta['sha256'] or
            meta['action_adapter'] != 'LOCKED' or meta['actuator_commands'] != 0):
        raise ValueError('invalid observation provenance')
    with Image.open(io.BytesIO(data)) as image:
        if image.format != 'JPEG' or image.size != (1920,1080):
            raise ValueError('CAM-001 image required')
        roi = load_roi(CAM/'roi.json')
        if not roi or roi.xywh != (800,4,1088,1055) or roi.source_size != image.size:
            raise ValueError('unexpected formal ROI')
        pixels = roi.apply(np.asarray(image.convert('RGB'))).copy()
    state = meta.get('wire_state')
    sdk = None
    if state is None:
        if meta['source'] != 'LIVE_CAMERA_ONLY':
            raise ValueError('missing state')
    else:
        if (meta['source'] not in ('ARCHIVED_PAIR','PASSIVE_PAIR') or
                meta['joint_names'] != WIRE_ORDER or meta['wire_state_unit'] != 'rad' or
                state['overcurrent'] is not False or state['overtemperature'] is not False or
                type(state['voltage_alarm']) is not int or state['voltage_alarm'] != 0):
            raise ValueError('invalid state or alarm')
        delta = meta['camera_mailbox_read_monotonic_ns'] - state['received_monotonic_ns']
        if abs(delta) > MAX_DELTA or delta != meta['host_read_delta_ns']:
            raise ValueError('observation outside host receive window')
        wire = state['positions_rad']
        if len(wire) != 6 or not all(type(x) in (int,float) and math.isfinite(x) for x in wire):
            raise ValueError('invalid joint values')
        sdk = list(wire)
        sdk[5] = math.pi - wire[5]  # S SDK 张开角，仅转换模型输入。
    return meta, torch.from_numpy(pixels).permute(2,0,1).float()/255, sdk, roi.descriptor()


class Shadow:
    def __init__(self):
        torch.set_num_threads(min(6,len(os.sched_getaffinity(0))))
        config = SmolVLAConfig.from_pretrained(str(MODEL), local_files_only=True)
        config.device = 'cpu'
        config.vlm_model_name = str(BACKBONE)
        config.load_vlm_weights = False
        self.policy = SmolVLAPolicy.from_pretrained(
            str(MODEL), config=config, local_files_only=True, strict=True).eval()
        self.pre, self.post = make_pre_post_processors(config, str(MODEL), preprocessor_overrides={
            'device_processor': {'device':'cpu'},
            'tokenizer_processor': {'tokenizer_name': str(MODEL/'tokenizer')}})

    @torch.inference_mode()
    def run(self, job):
        meta, front, sdk, roi = checked_input(job)
        self.policy.reset()
        torch.manual_seed(SEED)
        start = time.perf_counter()
        result = dict(source=meta['source'], image_sha256=meta['sha256'], checkpoint=str(MODEL),
                      observation_sha256=hashlib.sha256((job/'observation.json').read_bytes()).hexdigest(),
                      camera_sequence=meta['camera']['sequence'], roi=roi, device='cpu',
                      action_adapter='LOCKED', actuator_commands=0, hardware_approved=False,
                      mapping_verified=False, model_input='front', seed=SEED)
        if sdk is None:
            # 断电时只走实际视觉编码器。禁止填零或挪用历史六轴生成当下的动作。
            # 原预处理器会把 front 映射到 camera1。只读该映射，避免构造假状态。
            steps = json.loads((MODEL/'policy_preprocessor.json').read_text())['steps']
            rename = next(s['config']['rename_map'] for s in steps
                          if s['registry_name'] == 'rename_observations_processor')
            images, masks = self.policy.prepare_images({rename[FRONT]:front.unsqueeze(0)})
            if not masks[0].all():
                raise ValueError('missing front camera')
            features = self.policy.model.vlm_with_expert.embed_image(images[0])
            if features.ndim != 3 or not torch.isfinite(features).all() or not features.numel():
                raise ValueError('bad visual features')
            result.update(stage='VISION_ENCODER_ONLY', feature_shape=list(features.shape),
                          feature_norm=float(features.float().norm()), action_chunks=0)
        else:
            raw = self.policy.predict_action_chunk(self.pre({
                'task':TASK, FRONT:front, 'observation.state':torch.tensor(sdk,dtype=torch.float32)}))
            outputs = self.post(raw)
            if (tuple(raw.shape) != (1,50,6) or outputs.shape != raw.shape or
                    not torch.isfinite(raw).all() or not torch.isfinite(outputs).all()):
                raise ValueError('invalid prediction')
            # 仅留原数据集尺度的预测，绝不生成舵机控制包。
            result.update(stage='DIAGNOSTIC_PREDICTION', task=TASK, state_input=sdk,
                          host_read_delta_ns=meta['host_read_delta_ns'], action_chunks=1,
                          prediction_shape=list(outputs.shape), dataset_prediction=outputs[0].tolist())
        result['inference_seconds'] = time.perf_counter()-start
        with (job/'prediction.json').open('x') as f:
            json.dump(result, f, allow_nan=False, indent=2)
        return result['stage']


def main():
    session = Path(sys.argv[1]).resolve()
    if session.parent != SESSIONS.resolve() or not session.is_dir():
        raise ValueError('use an M3S-PHONE-001 local session')
    model = Shadow()
    print('SHADOW_READY',flush=True)
    # 父进程只传本次会话下的编号。模型调用与图像/遥测采集各自运行。
    for line in sys.stdin:
        key = line.strip()
        job = (session/key).resolve()
        if not key.isascii() or not key.isdecimal() or job.parent != session:
            raise ValueError('unexpected observation ID')
        try:
            outcome = model.run(job)
        except Exception as exc:
            outcome = 'REJECTED_'+type(exc).__name__
            print(f'{key} {outcome}: {exc}', file=sys.stderr,flush=True)
        print(f'SHADOW_RESULT {key} {outcome}',flush=True)


if __name__ == '__main__':
    main()
