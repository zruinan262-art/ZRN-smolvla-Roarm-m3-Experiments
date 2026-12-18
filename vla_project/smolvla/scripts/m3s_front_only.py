"""在已有录制的同一帧做 Front-only SmolVLA CPU 诊断，动作仅归档。"""
import json
import os
import time

import numpy as np
from PIL import Image
import torch
from lerobot.policies.factory import make_pre_post_processors
from lerobot.policies.smolvla.configuration_smolvla import SmolVLAConfig
from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy

from offline import MODEL, BACKBONE, OUT, ROOT


def main():
    destination = ROOT/'outputs/SMOL-M3S-PREP-001/front-only-frame-0000.json'
    if destination.exists():
        raise FileExistsError(destination)
    sample = json.loads((OUT/'dataset-observations.json').read_text())['samples'][0]
    baseline = json.loads((OUT/'cpu-inference.json').read_text())['samples'][0]
    assert sample['frame_index'] == baseline['frame_index'] == 0
    torch.set_num_threads(min(6, len(os.sched_getaffinity(0))))
    torch.manual_seed(20261208)
    config = SmolVLAConfig.from_pretrained(str(MODEL), local_files_only=True)
    config.device = 'cpu'
    config.vlm_model_name = str(BACKBONE)
    config.load_vlm_weights = False
    policy = SmolVLAPolicy.from_pretrained(str(MODEL), config=config, local_files_only=True, strict=True).eval()
    pre, post = make_pre_post_processors(config, str(MODEL), preprocessor_overrides={
        'device_processor': {'device': 'cpu'},
        'tokenizer_processor': {'tokenizer_name': str(MODEL/'tokenizer')}})
    pixels = np.array(Image.open(OUT/'frame-0000-front.png').convert('RGB'))
    batch = {'task': sample['task'], 'observation.state': torch.tensor(sample['state'], dtype=torch.float32),
             'observation.images.front': torch.from_numpy(pixels).permute(2, 0, 1).float()/255}
    started = time.perf_counter()
    with torch.inference_mode():
        raw = policy.predict_action_chunk(pre(batch))
        processed = post(raw)
    runtime = time.perf_counter()-started
    assert tuple(raw.shape) == tuple(processed.shape) == (1, 50, 6)
    assert torch.isfinite(raw).all() and torch.isfinite(processed).all()
    error = np.abs(processed[0].cpu().numpy()-np.array(sample['reference_chunk']))
    report = dict(scope='RECORDED_TRAINING_EPISODE_ONE_FRAME_FRONT_ONLY', task=sample['task'],
                  source_baseline=str(OUT/'cpu-inference.json'), frame_index=0, seconds=runtime,
                  raw_shape=list(raw.shape), mean_absolute_error_dataset_scale=float(error.mean()),
                  dual_camera_baseline_mae=float(np.mean(baseline['mae'])),
                  dual_camera_baseline_seconds=baseline['inference_with_processors_seconds'],
                  per_joint_mae=error.mean(axis=0).tolist(), raw=raw.tolist(),
                  postprocessed=processed.tolist(), actuation_commands=0)
    with destination.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print({k: v for k, v in report.items() if k not in ('raw','postprocessed')})


if __name__ == '__main__':
    main()
