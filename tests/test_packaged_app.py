import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.skipif(not os.environ.get("NOTEFORGE_EXE"), reason="Native EXE build required")
def test_real_windows_executable_without_developer_python_environment():
    root = Path(__file__).resolve().parents[1]
    subprocess.run([
        sys.executable, str(root / "scripts/smoke_package.py"), os.environ["NOTEFORGE_EXE"],
        "--model", os.environ["NOTEFORGE_SMOKE_MODEL"],
        "--separator-directory", os.environ["NOTEFORGE_SMOKE_SEPARATOR"],
        "--report", str(root / "dist/candidate/smoke.json"),
    ], check=True, timeout=210)
