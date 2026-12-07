import os
import subprocess
import sys


def test_unready_prototype_cannot_be_released():
    result = subprocess.run(
        [sys.executable, "scripts/check_release_ready.py"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "Release blocked:" in result.stderr
    assert "prototype_verified" in result.stderr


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
