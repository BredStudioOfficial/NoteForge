import json

import pytest

from noteforge import __version__
from noteforge.models import sha256_file
from scripts.verify_installer_acceptance import REQUIRED, verify

DOWNLOAD = {"browser_download": True, "internet_zone_before_launch": 3,
            "manual_unblock": False, "security_settings_changed": False}


def test_current_host_and_another_installer_cannot_satisfy_clean_release_gate(tmp_path):
    installer = tmp_path / "Setup.exe"
    installer.write_bytes(b"authored candidate fixture")
    report = {"version": __version__, "passed": True, "clean_windows": True,
              "download_launch": DOWNLOAD.copy(),
              "installer_sha256": sha256_file(installer),
              "environment": {"python_preinstalled": True, "ffmpeg_preinstalled": False,
                              "musescore_preinstalled": False, "models_preinstalled": False,
                              "developer_configuration": False, "windows_build": "test-fixture"},
              "checks": dict.fromkeys(REQUIRED, True), "evidence": ["authored test fixture"]}
    path = tmp_path / "acceptance.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(ValueError, match="environment not clean"):
        verify(installer, path)
    report["environment"]["python_preinstalled"] = False
    path.write_text(json.dumps(report), encoding="utf-8")
    assert verify(installer, path)["passed"]
    installer.write_bytes(b"different binary with the same filename")
    with pytest.raises(ValueError, match="hash mismatch"):
        verify(installer, path)


def test_missing_or_failed_acceptance_case_blocks_release(tmp_path):
    installer = tmp_path / "Setup.exe"
    installer.write_bytes(b"authored fixture")
    report = {"version": __version__, "passed": True, "clean_windows": True,
              "download_launch": DOWNLOAD.copy(),
              "installer_sha256": sha256_file(installer),
              "environment": dict.fromkeys(("python_preinstalled", "ffmpeg_preinstalled",
                                           "musescore_preinstalled", "models_preinstalled",
                                           "developer_configuration"), False),
              "checks": dict.fromkeys(REQUIRED, True), "evidence": ["fixture"]}
    report["environment"]["windows_build"] = "test-fixture"
    report["checks"]["uninstall_preserves_projects"] = False
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(ValueError, match="uninstall_preserves_projects"):
        verify(installer, path)


@pytest.mark.parametrize("download", [
    {}, {**DOWNLOAD, "browser_download": False},
    {**DOWNLOAD, "internet_zone_before_launch": None},
    {**DOWNLOAD, "manual_unblock": True},
    {**DOWNLOAD, "security_settings_changed": True},
])
def test_local_copy_or_unblocked_download_is_not_release_acceptance(tmp_path, download):
    installer = tmp_path / "Setup.exe"
    installer.write_bytes(b"authored fixture")
    report = {"version": __version__, "passed": True, "clean_windows": True,
              "installer_sha256": sha256_file(installer), "download_launch": download,
              "environment": dict.fromkeys(("python_preinstalled", "ffmpeg_preinstalled",
                                           "musescore_preinstalled", "models_preinstalled",
                                           "developer_configuration"), False),
              "checks": dict.fromkeys(REQUIRED, True), "evidence": ["fixture"]}
    report["environment"]["windows_build"] = "test-fixture"
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(ValueError, match="without unblocking"):
        verify(installer, path)
