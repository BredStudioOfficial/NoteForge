import json
import os
import subprocess
import sys

import pytest

from scripts.check_release_ready import main


def test_unready_prototype_cannot_be_released(tmp_path):
    readiness = tmp_path / "not-ready.json"
    readiness.write_text('{"prototype_verified": false}', encoding="utf-8")
    with pytest.raises(SystemExit, match="Release blocked: prototype_verified"):
        main(readiness)


def test_tag_must_match_package_version():
    result = subprocess.run(
        [sys.executable, "scripts/check_release_ready.py"],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "GITHUB_REF_TYPE": "tag", "GITHUB_REF_NAME": "v9.9.9"},
    )
    assert result.returncode != 0
    assert "tag/version mismatch" in result.stderr


def test_alpha2_requires_real_clean_windows_installer_acceptance(tmp_path):
    readiness = tmp_path / "portable-only.json"
    readiness.write_text(json.dumps({
        "prototype_verified": True, "redistribution_audited": True,
        "windows_package_verified": True, "installer_verified": False,
        "clean_windows_installer_verified": False,
    }), encoding="utf-8")
    with pytest.raises(SystemExit, match="installer_verified.*clean_windows_installer_verified"):
        main(readiness)
