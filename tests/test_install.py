"""所有写入均限于临时项目和模拟的个人目录。"""

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "install.py"
NAME = "chinese-writing-director"


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "测试项目"
        self.script = self.project / "tools" / SCRIPT.name
        self.script.parent.mkdir(parents=True)
        shutil.copy2(SCRIPT, self.script)
        self.src = self.project / NAME
        (self.src / "references").mkdir(parents=True)
        (self.src / "SKILL.md").write_text(f"---\nname: {NAME}\ndescription: 中文写作\n---\n", encoding="utf-8")
        self.rule = self.src / "references" / "rule.md"
        self.rule.write_bytes(b"original")
        self.home = self.root / "home"
        self.skills = self.home / "skills"
        self.target = self.skills / NAME

    def cli(self, *args, ok=True, codex_home=True):
        env = dict(os.environ, CODEX_HOME=str(self.home) if codex_home else "",
                   HOME=str(self.home), USERPROFILE=str(self.home), PYTHONUTF8="1")
        result = subprocess.run([sys.executable, "-B", self.script, *args], cwd=self.root,
                                text=True, encoding="utf-8", env=env, capture_output=True)
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_defaults_and_collision(self):
        self.cli()
        self.cli("check")
        self.assertTrue((self.target / "SKILL.md").is_file())
        self.cli("install", ok=False)
        self.cli("update")
        self.assertFalse((self.home / f".{NAME}-backups").exists())
        self.cli(codex_home=False)
        self.assertTrue((self.home / ".codex" / "skills" / NAME / "SKILL.md").is_file())

    def test_explicit_directory_and_cache(self):
        (self.src / "__pycache__").mkdir()
        (self.src / "__pycache__" / "test.pyc").touch()
        where = self.root / "custom"
        self.cli("install", "--skills-dir", where)
        self.cli("--skills-dir", where, "check")
        self.assertFalse((where / NAME / "__pycache__").exists())
        self.assertFalse(self.home.exists())

    def test_unmanaged_empty_and_nonempty_directories(self):
        self.target.mkdir(parents=True)
        self.cli(ok=False)
        self.cli("update", ok=False)
        self.assertEqual(list(self.target.iterdir()), [])
        marker = self.target / "private.txt"
        marker.write_bytes(b"private")
        self.cli(ok=False)
        self.cli("update", ok=False)
        self.assertEqual(marker.read_bytes(), b"private")

    def test_update_preserves_complete_previous_version(self):
        self.cli()
        self.rule.write_bytes(b"new")
        self.cli("check", ok=False)
        self.cli("update")
        self.cli("check")
        backup, = (self.home / f".{NAME}-backups").glob(f"*/{NAME}")
        self.assertEqual((backup / "references" / "rule.md").read_bytes(), b"original")
        self.assertEqual((self.target / "references" / "rule.md").read_bytes(), b"new")
        self.target.rename(self.root / "new")
        backup.rename(self.target)
        self.rule.write_bytes(b"original")
        self.cli("check")

    def test_reject_manual_edits(self):
        self.cli()
        self.rule.write_bytes(b"candidate")
        changed = self.target / "references" / "rule.md"
        changed.write_bytes(b"edited")
        self.cli("update", ok=False)
        self.assertEqual(changed.read_bytes(), b"edited")
        changed.unlink()
        self.cli("update", ok=False)
        changed.write_bytes(b"original")
        (self.target / "extra").mkdir()
        self.cli("update", ok=False)
        self.assertTrue((self.target / "extra").is_dir())

    def test_reject_overlap(self):
        for where in [self.project, self.src, self.src / "local"]:
            self.cli("--skills-dir", where, ok=False)
        self.assertFalse((self.src / "local").exists())

    def test_reject_hard_link(self):
        os.link(self.rule, self.src / "duplicate.md")
        self.cli(ok=False)
        self.assertFalse(self.target.exists())

    def test_reject_links(self):
        def link(path, dest):
            try:
                path.symlink_to(dest, target_is_directory=True)
                return path.unlink
            except OSError:
                if os.name != "nt":
                    raise
                # 普通 Windows 账户通常可创建目录联接，不能创建符号链接。
                import _winapi
                _winapi.CreateJunction(str(dest), str(path))
                return path.rmdir

        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        self.home.mkdir()
        unlink = link(self.skills, elsewhere)
        self.cli(ok=False)
        unlink()
        self.skills.mkdir()
        unlink = link(self.target, elsewhere)
        elsewhere.rmdir()
        self.cli(ok=False)
        unlink()
        elsewhere.mkdir()
        unlink = link(self.src / "alias", elsewhere)
        self.cli(ok=False)
        unlink()
        self.assertFalse(self.target.exists())
        self.cli()
        self.rule.write_bytes(b"candidate")
        unlink = link(self.home / f".{NAME}-backups", elsewhere)
        self.cli("update", ok=False)
        unlink()
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_rollback_after_publish_failure(self):
        self.cli()
        self.rule.write_bytes(b"candidate")
        spec = importlib.util.spec_from_file_location("test_installer", self.script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with patch.object(module, "publish", side_effect=OSError("temporary failure")):
            with self.assertRaisesRegex(OSError, "temporary failure"):
                module.deploy("update", self.skills)
        self.rule.write_bytes(b"original")
        self.cli("check")


if __name__ == "__main__":
    unittest.main()
