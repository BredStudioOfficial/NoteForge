"""Fail closed until the real application and its acceptance tests exist."""

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

from noteforge import __version__


def main(readiness_path="release-readiness.json"):
    audit = subprocess.run(
        [sys.executable, "scripts/check_licenses.py", "--installed"], check=False,
    )
    if audit.returncode:
        raise SystemExit("Release blocked: commercial license audit failed")
    readiness = json.loads(Path(readiness_path).read_text(encoding="utf-8"))
    required = ("prototype_verified", "redistribution_audited", "windows_package_verified")
    if __version__ != "0.1.0-alpha.1":
        required += ("installer_verified", "clean_windows_installer_verified")
    missing = [key for key in required if readiness.get(key) is not True]
    for name in (
        "src/noteforge/main.py",
        "tests/test_midi_export.py",
        "tests/test_musicxml_export.py",
        "tests/test_packaged_app.py",
        "scripts/smoke_package.py",
        "scripts/build_package.py",
    ):
        if not Path(name).is_file():
            missing.append(name)
    if readiness.get("installer_verified") is True:
        if not Path("installer/NoteForge.nsi").is_file():
            missing.append("installer/NoteForge.nsi")
        if not Path("validation/INSTALLER_TEST_REPORT.json").is_file():
            missing.append("validation/INSTALLER_TEST_REPORT.json")
    metadata = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    if metadata["project"]["version"] != __version__.replace("-alpha.", "a"):
        missing.append("version mismatch")
    if os.environ.get("GITHUB_REF_TYPE") == "tag":
        if os.environ.get("GITHUB_REF_NAME") != f"v{__version__}":
            missing.append("tag/version mismatch")
    if missing:
        raise SystemExit("Release blocked: " + ", ".join(missing))


if __name__ == "__main__":
    main()
