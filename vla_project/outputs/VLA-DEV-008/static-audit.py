from collections import Counter
import json
from pathlib import Path
import struct
import torch
from transformers import GemmaForCausalLM, PaliGemmaForConditionalGeneration
from lerobot.common.policies.pi0.paligemma_with_expert import PaliGemmaWithExpertConfig
from lerobot.configs.policies import PreTrainedConfig
from lerobot.common.policies.pi0.configuration_pi0 import PI0Config
from app.checkpoint import read_tensor_header
from scripts.load_model import BASE_CONFIG_SHA256
from app.checkpoint import sha256

root = Path("models/pi0_old_8f50aac")
weights = root / "model.safetensors"
header = read_tensor_header(weights)
record = json.loads((root / "weight-verification.json").read_text())
assert header == record["tensors"] and weights.stat().st_size == record["size"]
assert sha256(root / "config.json") == BASE_CONFIG_SHA256
assert (root / "config.json").read_bytes() == Path("config/pi0-pre-migration-config.json").read_bytes()
config = PreTrainedConfig.from_pretrained(root, local_files_only=True, cli_overrides=["--device=cpu"])
assert isinstance(config, PI0Config) and not config.input_features and not config.output_features
with weights.open("rb") as stream:
    metadata = json.loads(stream.read(struct.unpack("<Q", stream.read(8))[0]))["__metadata__"]

components = PaliGemmaWithExpertConfig()
expected = {}
def add(prefix, module):
    for name, tensor in module.state_dict().items():
        assert tensor.device.type == "meta"
        expected[prefix + name] = list(tensor.shape)

with torch.device("meta"):
    add("model.paligemma_with_expert.paligemma.", PaliGemmaForConditionalGeneration(components.paligemma_config))
    expert = GemmaForCausalLM(components.gemma_expert_config)
    expert.model.embed_tokens = None
    add("model.paligemma_with_expert.gemma_expert.", expert)
    p, s, a = config.proj_width, config.max_state_dim, config.max_action_dim
    for key, inp, out in (("state_proj", s, p), ("action_in_proj", a, p),
                          ("action_out_proj", p, a), ("action_time_mlp_in", 2*p, p),
                          ("action_time_mlp_out", p, p)):
        add(f"model.{key}.", torch.nn.Linear(inp, out))

missing = sorted(expected.keys() - header.keys())
extra = sorted(header.keys() - expected.keys())
mismatched = sorted(key for key in header.keys() & expected.keys() if header[key]["shape"] != expected[key])
groups = Counter()
for key in header:
    parts = key.split(".")
    groups[".".join(parts[2:4]) if parts[1] == "paligemma_with_expert" else parts[1]] += 1
assert not extra and not mismatched
print(json.dumps(dict(keys=len(header), expected=len(expected), groups=groups, missing=missing,
                      alias_metadata={k:metadata.get(k) for k in missing}, extra=extra, mismatched=mismatched,
                      dtypes=Counter(x["dtype"] for x in header.values()),
                      normalization_keys=[k for k in header if k.startswith(("normalize_", "unnormalize_"))]),
                 indent=2))
