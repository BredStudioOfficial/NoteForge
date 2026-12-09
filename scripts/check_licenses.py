"""Fail-closed commercial policy, notices, pins, model approvals and installed closure."""

import argparse
import ast
import hashlib
import importlib.metadata as metadata
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {
    "MIT",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "CC0-1.0",
    "Apache-2.0 OR BSD-2-Clause",
    "BSD-3-Clause AND LicenseRef-NumPy-Bundled",
    "MIT AND LicenseRef-ORT-ThirdParty",
    "MIT AND LicenseRef-Setuptools-Bundled",
    "MIT AND Apache-2.0",
    "PSF-2.0",
    "TCL",
    "Apache-2.0 AND LicenseRef-Nuitka-Bundled",
    "PSF-2.0 AND LicenseRef-CPython-Windows-Bundled",
}
FORBIDDEN_NAMES = {"adtof", "adtof-pytorch", "demucs", "htdemucs", "soundfile", "libsndfile"}


def canonical(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_manifest(root=ROOT):
    manifest = json.loads((root / "license_manifest.json").read_text(encoding="utf-8"))
    approvals = json.loads((root / "model_approvals.json").read_text(encoding="utf-8"))
    if manifest.get("policy") != "commercial-2026-12-07":
        raise ValueError("Missing commercial license policy")
    packages = {}
    for entry in manifest["packages"] + manifest["models"]:
        name = canonical(entry["name"])
        if name in FORBIDDEN_NAMES or any(term in name for term in ("adtof", "demucs")):
            raise ValueError(f"Forbidden component: {name}")
        if entry.get("status") != "approved" or entry.get("license") not in ALLOWED:
            raise ValueError(f"Unapproved or unknown license: {name}")
        for field in ("commercial_use", "redistribution"):
            if entry.get(field) is not True:
                raise ValueError(f"Missing {field} permission: {name}")
        if (
            entry.get("noteforge_source_disclosure") is not False
            or entry.get("fees_required") is not False
        ):
            raise ValueError(f"Incompatible obligations: {name}")
        if not entry.get("source") or not entry.get("evidence") or not entry.get("notices"):
            raise ValueError(f"Missing license evidence: {name}")
        if "bundled_components" in entry:
            allowed = ALLOWED | {
                "Zlib", "Unlicense", "Apache-2.0 AND MIT", "MPL-2.0 AND MIT",
                "BSD-3-Clause AND PSF-2.0",
            }
            components = entry["bundled_components"]
            if not isinstance(components, dict) or not components or any(
                license_id not in allowed for license_id in components.values()
            ):
                raise ValueError(f"Unknown bundled license: {name}")
        for notice in entry["notices"]:
            path = (root / notice["path"]).resolve()
            if not path.is_relative_to(root.resolve()) or not path.is_file():
                raise ValueError(f"Missing notice: {name}")
            if digest(path) != notice["sha256"]:
                raise ValueError(f"Changed notice: {notice['path']}")
        artifacts = entry.get("artifacts", [])
        if not artifacts or any(
            not re.fullmatch(r"[0-9a-f]{64}", a.get("sha256", "")) for a in artifacts
        ):
            raise ValueError(f"Missing artifact checksum: {name}")
        if entry in manifest["models"]:
            approval = approvals.get(name)
            expected = {key: entry[key] for key in ("version", "revision")}
            expected["artifacts"] = {a["filename"]: a["sha256"] for a in artifacts}
            if approval != expected:
                raise ValueError(f"Model version/checksum requires approval: {name}")
        else:
            if name in packages:
                raise ValueError(f"Duplicate package approval: {name}")
            packages[name] = entry
    for group in ("platform_components", "external_programs"):
        for entry in manifest.get(group, []):
            external = group == "external_programs"
            allowed = ALLOWED | ({"GPL-3.0-only", "GPL-3.0-or-later"} if external else set())
            if entry.get("license") not in allowed:
                raise ValueError(f"Unknown platform/external license: {entry['name']}")
            if entry.get("status") != "approved":
                raise ValueError(f"Unapproved platform component: {entry['name']}")
            if external and (
                entry.get("integration") != "separate-process" or entry.get("bundled")
            ):
                raise ValueError("GPL programs must stay independent and outside the app package")
            if entry.get("fees_required") is not False:
                raise ValueError("Mandatory fee or unreviewed payment terms")
            if entry.get("noteforge_source_disclosure") is not False:
                raise ValueError("Incompatible source disclosure obligation")
            if not entry.get("source") or not entry.get("evidence") or not entry.get("notices"):
                raise ValueError("Missing platform license evidence")
            for notice in entry["notices"]:
                path = (root / notice["path"]).resolve()
                if not path.is_relative_to(root.resolve()) or digest(path) != notice["sha256"]:
                    raise ValueError("Missing or modified platform/external license notice")
            if not entry.get("artifacts") or any(
                not re.fullmatch(r"[0-9a-f]{64}", a.get("sha256", "")) for a in entry["artifacts"]
            ):
                raise ValueError("Missing platform/external artifact checksum")
            if external and "managed_install" in entry:
                install = entry["managed_install"]
                path = (root / install["file_map"]).resolve()
                if (entry["name"] != "musescore-studio" or install.get("status") != "approved"
                        or install.get("delivery") != "original-publisher-download"
                        or install.get("method") != "windows-installer-administrative-image"
                        or not path.is_relative_to(root.resolve()) or not path.is_file()
                        or digest(path) != install["file_map_sha256"]):
                    raise ValueError("Unreviewed managed external installation")
                files = json.loads(path.read_text(encoding="utf-8"))
                if not files or any(
                    not (root / name).resolve().is_relative_to(root.resolve())
                    or not re.fullmatch(r"[0-9a-f]{64}", checksum)
                    for name, checksum in files.items()
                ):
                    raise ValueError("Invalid managed external file map")
    for tool in manifest.get("installer_tools", []):
        if (tool.get("name") != "nsis" or tool.get("version") != "3.13"
                or tool.get("status") != "approved" or tool.get("license") != "Zlib"
                or tool.get("compressor") != "zlib" or tool.get("fees_required") is not False
                or tool.get("noteforge_source_disclosure") is not False
                or not tool.get("selected_files") or not tool.get("notices")
                or not tool.get("evidence")):
            raise ValueError("Unapproved installer toolchain")
        for notice in tool["notices"]:
            path = (root / notice["path"]).resolve()
            if not path.is_relative_to(root.resolve()) or digest(path) != notice["sha256"]:
                raise ValueError("Changed installer license notice")
    for service in manifest.get("system_services", []):
        if (
            service.get("name") != "windows-pdf-api"
            or service.get("license") != "LicenseRef-Windows-System-API"
            or service.get("status") != "approved"
            or service.get("bundled") is not False
            or service.get("os_provided") is not True
            or service.get("fees_required") is not False
            or service.get("noteforge_source_disclosure") is not False
            or not service.get("evidence")
            or not service.get("notices")
        ):
            raise ValueError("Unreviewed OS system service")
        for notice in service["notices"]:
            path = (root / notice["path"]).resolve()
            if (not path.is_relative_to(root.resolve()) or not path.is_file()
                    or digest(path) != notice["sha256"]):
                raise ValueError("Changed system-service notice")
    for program in manifest.get("redistributed_programs", []):
        repair = program.get("repair_archive")
        if repair and (
            repair.get("path") != "resources/ffmpeg-repair.zip"
            or not re.fullmatch(r"[0-9a-f]{64}", repair.get("sha256", ""))
            or not isinstance(repair.get("size"), int) or repair["size"] <= 0
        ):
            raise ValueError("Invalid local recovery archive approval")
        if (
            program.get("name") != "ffmpeg-audio"
            or program.get("license") != "LGPL-2.1-or-later"
            or program.get("status") != "approved"
            or program.get("integration") != "separate-process"
            or program.get("source_included") is not True
            or program.get("source_modified") is not False
            or program.get("gpl_enabled") is not False
            or program.get("nonfree_enabled") is not False
            or program.get("network_enabled") is not False
            or program.get("fees_required") is not False
            or program.get("noteforge_source_disclosure") is not False
            or not program.get("evidence") or not program.get("binary_hashes")
            or not program.get("bundle_files") or not program.get("notices")
        ):
            raise ValueError("Unreviewed redistributed program")
        for relative, expected in program["bundle_files"].items():
            if (Path(relative).is_absolute() or ".." in Path(relative).parts
                    or not re.fullmatch(r"[0-9a-f]{64}", expected)):
                raise ValueError("Unsafe component bundle file")
        if program["bundle_files"].get(program["source_filename"]) != program["source_sha256"]:
            raise ValueError("Missing corresponding component source")
        for notice in program["notices"]:
            path = (root / notice["path"]).resolve()
            if (not path.is_relative_to(root.resolve()) or not path.is_file()
                    or digest(path) != notice["sha256"]):
                raise ValueError("Changed redistributed-program notice")
    return manifest, packages


def validate_project(packages, installed=False, root=ROOT, build=False):
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    roots = project["project"]["dependencies"] + project["project"]["optional-dependencies"]["dev"]
    roots += project["build-system"]["requires"]
    build_roots = project["project"]["optional-dependencies"].get("build", [])
    validation_roots = roots + build_roots
    if build:
        roots += build_roots
    for item in validation_roots:
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9.+-]+)", item)
        if not match or canonical(match[1]) not in packages:
            raise ValueError(f"Unreviewed or unpinned dependency: {item}")
        if packages[canonical(match[1])]["version"] != match[2]:
            raise ValueError(f"Version changed without review: {item}")
    lock = (root / "requirements-lock-windows.txt").read_text(encoding="utf-8")
    build_lock = root / "requirements-build-windows.txt"
    if project["project"]["optional-dependencies"].get("build"):
        lock += "\n" + build_lock.read_text(encoding="utf-8")
    lock_entries = {}
    for line in lock.splitlines():
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^ ]+) (.+)", line)
        if not match:
            raise ValueError(f"Invalid lock line: {line}")
        name = canonical(match[1])
        entry = packages.get(name)
        if not entry or match[2] != entry["version"]:
            raise ValueError(f"Unreviewed lock entry: {name}")
        hashes = set(re.findall(r"--hash=sha256:([a-f0-9]{64})", match[3]))
        expected = {a["sha256"] for a in entry["artifacts"]}
        if not hashes or hashes != expected:
            raise ValueError(f"Unreviewed artifact hash: {name}")
        lock_entries[name] = entry
    for item in validation_roots:
        if canonical(item.split("==")[0]) not in lock_entries:
            raise ValueError(f"Missing locked root: {item}")
    # Discover unreviewed third-party imports as well as declared dependencies.
    import_map = metadata.packages_distributions() if installed else {}
    for path in (root / "src").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [item.name.split(".")[0] for item in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module.split(".")[0]]
            for name in names:
                if name in sys.stdlib_module_names or name == "noteforge":
                    continue
                if name.lower() in FORBIDDEN_NAMES:
                    raise ValueError(f"Forbidden import: {name}")
                if installed and not any(
                    canonical(p) in packages for p in import_map.get(name, [])
                ):
                    raise ValueError(f"Unreviewed import: {name}")
    if installed:
        from packaging.requirements import Requirement

        pending = [Requirement(item) for item in roots]
        seen = set()
        while pending:
            requirement = pending.pop()
            if requirement.marker and not requirement.marker.evaluate({"extra": ""}):
                continue
            name = canonical(requirement.name)
            if name in seen:
                continue
            seen.add(name)
            entry = packages.get(name)
            if not entry or name not in lock_entries:
                raise ValueError(f"Unreviewed transitive dependency: {name}")
            distribution = metadata.distribution(name)
            if distribution.version != entry["version"]:
                raise ValueError(f"Installed version mismatch: {name}")
            if name == "numpy":
                config = Path(distribution.locate_file("numpy/__config__.py")).read_text()
                if config.count('"name": "msvc"') < 2 or '"name": "gcc"' in config:
                    raise ValueError("NumPy requires the audited MSVC build")
            expected_binaries = entry.get("binary_hashes", {})
            actual_binaries = {
                str(path).replace("\\", "/")
                for path in distribution.files or []
                if str(path).lower().endswith((".pyd", ".dll", ".exe"))
                and not str(path).startswith("..")
            }
            if actual_binaries != set(expected_binaries):
                raise ValueError(f"Unreviewed binary inventory: {name}")
            for path, expected_hash in expected_binaries.items():
                if digest(Path(distribution.locate_file(path))) != expected_hash:
                    raise ValueError(f"Unreviewed binary content: {name}/{path}")
            if distribution.version not in requirement.specifier:
                raise ValueError(f"Incompatible dependency: {requirement}")
            pending.extend(Requirement(item) for item in distribution.requires or [])
        for dist in metadata.distributions():
            if canonical(dist.metadata["Name"]) in FORBIDDEN_NAMES:
                raise ValueError(f"Forbidden installed component: {dist.metadata['Name']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--installed", action="store_true")
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    try:
        manifest, packages = validate_manifest()
        validate_project(packages, args.installed, build=args.build)
    except (ValueError, KeyError, OSError, metadata.PackageNotFoundError) as error:
        raise SystemExit(f"License audit blocked: {error}") from error
    print(f"License audit passed: {len(packages)} packages, {len(manifest['models'])} models")


if __name__ == "__main__":
    main()
