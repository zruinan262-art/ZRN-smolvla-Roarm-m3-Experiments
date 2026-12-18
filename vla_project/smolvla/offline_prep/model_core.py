"""001.4 只从磁盘构造 SmolVLA 和处理器。模型批次只含已存在的单摄通道。"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

import numpy as np
import torch
from lerobot.policies.factory import make_pre_post_processors
from lerobot.policies.smolvla.configuration_smolvla import SmolVLAConfig
from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy

from common import BASE, FRONT, STATE, TASK, digest, read, sha
from offline import MODEL as CANDY, BACKBONE
from protocol import CFG, require

BASELINE = BASE / "models/smolvla_base" / read(BASE/"manifests/lerobot--smolvla_base.json")["sha"]
CAM1 = CFG["model_image_key"]
TOKENS = "observation.language.tokens"
MASK = "observation.language.attention_mask"


@dataclass
class Bundle:
    policy: object
    pre: object
    post: object
    device: str
    source: Path


def local_policy(path, device="cpu", stats=None, expert_only=False,fp32=False):
    if os.environ.get("HF_HUB_OFFLINE")!="1" or os.environ.get("TRANSFORMERS_OFFLINE")!="1":
        raise RuntimeError("请用 run.sh 保证本地加载")
    path = Path(path).resolve(strict=True)
    require(path.is_relative_to(BASE.resolve()), "LOCAL_MODEL_ONLY")
    for key in ("config.json","model.safetensors","policy_preprocessor.json","policy_postprocessor.json"):
        if not (path/key).is_file():
            raise FileNotFoundError(path/key)
    torch.set_num_threads(min(5, len(os.sched_getaffinity(0))))
    config = SmolVLAConfig.from_pretrained(str(path),local_files_only=True)
    config.device = device
    config.vlm_model_name = str(BACKBONE)
    config.load_vlm_weights = False
    config.push_to_hub = False
    config.train_expert_only = True
    config.freeze_vision_encoder = True
    require(config.action_feature.shape[0]==6 and config.input_features[STATE].shape[0]==6, "MODEL_AXES")
    require(config.empty_cameras==0 and not config.adapt_to_pi_aloha, "CAMERA_OR_ROBOT_CONFIG")
    policy = SmolVLAPolicy.from_pretrained(str(path),config=config,local_files_only=True,strict=True).eval()
    if fp32:
        # 训练预算明确以 FP32 计算。仅在新建内存副本升精度，不改写任何基座文件。
        policy.float()
        require(all(not p.is_floating_point() or p.dtype==torch.float32 for p in policy.parameters()),"FP32")
    if expert_only:
        # 官方 train_expert_only 还会保留投影层。此次预算严格限定在动作专家本身。
        for name, p in policy.named_parameters():
            p.requires_grad_(p.requires_grad and ".lm_expert." in name)
        require(any(p.requires_grad for p in policy.parameters()), "NO_TRAINABLE_EXPERT")
    tok = path/"tokenizer" if (path/"tokenizer/tokenizer.json").is_file() else BACKBONE
    require((tok/"tokenizer.json").is_file(), "NO_LOCAL_TOKENIZER")
    pre_opts = {"device_processor":{"device":device},
                "tokenizer_processor":{"tokenizer_name":str(tok)}}
    post_opts = {"device_processor":{"device":"cpu"}}
    config_steps = read(path/"policy_preprocessor.json")["steps"]
    if any(s["registry_name"]=="rename_observations_processor" for s in config_steps):
        pre_opts["rename_observations_processor"] = {"rename_map":{FRONT:CAM1}}
    # 部分基础权重的原始预处理器没有 rename 步骤，在 batch 边界统一做一次别名转换。
    if stats is not None:
        custom = {name:{k:np.asarray(v,dtype=np.float32) for k,v in stats[name].items() if k in ("mean","std","min","max")}
                  for name in (STATE,"action")}
        for params in custom.values():
            for k in ("mean","std"):
                require(params[k].shape==(6,) and np.isfinite(params[k]).all(), "STATS_SHAPE")
            require((params["std"]>1e-7).all(), "DEGENERATE_TRAIN_STATS")
        pre_opts["normalizer_processor"] = {"stats":custom}
        post_opts["unnormalizer_processor"] = {"stats":{"action":custom["action"]}}
    pre,post = make_pre_post_processors(config,str(path),preprocessor_overrides=pre_opts,
                                         postprocessor_overrides=post_opts)
    return Bundle(policy,pre,post,device,path)


def batch_of(bundle, image, state, task=TASK, actions=None, pad=None):
    # 向原版处理器提供单样本的 CHW float32 图和物理量，不进行第二次 π-g。
    if isinstance(image,np.ndarray):
        image = torch.from_numpy(image.copy()).permute(2,0,1).float()/255
    args = {FRONT:image, STATE:torch.as_tensor(state,dtype=torch.float32), "task":task}
    if actions is not None:
        args["action"] = torch.as_tensor(actions,dtype=torch.float32).reshape(1,-1,6)
    batch = bundle.pre(args)
    if FRONT in batch and CAM1 not in batch:
        batch[CAM1] = batch.pop(FRONT)
    if pad is not None:
        batch["action_is_pad"] = torch.as_tensor(pad,dtype=torch.bool,device=bundle.device).reshape(1,-1)
    require([k for k in batch if k.startswith("observation.images.")] == [CAM1], "SINGLE_FRONT")
    require(batch[STATE].shape==(1,6) and batch[TOKENS].shape==batch[MASK].shape and
            batch[TOKENS].shape[0]==1 and bool(batch[MASK].any()), "BATCH_SHAPE")
    return batch


def noise_for(bundle, seed):
    cfg=bundle.policy.config
    x = torch.randn((1,cfg.chunk_size,cfg.max_action_dim), generator=torch.Generator().manual_seed(seed))
    return x.to(bundle.device),digest(x.numpy().tobytes())


def memory(policy):
    params=list(policy.named_parameters())
    num=sum(v.numel() for _,v in params)
    expert=sum(v.numel() for n,v in params if ".lm_expert." in n and v.requires_grad)
    trainable=sum(v.numel() for n,v in params if v.requires_grad)
    mib=1024**2
    # FP32 权重、梯度、AdamW 两个一阶/二阶状态。未计激活、工作区、分配器和显示占用。
    def item(n):
        return dict(trainable=n, fp32_static_mib=round((4*num+12*n)/mib,2),
                    room_before_activations_mib=round(4096-(4*num+12*n)/mib,2),
                    frozen_fp16_expert_fp32_static_mib=round((2*(num-n)+16*n)/mib,2))
    return dict(parameters=num, actual_param_mib=round(sum(v.numel()*v.element_size() for _,v in params)/mib,2),
                dtypes=sorted({str(v.dtype) for _,v in params}), full=item(num), defaults=item(trainable),
                expert_only=item(expert), training_vram_peak="UNMEASURED",device=str(next(policy.parameters()).device))


def predict(bundle, batch, seed):
    bundle.policy.reset()
    noise,key=noise_for(bundle,seed)
    with torch.inference_mode():
        raw=bundle.policy.predict_action_chunk(batch, noise=noise.clone())
        out=bundle.post(raw.clone())
        require(tuple(raw.shape)==tuple(out.shape)==(1,bundle.policy.config.chunk_size,6)
                and bool(torch.isfinite(raw).all()) and bool(torch.isfinite(out).all()), "PREDICTION_INVALID")
    return out.detach().cpu().numpy()[0],key
