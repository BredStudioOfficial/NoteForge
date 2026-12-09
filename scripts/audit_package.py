"""Fail closed on unknown native binaries, missing notices, or accidentally bundled user data."""

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit_package(package, manifest, report_path):
    package = Path(package).resolve()
    owners = {}
    for entry in manifest["packages"]:
        if entry.get("scope") == "runtime" and entry.get("status") == "approved":
            owners.update({value: entry["name"]
                           for value in entry.get("binary_hashes", {}).values()})
    for entry in manifest.get("platform_components", []):
        if entry.get("status") == "approved":
            owners.update({artifact["sha256"]: entry["name"] for artifact in entry["artifacts"]})
    for entry in manifest.get("redistributed_programs", []):
        if entry.get("status") == "approved":
            for value in entry["binary_hashes"].values():
                owners.setdefault(value, entry["name"])
    inventory, failures = [], []
    for path in sorted(package.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(package).as_posix()
        if path.suffix.lower() in (".dll", ".pyd", ".exe"):
            digest = sha256(path)
            owner = ("Bred Studio (first party)" if relative == "NoteForge.exe"
                     else owners.get(digest))
            inventory.append({"path": relative, "sha256": digest, "owner": owner})
            if owner is None:
                failures.append(f"Unknown binary: {relative} ({digest})")
        if path.name == ".env" or path.name.startswith(".env.") or path.suffix.lower() in (
            ".onnx", ".pt", ".ckpt", ".safetensors", ".wav", ".mp3", ".flac", ".nforge",
        ):
            failures.append(f"Forbidden packaged data: {relative}")
    entries = manifest["packages"] + manifest.get("models", [])
    entries += manifest.get("platform_components", []) + manifest.get("external_programs", [])
    entries += manifest.get("system_services", [])
    entries += manifest.get("redistributed_programs", [])
    entries += manifest.get("installer_tools", [])
    for entry in entries:
        for notice in entry.get("notices", []):
            path = (package / notice["path"]).resolve()
            if (not path.is_relative_to(package) or not path.is_file()
                    or sha256(path) != notice["sha256"]):
                failures.append(f"Missing or altered package notice: {notice['path']}")
    for entry in manifest.get("external_programs", []):
        if "managed_install" in entry:
            install = entry["managed_install"]
            index = (package / install["file_map"]).resolve()
            if (not index.is_relative_to(package) or not index.is_file()
                    or sha256(index) != install["file_map_sha256"]):
                failures.append("Missing or altered external component file map")
    for entry in manifest.get("redistributed_programs", []):
        repair = entry.get("repair_archive")
        if repair:
            archive = (package / repair["path"]).resolve()
            if (not archive.is_relative_to(package) or not archive.is_file()
                    or sha256(archive) != repair["sha256"]):
                failures.append("Missing or altered component recovery archive")
        for relative, expected in entry["bundle_files"].items():
            path = (package / "components/ffmpeg" / relative).resolve()
            if (not path.is_relative_to(package) or not path.is_file() or sha256(path) != expected):
                failures.append(f"Missing or altered component file: {relative}")
    if not (package / "NoteForge.exe").is_file():
        failures.append("NoteForge.exe is missing")
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps({"binaries": inventory, "failures": failures}, indent=2),
                           encoding="utf-8")
    if failures:
        raise ValueError("Package audit blocked:\n" + "\n".join(failures))
    return inventory


def main():
    from check_licenses import validate_manifest

    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    manifest, _ = validate_manifest()
    try:
        inventory = audit_package(args.package, manifest, args.report)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    print(f"Package audit passed: {len(inventory)} native binaries; all notice hashes verified")


if __name__ == "__main__":
    main()
