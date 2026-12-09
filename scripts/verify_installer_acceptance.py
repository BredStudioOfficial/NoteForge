"""An installer hash and actual clean-Windows evidence are mandatory for publication."""

import argparse
import json
from pathlib import Path

from noteforge import __version__
from noteforge.models import sha256_file

REQUIRED = (
    "downloaded_installer_launch",
    "installation", "launch_shortcut", "real_audio_analysis", "playback",
    "embedded_pdf", "pdf_export", "midi_export", "musicxml_export", "offline",
    "project_roundtrip", "reinstall", "upgrade", "uninstall_preserves_projects",
    "download_failure", "cancelled_installation", "corrupt_component_repair",
    "insufficient_disk_space", "cyrillic_paths", "cpu_without_gpu",
)


def verify(installer, report_path):
    installer, report_path = Path(installer), Path(report_path)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if (report.get("version") != __version__ or report.get("passed") is not True
            or report.get("clean_windows") is not True
            or report.get("installer_sha256") != sha256_file(installer)):
        raise ValueError("Release blocked: clean-Windows report or installer hash mismatch")
    environment = report.get("environment", {})
    for key in ("python_preinstalled", "ffmpeg_preinstalled", "musescore_preinstalled",
                "models_preinstalled", "developer_configuration"):
        if environment.get(key) is not False:
            raise ValueError(f"Release blocked: environment not clean ({key})")
    if not environment.get("windows_build") or not report.get("evidence"):
        raise ValueError("Release blocked: missing Windows build or evidence")
    download = report.get("download_launch", {})
    if (download.get("browser_download") is not True
            or download.get("internet_zone_before_launch") != 3
            or download.get("manual_unblock") is not False
            or download.get("security_settings_changed") is not False):
        raise ValueError("Release blocked: browser download must launch without unblocking")
    checks = report.get("checks", {})
    missing = [key for key in REQUIRED if checks.get(key) is not True]
    if missing:
        raise ValueError("Release blocked: installer checks: " + ", ".join(missing))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("installer", type=Path)
    parser.add_argument("report", type=Path)
    arguments = parser.parse_args()
    verify(arguments.installer, arguments.report)
