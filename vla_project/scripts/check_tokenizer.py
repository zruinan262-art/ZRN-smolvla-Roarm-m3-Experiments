"""在专用 Hub 快照中验证中文、英文及最小文件集，全程离线。"""
import argparse
import json
from pathlib import Path
import os
from types import SimpleNamespace

from app.checkpoint import TOKENIZER_REPO, TOKENIZER_REVISION, sha256, verify_tokenizer_cache
from app.policy import validate_pi0_task
from ._pi0 import offline

FILES = ("tokenizer.json", "tokenizer_config.json")
PROMPTS = ("抓取红色积木。", "Pick up the red block.")


REAL_PROMPTS = (*PROMPTS, "Pick up the red block and put it in the tray.", "抓取红色积木并放入托盘。")


def encode(folder: Path, prompts=PROMPTS) -> dict:
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True, token=False, use_fast=True)
    results = {}
    for prompt in prompts:
        # 固定 Waveshare 的语言路径追加换行，最大长度为 48。
        ids = tokenizer(prompt + "\n")["input_ids"]
        if not ids or len(ids) > 48 or not set(ids).difference(tokenizer.all_special_ids):
            raise ValueError("指令编码为空、全部未知或超过固定 π0 长度")
        padded = tokenizer(prompt + "\n", padding="max_length", padding_side="right", max_length=48)
        mask = padded["attention_mask"]
        if (len(padded["input_ids"]) != 48 or mask != [1] * len(ids) + [0] * (48 - len(ids))
                or padded["input_ids"][:len(ids)] != ids):
            raise ValueError("右侧 padding 或 attention mask 不符合固定 π0 契约")
        results[prompt] = {"ids": ids, "padded_ids": padded["input_ids"], "attention_mask": mask,
                           "decoded": tokenizer.decode(ids, skip_special_tokens=True)}
    # 官方入口未启用静默截断。这里另外检查显式截断的诊断行为。
    overlong = tokenizer((PROMPTS[1] + " ") * 60, truncation=True, max_length=48)["input_ids"]
    if len(overlong) != 48:
        raise ValueError("长指令截断诊断未得到 48 个 token")
    return results


def verify_pi0_language(results: dict) -> dict:
    import torch
    from lerobot.common.policies.pi0.configuration_pi0 import PI0Config
    from lerobot.common.policies.pi0.modeling_pi0 import OBS_ROBOT, PI0Policy
    from transformers import AutoTokenizer

    # 用轻量对象提供官方方法所需的两个属性，避免构造策略或读取权重。
    tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_REPO, local_files_only=True, token=False)
    config = PI0Config()
    assert config.tokenizer_max_length == 48
    assert tokenizer.is_fast and tokenizer.pad_token_id is not None
    policy = SimpleNamespace(language_tokenizer=tokenizer, config=config)
    batch = {OBS_ROBOT: torch.empty((len(results), 0)), "task": list(results)}
    tokens, masks = PI0Policy.prepare_language(policy, batch)
    assert tokens.shape == masks.shape == (len(results), 48)
    assert tokens.dtype == torch.int64 and masks.dtype == torch.bool

    # 比较仓库名加载和固定快照路径加载，并检查完整句子与换行。
    for prompt, record, row, mask in zip(results, results.values(), tokens, masks):
        assert row.tolist() == record["padded_ids"]
        assert mask.tolist() == record["attention_mask"]
        assert row[~mask].tolist() == [tokenizer.pad_token_id] * (48 - len(record["ids"]))
        assert record["decoded"] == prompt + "\n"
        assert tokenizer.unk_token_id not in record["ids"]
    batch["task"] = [prompt + "\n" for prompt in results]
    newline_tokens, newline_masks = PI0Policy.prepare_language(policy, batch)
    assert torch.equal(tokens, newline_tokens) and torch.equal(masks, newline_masks)

    # 单独验证显式截断。官方方法对超长单句保留完整序列。
    long_prompt = (PROMPTS[1] + " ") * 60
    batch["task"] = [long_prompt]
    long_ids, _ = PI0Policy.prepare_language(policy, batch)
    truncated = tokenizer(long_prompt + "\n", truncation=True, max_length=48)["input_ids"]
    assert long_ids.shape[1] > 48 and truncated == long_ids[0, :48].tolist()
    # “ move” 每次贡献一个 token。另计 BOS 与换行。
    boundary = "Move" + " move" * 45
    assert validate_pi0_task(boundary, tokenizer, 48) == 48
    assert validate_pi0_task(boundary + "\n", tokenizer, 48) == 48
    batch["task"] = [boundary]
    boundary_ids, boundary_mask = PI0Policy.prepare_language(policy, batch)
    assert boundary_ids.shape == (1, 48) and boundary_mask.all().item()
    for prompt, expected in (("", "非空"), (" \n", "非空"),
                             (boundary + " move", "49 token"), (long_prompt, "363 token")):
        try:
            validate_pi0_task(prompt, tokenizer, 48)
        except ValueError as exc:
            assert expected in str(exc)
        else:
            raise AssertionError(f"期望拒绝：{expected}")
    for prompt, record in results.items():
        assert validate_pi0_task(prompt, tokenizer, 48) == len(record["ids"])
    return {
        "source": PI0Policy.prepare_language.__code__.co_filename,
        "class": type(tokenizer).__name__, "shape": list(tokens.shape),
        "ids_dtype": str(tokens.dtype), "mask_dtype": str(masks.dtype),
        "pad_token_id": tokenizer.pad_token_id, "explicit_truncation_length": len(truncated),
        "official_long_prompt_length": long_ids.shape[1], "newline_verified": True,
        "project_guard": {"accepted_boundary": 48, "rejected_lengths": [49, 363],
                          "rejects_empty_and_whitespace": True},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="项目专用 HF_HUB_CACHE 目录")
    args = parser.parse_args()
    offline()
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_CACHE"] = str(args.cache.resolve())
    snapshot = args.cache.resolve() / "models--google--paligemma-3b-pt-224/snapshots" / TOKENIZER_REVISION
    try:
        missing = [name for name in FILES if not (snapshot / name).is_file()]
        if missing:
            raise ValueError("固定 tokenizer 缓存缺少 " + ", ".join(missing))
        verify_tokenizer_cache()
        results = encode(snapshot, REAL_PROMPTS)
        language = verify_pi0_language(results)
        print(json.dumps({"snapshot": str(snapshot), "language": language,
                          "files": {name: {"bytes": (snapshot / name).stat().st_size,
                                            "sha256": sha256(snapshot / name)} for name in FILES},
                          "prompts": results}, ensure_ascii=False))
    except (AssertionError, ImportError, OSError, ValueError, RuntimeError, TypeError) as exc:
        parser.exit(2, f"tokenizer 验收未通过：{type(exc).__name__} {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
