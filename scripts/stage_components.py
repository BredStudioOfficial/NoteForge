"""Copy only individually approved files from the native component build artifact."""

import hashlib
import json
import shutil
import zipfile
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
    count = stage_ffmpeg(
        ROOT / ".tools/managed-build/ffmpeg", Path(package) / "components/ffmpeg", entry
    )
    archive = Path(package) / entry["repair_archive"]["path"]
    archive.parent.mkdir(parents=True, exist_ok=True)
    write_repair_archive(Path(package) / "components/ffmpeg", archive, entry)
    return count


def write_repair_archive(source, destination, entry):
    """Store approved bytes with fixed metadata; no build-time hash variability."""
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_STORED) as archive:
        for relative, expected in sorted(entry["bundle_files"].items()):
            data = (Path(source) / relative).read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Repair source hash mismatch: {relative}")
            info = zipfile.ZipInfo(relative, (2000, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    expected = entry.get("repair_archive", {}).get("sha256")
    if expected and hashlib.sha256(Path(destination).read_bytes()).hexdigest() != expected:
        raise ValueError("Repair archive hash mismatch")
