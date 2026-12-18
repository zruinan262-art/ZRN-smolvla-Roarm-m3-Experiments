"""实际安装的 Waveshare API 和小型 safetensors fixture 回归。"""
import json
from pathlib import Path
import socket
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.checkpoint import (TOKENIZER_REVISION, check_shapes, inspect_checkpoint,
                            sha256, verify_tokenizer_cache)
from app.control import Action
from app.data import DatasetAdapter, DatasetRecorder
from app.observation import Frame, Observation
from app.policy import PI0PolicyAdapter
from app.transport import MAX_MESSAGE, _receive, _encode
from scripts.load_model import smoke_predict
from scripts.train_one_step import build_command

CAMERA = "observation.images.fixture"
TASK = "合成验收：移动测试方块。"


def recording(width, session, offsets=(0.0, 0.12, 0.19), sequences=(10, 11, 12), *, clock=False, task=TASK):
    recorder = DatasetRecorder(width)
    for offset, seq in zip(offsets, sequences):
        state = tuple(float(i + seq) for i in range(width))
        stamp = 1_000.0 + offset
        obs = Observation(state, {CAMERA: Frame(8, 8, bytes([seq % 256]) * (8 * 8 * 3))},
                          task, stamp, session, seq)
        # 仅 fixture 模拟遥操作契约。写入目录仍有不可用于训练的合成标记。
        action = Action(state, "teleop", "degree", "absolute_joint", session, seq, stamp, 1.0)
        recorder.append(obs, action, sample_monotonic_ns=round(offset * 1e9) if clock else None)
    return recorder


class DatasetRuntimeTests(unittest.TestCase):
    def test_official_episode_timestamps_and_both_widths(self):
        from lerobot.common.datasets.lerobot_dataset import LeRobotDataset
        for width in (6, 12):
            with self.subTest(width=width), TemporaryDirectory() as folder:
                root = Path(folder) / "SYNTHETIC_TEST_timestamp"
                repo_id = "local/SYNTHETIC_TEST"
                adapter = DatasetAdapter.create(root, repo_id, width, 10, {CAMERA: (8, 8)}, False)
                (root / "SYNTHETIC_TEST.json").write_text('{"real_demonstration": false}')
                adapter.write_episode(recording(width, "session1", clock=True))
                adapter.write_episode(recording(width, "session2", sequences=(1, 2, 3),
                                                task="Pick up the red block."))
                dataset = LeRobotDataset(repo_id, root=root, local_files_only=True, video_backend="pyav")
                self.assertEqual(dataset.meta.info["codebase_version"], "v2.1")
                self.assertEqual(dataset.meta.total_episodes, 2)
                self.assertEqual(len(dataset), 6)
                sidecar = root / "capture_diagnostics/episode_000000.jsonl"
                self.assertEqual([json.loads(row)["sample_monotonic_ns"]
                                  for row in sidecar.read_text().splitlines()], [0, 120_000_000, 190_000_000])
                for index in range(6):
                    row = dataset[index]
                    self.assertAlmostEqual(row["timestamp"].item(), (index % 3) / 10)
                    self.assertEqual(row["episode_index"].item(), index // 3)
                    self.assertEqual(tuple(row["observation.state"].shape), (width,))
                    self.assertEqual(tuple(row["action"].shape), (width,))
                    self.assertEqual(row["task"], TASK if index < 3 else "Pick up the red block.")
                    seq = 10 + index if index < 3 else index - 2
                    self.assertEqual(float(row["observation.state"][0]), seq)
                    self.assertEqual(float(row["action"][0]), seq)
                    self.assertAlmostEqual(float(row[CAMERA][0, 0, 0]), seq / 255)

    def test_interrupted_episode_blocks_new_episode(self):
        with TemporaryDirectory() as folder:
            root = Path(folder) / "SYNTHETIC_TEST_interruption"
            adapter = DatasetAdapter.create(root, "local/SYNTHETIC_TEST", 6, 10, {CAMERA: (8, 8)}, False)
            (root / "SYNTHETIC_TEST.json").touch()
            with patch.object(adapter.dataset, "add_frame", side_effect=OSError("fixture interruption")):
                with self.assertRaises(OSError):
                    adapter.write_episode(recording(6, "first", clock=True))
            self.assertTrue((root / "capture_diagnostics/episode_000000.pending").is_file())
            with self.assertRaisesRegex(ValueError, "未完成 episode"):
                adapter.write_episode(recording(6, "next", clock=True))

    def test_bad_capture_time_or_sequence_leaves_buffer_untouched(self):
        dataset = Mock(fps=10, features={
            "observation.state": {"shape": (6,)}, "action": {"shape": (6,)},
            CAMERA: {"shape": (8, 8, 3)},
        })
        adapter = DatasetAdapter(dataset, 6)
        for offsets, seq, message in (
            ((0.0, 0.0, 0.2), (10, 11, 12), "严格递增"),
            ((0.0, 0.17, 0.2), (10, 11, 12), "半帧"),
            ((0.0, 0.1, 0.2), (10, 12, 13), "连续帧"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                adapter.write_episode(recording(6, "session", offsets, seq))
        dataset.add_frame.assert_not_called()
        dataset.save_episode.assert_not_called()

    def test_training_refuses_marker_even_if_directory_is_renamed(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "SYNTHETIC_TEST.json").touch()
            cfg = json.loads(Path("config/cloud_pi0.json").read_text())
            cfg.update(checkpoint=folder, checkpoint_revision="a" * 40, dataset_root=folder,
                       stats_reviewed=True, camera_fields=[CAMERA])
            with patch("scripts.train_one_step.verify_source"), self.assertRaisesRegex(ValueError, "SYNTHETIC_TEST"):
                build_command(cfg, root / "output")

    def test_training_rejects_pending_capture(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            diagnostics = root / "capture_diagnostics"
            diagnostics.mkdir()
            (diagnostics / "episode_000000.pending").touch()
            cfg = json.loads(Path("config/cloud_pi0.json").read_text())
            cfg.update(checkpoint=folder, checkpoint_revision="a" * 40, dataset_root=folder,
                       stats_reviewed=True, camera_fields=[CAMERA])
            with patch("scripts.train_one_step.verify_source"), self.assertRaisesRegex(ValueError, "未完成"):
                build_command(cfg, root / "output")


class MessageContractTests(unittest.TestCase):
    def test_read_rejects_oversize_and_bad_version(self):
        import time
        for frame, message in ((struct.pack("!I", MAX_MESSAGE + 1), "大小"),
                               (_encode({"version": -1}), "版本")):
            left, right = socket.socketpair()
            with left, right:
                left.sendall(frame)
                with self.assertRaisesRegex(ValueError, message):
                    _receive(right, time.monotonic() + 1)


class CheckpointRuntimeTests(unittest.TestCase):
    def test_smoke_uses_offline_rgb_and_resets_both_widths(self):
        for width in (6, 12):
            policy = Mock(width=width)
            policy.model.config.image_features = {CAMERA: SimpleNamespace(shape=(3, 8, 12))}
            policy.predict.return_value = SimpleNamespace(values=(0.0,) * width)
            self.assertEqual(smoke_predict(policy), width)
            obs = policy.predict.call_args.args[0]
            obs.validate(width)
            self.assertEqual(obs.images[CAMERA], Frame(8, 12, bytes(3 * 8 * 12)))
            self.assertEqual(policy.reset.call_count, 2)

    def test_tokenizer_ref_requires_the_reviewed_snapshot(self):
        with patch("huggingface_hub.try_to_load_from_cache", return_value=None) as lookup:
            with self.assertRaisesRegex(ValueError, "revision"):
                verify_tokenizer_cache()
            lookup.return_value = "/cache/snapshots/other/tokenizer.json"
            with self.assertRaises(ValueError):
                verify_tokenizer_cache()
            with TemporaryDirectory() as folder:
                snapshot = Path(folder) / TOKENIZER_REVISION
                snapshot.mkdir()
                lookup.side_effect = lambda repo, name, revision: str(snapshot / name)
                (snapshot / "tokenizer.json").touch()
                with self.assertRaisesRegex(ValueError, "tokenizer_config.json"):
                    verify_tokenizer_cache()
                (snapshot / "tokenizer_config.json").touch()
                verify_tokenizer_cache()

    def test_manifest_header_shapes_and_strict_missing_keys(self):
        import torch
        from safetensors.torch import load_model, save_file
        from app.checkpoint import BASE_REVISION
        with TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "config.json"
            weights = root / "model.safetensors"
            config.write_text(json.dumps({
                "type": "pi0", "max_state_dim": 32, "max_action_dim": 32,
                "input_features": {"observation.state": {"type": "STATE", "shape": [6]},
                                   CAMERA: {"type": "VISUAL", "shape": [3, 8, 8]}},
                "output_features": {"action": {"type": "ACTION", "shape": [6]}},
                "normalization_mapping": {"VISUAL": "IDENTITY", "STATE": "MEAN_STD", "ACTION": "MEAN_STD"},
            }))
            save_file({"weight": torch.ones(2, 3)}, weights)
            binding = dict(weight_size_bytes=weights.stat().st_size, weight_sha256=sha256(weights),
                           config_sha256=sha256(config), camera_fields=[CAMERA],
                           joint_names=[f"joint_{i}" for i in range(6)],
                           stats_reviewed=True, stats_source="test fixture")
            _, shapes = inspect_checkpoint(root, "a" * 40, 6, binding)
            self.assertEqual(shapes, {"weight": (2, 3)})
            with self.assertRaisesRegex(ValueError, "固定大小"):
                inspect_checkpoint(root, BASE_REVISION, 6, binding)
            with self.assertRaisesRegex(ValueError, "SHA256"):
                inspect_checkpoint(root, "a" * 40, 6, {**binding, "weight_sha256": "0" * 64})
            with self.assertRaisesRegex(ValueError, "schema"):
                inspect_checkpoint(root, "a" * 40, 12, binding)
            with self.assertRaisesRegex(ValueError, "形状不符"):
                check_shapes(shapes, torch.nn.Linear(3, 4).state_dict())
            with self.assertRaisesRegex(ValueError, "多余键"):
                check_shapes({"other": (2, 3)}, torch.nn.Linear(3, 2).state_dict())
            with self.assertRaisesRegex(RuntimeError, "Missing key.*bias"):
                load_model(torch.nn.Linear(3, 2), weights, strict=True)
            module = torch.nn.Linear(3, 2, bias=False)
            check_shapes(shapes, module.state_dict())
            self.assertEqual(load_model(module, weights, strict=True), (set(), []))
            self.assertTrue(torch.equal(module.weight, torch.ones(2, 3)))

            import lerobot
            from lerobot.common.policies.pi0 import modeling_pi0
            official_load = modeling_pi0.PI0Policy._load_as_safetensor

            class TinyPolicy(torch.nn.Module):
                # 复用官方严格加载入口，避免为回归测试创建完整 π0。
                _load_as_safetensor = staticmethod(official_load)

                def __init__(self, cfg):
                    super().__init__()
                    self.config = cfg
                    self.projection = torch.nn.Linear(3, 2)
                    self.normalize_inputs = torch.nn.ModuleDict({
                        "test": torch.nn.ParameterDict({
                            "std": torch.nn.Parameter(torch.ones(1), requires_grad=False),
                        }),
                    })
                    self.normalize_targets = torch.nn.Identity()
                    self.unnormalize_outputs = torch.nn.Identity()

            tensors = {
                "projection.weight": torch.ones(2, 3),
                "projection.bias": torch.zeros(2),
                "normalize_inputs.test.std": torch.ones(1),
            }
            save_file(tensors, weights)
            binding.update(weight_size_bytes=weights.stat().st_size, weight_sha256=sha256(weights))
            model = PI0PolicyAdapter(Path(lerobot.__file__).resolve().parents[1], root, 6, "a" * 40,
                                     unit="degree", semantics="absolute_joint", binding=binding)
            with (patch("app.policy.verify_source"), patch("app.policy.verify_tokenizer_cache"),
                  patch("app.policy.verify_statistics", return_value={}),
                  patch.object(modeling_pi0, "PI0Policy", TinyPolicy),
                  patch.dict("os.environ", {"HF_HUB_OFFLINE": "1"})):
                model.load()
                self.assertEqual(model.image_keys, {CAMERA})
                self.assertFalse(model.model.training)
                self.assertTrue(torch.equal(model.model.projection.weight, torch.ones(2, 3)))
                tensors["normalize_inputs.test.std"].zero_()
                save_file(tensors, weights)
                binding["weight_sha256"] = sha256(weights)
                with self.assertRaisesRegex(RuntimeError, "归一化统计无效"):
                    model.load()
                self.assertIsNone(model.model)
