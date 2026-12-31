"""Local application setup; never change PATH, registry or the base Python."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DEST = Path(r"D:\Vault\PoE2-Navigator")


def validate(root):
    if os.name != "nt" or root != DEST or root.drive.upper() != "D:":
        raise SystemExit(f"Extract the complete project into {DEST} first.")
    if sys.version_info[:2] != (3, 13) or sys.maxsize < 2**32:
        raise SystemExit("Use an existing 64-bit CPython 3.13 (standard build).")
    for folder in (".runtime", ".runtime/tmp", ".venv", ".venv/Scripts", ".venv/Lib/site-packages"):
        if not (root / folder).resolve().is_relative_to(root):
            raise SystemExit("Unsafe linked install location.")


def setup():
    validate(ROOT)
    os.chdir(ROOT)
    tmp = ROOT / ".runtime/tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    for k in list(env):
        if k.startswith(("PIP_", "PYTHON")):
            del env[k]
    env.update(TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp), PIP_CONFIG_FILE=os.devnull,
               PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    def run(*args):
        subprocess.run(args, check=True, env=env, cwd=ROOT)
    py = ROOT / ".venv/Scripts/python.exe"
    run(sys.executable, "-I", "-B", "-m", "venv", "--copies", ".venv")
    run(py, "-I", "-B", "-c", "import sys,pathlib; assert pathlib.Path(sys.prefix).resolve()==pathlib.Path('.venv').resolve()")
    run(py, "-I", "-B", "-m", "pip", "--disable-pip-version-check", "--no-cache-dir",
        "install", "--no-compile", "--index-url", "https://pypi.org/simple", "--require-hashes",
        "--only-binary=:all:", "-r", "requirements.txt")
    run(py, "-B", "-m", "unittest", "discover", "-s", "tests", "-v")
    run(py, "-B", "-c", "import PySide6.QtWidgets, numpy, cv2; print('Navigator ready')")


if __name__ == "__main__":
    setup()
