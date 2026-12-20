import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

INSTALL = Path(__file__).resolve().parents[1] / "install.py"


class InstallTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.home = Path(root.name)
        self.config = self.home / "settings"
        self.config.mkdir()
        self.doc = self.config / "AGENTS.md"
        self.target = self.home / ".agents/skills/predict"

    def invoke(self, *args, ok=True):
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                   CODEX_HOME=str(self.config))
        result = subprocess.run([sys.executable, str(INSTALL), *args], env=env,
                                cwd=self.home, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)

    def test_roundtrip(self):
        initial = "已有说明\r\n保留换行".encode()
        self.doc.write_bytes(initial)
        self.invoke("--alias")
        once = self.doc.read_bytes()
        self.invoke("--alias")
        self.invoke("--alias", "--check")
        self.assertEqual(once, self.doc.read_bytes())
        self.assertEqual(once.count("/预测".encode()), 1)
        self.assertTrue((self.target / "SKILL.md").is_file())
        self.invoke("--uninstall")
        self.assertEqual(initial, self.doc.read_bytes())
        self.assertFalse(self.target.exists())

    def test_skill_then_alias(self):
        self.invoke()
        self.assertFalse(self.doc.exists())
        self.invoke("--alias", "--check", ok=False)
        self.invoke("--alias")
        self.invoke("--uninstall")
        self.assertFalse(self.doc.exists())

    def test_modified_files(self):
        self.invoke("--alias")
        f = self.target / "SKILL.md"
        f.write_bytes(b"manual edits")
        self.invoke("--uninstall", ok=False)
        self.invoke("--alias", ok=False)
        self.assertEqual(f.read_bytes(), b"manual edits")
        self.assertTrue(self.doc.exists())

    def test_custom_files(self):
        self.invoke("--alias")
        f = self.target / "private.txt"
        f.write_bytes(b"additional material")
        self.invoke("--uninstall", ok=False)
        self.assertTrue(f.exists())

    def test_unmanaged(self):
        self.target.mkdir(parents=True)
        self.invoke("--alias", ok=False)
        self.assertFalse(self.doc.exists())

    def test_override(self):
        (self.config / "AGENTS.override.md").write_bytes(b"override")
        self.invoke("--alias", ok=False)
        self.assertFalse(self.target.exists())
        self.invoke()

    def test_modified_rule(self):
        self.invoke("--alias")
        raw = self.doc.read_bytes().replace(b"$predict", b"custom")
        self.doc.write_bytes(raw)
        self.invoke("--uninstall", ok=False)
        self.assertEqual(self.doc.read_bytes(), raw)

    def test_extra_instructions(self):
        self.invoke("--alias")
        self.doc.write_bytes(self.doc.read_bytes() + b"new text\n")
        self.invoke("--uninstall")
        self.assertEqual(self.doc.read_bytes(), b"new text\n")


if __name__ == "__main__":
    unittest.main()
