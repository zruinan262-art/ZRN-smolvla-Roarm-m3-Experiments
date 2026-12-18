"""仅测试本次迁移模块。夹具无需 GPU 或联网。"""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.checkpoint import sha256
from migration import __main__ as migration


class MigrationTest(unittest.TestCase):
    def test_dry_run_does_not_create_root_or_run_commands(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "absent"
            with patch("sys.argv", ["migration", "bootstrap", "--root", str(root)]), \
                    patch.object(migration, "run") as run, redirect_stdout(io.StringIO()) as output:
                self.assertEqual(migration.main(), 0)
            self.assertIn("DRY_RUN", output.getvalue())
            self.assertFalse(root.exists())
            run.assert_not_called()

    def test_resume_isolation_and_reuse(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            weights = root / migration.WEIGHT
            legacy = root / (migration.WEIGHT + ".partial")
            hub = root / ".cache/huggingface/download"
            hub.mkdir(parents=True)
            resume = hub / "fixed.incomplete"
            resume.write_bytes(b"hub")
            weights.write_bytes(b"verified")
            entry = {"bytes": 8, "sha256": sha256(weights)}
            with patch.dict(migration.MANIFEST, models={"files": {weights.name: entry}}):
                self.assertTrue(migration.recover_model(root, False))
                weights.write_bytes(b"bad")
                legacy.write_bytes(b"scp")
                with self.assertRaises(ValueError):
                    migration.recover_model(root, False)
                with redirect_stdout(io.StringIO()):
                    self.assertFalse(migration.recover_model(root, True))
                self.assertFalse(weights.exists())
                self.assertFalse(legacy.exists())
                self.assertEqual(resume.read_bytes(), b"hub")
                self.assertEqual(sorted(p.read_bytes() for p in root.glob(".quarantine-*/*")),
                                 [b"bad", b"scp"])
                weights.write_bytes(b"verified")
                self.assertTrue(migration.recover_model(root, True))

    def test_apply_lock_releases_after_failure(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            with migration.apply_lock(root):
                with self.assertRaises(BlockingIOError), migration.apply_lock(root):
                    self.fail("运行中的恢复不能被另一次操作抢占")
            with migration.apply_lock(root):
                self.assertTrue((root / ".migration.lock").is_file())

    def test_bad_tokenizer_archive_leaves_cache_untouched(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            archive = root / "bad.tgz"
            archive.write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "SHA256"):
                migration.restore_tokenizer(root / "cache", archive)
            self.assertFalse((root / "cache").exists())


if __name__ == "__main__":
    unittest.main()
