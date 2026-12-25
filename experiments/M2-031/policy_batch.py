"""Inference recipe for a preloaded SmolVLA bundle.

This optional adapter documents M2-031 inference. The public physics example
does not import torch. Users must supply the original trained bundle and its
batch_of preprocessor. No file is downloaded by this module.
"""

PROMPT = 'Put the red ball into the left basket.'


def predict(bundle, batch_of, observations):
    """Run a one-second chunk for each (RGB image, joint vector, seed).

    Images are uint8 arrays of shape (256, 256, 3), joint states are in radians.
    Caller must have loaded step 800 in CPU float32 mode with chunk_size and
    n_action_steps both set to five. The bundle must include the training stats.
    """
    import numpy as np
    import torch

    policy = bundle.policy
    if policy.config.chunk_size != 5 or policy.config.n_action_steps != 5:
        raise ValueError('Use the archived five-step action horizon.')
    inputs, noise = [], []
    for rgb, joints, seed in observations:
        if rgb.shape != (256, 256, 3) or rgb.dtype != np.uint8 or len(joints) != 6:
            raise ValueError('Expected one current RGB observation and six joint angles.')
        inputs.append(batch_of(bundle, rgb, np.float32(joints), task=PROMPT))
        # Preserve the historical 10-step noise allocation and take its first five.
        generator = torch.Generator().manual_seed(int(seed))
        sample = torch.randn((1, 10, policy.config.max_action_dim), generator=generator)
        noise.append(sample[:, :5].clone())
    batch = {key: torch.cat([row[key] for row in inputs])
             for key, value in inputs[0].items() if torch.is_tensor(value)}
    policy.eval()
    policy.reset()
    with torch.inference_mode():
        prediction = policy.predict_action_chunk(batch, noise=torch.cat(noise))
        result = bundle.post(prediction.clone()).cpu().numpy()
    if result.shape != (len(inputs), 5, 6) or not np.isfinite(result).all():
        raise ValueError('Invalid predicted actions.')
    return result
