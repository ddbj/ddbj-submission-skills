"""plugins/ddbj-submission-tools/scripts/install.sh, with a hand-made wheel instead of the real package (no network)."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "ddbj-submission-tools"
SCRIPT = PLUGIN / "scripts" / "install.sh"


def make_wheel(dir: Path, version: str) -> Path:
    """A wheel of 'ddbj-submission-tools' with two console scripts that print the version."""
    name = f"ddbj_submission_tools-{version}-py3-none-any.whl"
    dist = f"ddbj_submission_tools-{version}.dist-info"
    files = {
        "fake_tools.py": f"def main():\n    print('fake {version}')\n",
        f"{dist}/METADATA": f"Metadata-Version: 2.1\nName: ddbj-submission-tools\nVersion: {version}\n",
        f"{dist}/WHEEL": "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
        f"{dist}/entry_points.txt": "[console_scripts]\nddbj-auth = fake_tools:main\nann_fix = fake_tools:main\n",
    }
    files[f"{dist}/RECORD"] = "".join(f"{p},,\n" for p in [*files, f"{dist}/RECORD"])
    path = dir / name
    with zipfile.ZipFile(path, "w") as z:
        for p, text in files.items():
            z.writestr(p, text)
    return path


class Install(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "root"
        shutil.copytree(PLUGIN, self.root)
        self.data = self.tmp / "data"
        self.env_file = self.tmp / "env"

    def run_install(self, version: str, spec: str | None = None, python: str = sys.executable):
        (self.root / "TOOLS_VERSION").write_text(f"v{version}\n")
        env = os.environ | {
            "CLAUDE_PLUGIN_ROOT": str(self.root), "CLAUDE_PLUGIN_DATA": str(self.data),
            "CLAUDE_ENV_FILE": str(self.env_file), "DDBJ_TOOLS_PYTHON": python,
            "DDBJ_TOOLS_SPEC": spec or str(make_wheel(self.tmp, version)),
        }
        self.env_file.write_text("")
        return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, timeout=300)

    def tool(self, name: str) -> str:
        return subprocess.run([str(self.data / "bin" / name)], capture_output=True, text=True).stdout.strip()

    def test_first_run_installs_and_exports_path(self):
        r = self.run_install("0.0.1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("installed", r.stdout)
        self.assertEqual(self.tool("ddbj-auth"), "fake 0.0.1")
        self.assertEqual(self.tool("ann_fix"), "fake 0.0.1")
        self.assertFalse((self.data / "bin" / "python3").exists())   # only the package's commands
        # ddbj-tools-python runs the venv's python, so the package's modules import
        r = subprocess.run([str(self.data / "bin" / "ddbj-tools-python"), "-c", "import fake_tools; fake_tools.main()"],
                           capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "fake 0.0.1", r.stderr)
        self.assertIn(f'export PATH="{self.data}/bin:$PATH"', self.env_file.read_text())

    def test_second_run_does_nothing_but_still_exports(self):
        self.run_install("0.0.1")
        venv = (self.data / "current").resolve()
        r = self.run_install("0.0.1", spec="/nonexistent/should-not-be-used")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "")
        self.assertEqual((self.data / "current").resolve(), venv)
        self.assertIn(f"{self.data}/bin", self.env_file.read_text())

    def test_new_version_replaces_the_old(self):
        self.run_install("0.0.1")
        old = (self.data / "current").resolve()
        r = self.run_install("0.0.2")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.tool("ddbj-auth"), "fake 0.0.2")
        self.assertFalse(old.exists())
        r = subprocess.run([str(self.data / "bin" / "ddbj-tools-python"), "-c", "import fake_tools; fake_tools.main()"],
                           capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "fake 0.0.2", r.stderr)

    def test_failed_install_keeps_the_previous_version(self):
        self.run_install("0.0.1")
        r = self.run_install("0.0.2", spec="/nonexistent/package.whl")
        self.assertEqual(r.returncode, 0)
        self.assertIn("install.log", r.stdout)
        self.assertEqual(self.tool("ddbj-auth"), "fake 0.0.1")
        self.assertIn(f"{self.data}/bin", self.env_file.read_text())
        self.assertEqual([p.name for p in self.data.glob("venv-*")], ["venv-v0.0.1"])

    def test_no_suitable_python(self):
        r = self.run_install("0.0.1", python="/nonexistent/python3")
        self.assertEqual(r.returncode, 0)
        self.assertIn("Python 3.11", r.stdout)
        self.assertNotIn("PATH", self.env_file.read_text())


if __name__ == "__main__":
    unittest.main()
