"""下载复用与 tokenizer 的离线合成回归。"""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.checkpoint import sha256
from scripts import check_tokenizer, fetch_pi0


class AcquisitionTests(unittest.TestCase):
    def test_verified_existing_weight_is_reused_and_corruption_rejected(self):
        import torch
        from safetensors.torch import save_file

        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            weights = root / fetch_pi0.WEIGHT
            save_file({"fixture": torch.ones(2, 3)}, weights)
            (root / "config.json").write_text('{"type":"pi0","max_state_dim":32,"max_action_dim":32}')
            with (patch.object(fetch_pi0, "BASE_SIZE", weights.stat().st_size),
                  patch.object(fetch_pi0, "BASE_SHA256", sha256(weights)),
                  patch("huggingface_hub.hf_hub_download") as download,
                  patch("sys.argv", ["fetch_pi0", name, "--download-weights"]),
                  contextlib.redirect_stdout(io.StringIO())):
                self.assertEqual(fetch_pi0.main(), 0)
                inventory = json.loads((root / "weight-inventory.json").read_text())
                self.assertTrue(inventory["reused"])
                self.assertEqual(inventory["tensors"], {"fixture": {"shape": [2, 3], "dtype": "F32"}})
                self.assertEqual(inventory["stored_elements"], 6)
                self.assertEqual(inventory["dtype_counts"], {"F32": 1})
                truncated = root / "truncated.safetensors"
                truncated.write_bytes(weights.read_bytes()[:-1])
                with (patch.object(fetch_pi0, "BASE_SIZE", truncated.stat().st_size),
                      patch.object(fetch_pi0, "BASE_SHA256", sha256(truncated))):
                    with self.assertRaisesRegex(ValueError, "负载大小"):
                        fetch_pi0.verify_weight(truncated)
                weights.write_bytes(b"invalid")
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                    fetch_pi0.main()
                self.assertEqual(error.exception.code, 2)
                download.assert_not_called()

    def test_bilingual_tokenization_from_temporary_local_fixture(self):
        from tokenizers import Tokenizer, models, pre_tokenizers
        from transformers import PreTrainedTokenizerFast

        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            words = ["[UNK]", "[PAD]", *check_tokenizer.PROMPTS[1].split(), check_tokenizer.PROMPTS[0]]
            vocab = {word: index for index, word in enumerate(dict.fromkeys(words))}
            tokenizer = Tokenizer(models.WordLevel(vocab=vocab, unk_token="[UNK]"))
            tokenizer.pre_tokenizer = pre_tokenizers.WhitespaceSplit()
            PreTrainedTokenizerFast(tokenizer_object=tokenizer, unk_token="[UNK]",
                                    pad_token="[PAD]").save_pretrained(root)
            results = check_tokenizer.encode(root)
            self.assertEqual(tuple(results), check_tokenizer.PROMPTS)
            self.assertEqual(results[check_tokenizer.PROMPTS[0]]["ids"], [vocab[check_tokenizer.PROMPTS[0]]])
            self.assertGreater(len(results[check_tokenizer.PROMPTS[1]]["ids"]), 1)
