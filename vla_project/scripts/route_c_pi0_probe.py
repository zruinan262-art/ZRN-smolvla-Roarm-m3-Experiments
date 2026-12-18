"""固定 Waveshare π0 接口的 CPU 验收，模型采样器与归一化仅用测试替身。"""
import json
from pathlib import Path
import time
from types import SimpleNamespace

from app.observation import Frame, Observation
from app.policy import validate_pi0_task, verify_source
from scripts._pi0 import offline

CAMERA = "observation.images.overview"


def main():
    offline()
    source = Path.home() / "lerobot_waveshare"
    verify_source(source)
    import lerobot
    import torch
    from transformers import AutoTokenizer
    from lerobot.common.policies.pi0.modeling_pi0 import OBS_ROBOT, PI0Policy

    assert Path(lerobot.__file__).resolve().is_relative_to(source)
    repo = Path("models/tokenizer_cache/hub/models--google--paligemma-3b-pt-224")
    tokenizer = AutoTokenizer.from_pretrained(repo / "snapshots" / (repo / "refs/main").read_text().strip(),
                                               local_files_only=True)
    from app.checkpoint import TOKENIZER_REVISION
    assert (repo / "refs/main").read_text().strip() == TOKENIZER_REVISION

    accepted = False
    rejected = False
    for repetition in range(1, 80):
        text = "red " * repetition
        size = len(tokenizer(text + "\n", add_special_tokens=True, truncation=False)["input_ids"])
        if size not in (48, 49):
            continue
        try:
            validate_pi0_task(text, tokenizer, 48)
        except ValueError:
            assert size == 49
            rejected = True
        else:
            assert size == 48
            accepted = True
    assert accepted and rejected
    for width in (6, 12):
        state = tuple(float(i + 1) for i in range(width))
        obs = Observation(state, {CAMERA: Frame(90, 160, bytes([255, 0, 0]) * (90*160))},
                          "Pick up the red block.", time.time(), "offline", 0)
        obs.validate(width)
        batch = obs.batch(torch)
        assert OBS_ROBOT == "observation.state"
        assert tuple(batch[CAMERA].shape) == (1, 3, 90, 160)
        assert batch[CAMERA][0, :, 0, 0].tolist() == [1., 0., 0.]
        cfg = SimpleNamespace(image_features={CAMERA: None}, resize_imgs_with_padding=(224,224),
                              empty_cameras=0, max_state_dim=32, n_action_steps=50,
                              tokenizer_max_length=48, adapt_to_pi_aloha=False,
                              action_feature=SimpleNamespace(shape=(width,)))
        trace = []
        def sample(images, masks, tokens, token_masks, padded, noise=None):
            assert images[0].shape == (1,3,224,224) and images[0].min() == -1 and images[0].max() == 1
            assert masks[0].tolist() == [True] and tuple(tokens.shape) == (1,48)
            assert token_masks.dtype == torch.bool
            assert tuple(padded.shape) == (1,32) and padded[0,:width].tolist() == list(state)
            assert not padded[0,width:].any().item()
            trace.append("sample")
            return torch.arange(50*32, dtype=torch.float32).reshape(1,50,32)

        def unnormalize(data):
            assert data["action"].shape == (1,50,width)
            trace.append("fixture_unnormalize")
            return {"action": data["action"] + 1000}

        policy = SimpleNamespace(config=cfg, model=SimpleNamespace(sample_actions=sample),
                                 eval=lambda: None, normalize_inputs=lambda original: original,
                                 unnormalize_outputs=unnormalize, language_tokenizer=tokenizer)
        policy.prepare_images = lambda b: PI0Policy.prepare_images(policy,b)
        policy.prepare_state = lambda b: PI0Policy.prepare_state(policy,b)
        policy.prepare_language = lambda b: PI0Policy.prepare_language(policy,b)
        PI0Policy.reset(policy)
        first = PI0Policy.select_action(policy, batch.copy())
        second = PI0Policy.select_action(policy, batch.copy())
        assert first.tolist() == [[float(1000+i) for i in range(width)]]
        assert second.tolist() == [[float(1032+i) for i in range(width)]]
        assert trace == ["sample", "fixture_unnormalize"] and len(policy._action_queue) == 48
        PI0Policy.reset(policy)
        assert not policy._action_queue
        print(json.dumps({"source": "SYNTHETIC_TEST", "state_width": width, "padded_width": 32,
                          "raw_fixture_shape": [1,50,32], "output_width": width,
                          "tokenizer_boundary_48_accept_49_reject": True,
                          "actual_source_preprocessing": True, "fixture_sampler": True, "fixture_statistics": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
