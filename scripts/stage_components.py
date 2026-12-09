"""Copy only individually approved files from the native component build artifact."""

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def stage_ffmpeg(source, destination, entry):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if destination.exists():
        raise ValueError("Component destination already exists")
    checked = []
    for relative, expected in entry["bundle_files"].items():
        path, target = (source / relative).resolve(), (destination / relative).resolve()
        if not path.is_relative_to(source) or not target.is_relative_to(destination):
            raise ValueError("Unsafe component path")
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Component hash mismatch: {relative}")
        checked.append((path, target))
    for path, target in checked:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    return len(checked)


def stage_package_components(package):
    manifest = json.loads((ROOT / "license_manifest.json").read_text(encoding="utf-8"))
    entry = next(e for e in manifest["redistributed_programs"] if e["name"] == "ffmpeg-audio")
    return stage_ffmpeg(
        ROOT / ".tools/managed-build/ffmpeg", Path(package) / "components/ffmpeg", entry
    )
