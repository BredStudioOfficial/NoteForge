import json
import shutil
from pathlib import Path

import pytest

from noteforge.models import approved_model
from scripts.check_licenses import validate_manifest, validate_project

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def audit_copy(tmp_path):
    for name in ("license_manifest.json", "model_approvals.json", "pyproject.toml",
                 "requirements-lock-windows.txt", "requirements-build-windows.txt"):
        shutil.copyfile(ROOT / name, tmp_path / name)
    # The Windows sandbox's temporary root is long; use short fixture paths.
    manifest_path = tmp_path / "license_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    (tmp_path / "licenses").mkdir()
    count = 0
    entries = manifest["packages"] + manifest["models"]
    entries += manifest.get("platform_components", []) + manifest.get("external_programs", [])
    entries += manifest.get("system_services", [])
    entries += manifest.get("redistributed_programs", [])
    entries += manifest.get("installer_tools", [])
    for entry in entries:
        for notice in entry["notices"]:
            target = f"licenses/{count}.txt"
            shutil.copyfile(ROOT / notice["path"], tmp_path / target)
            notice["path"] = target
            count += 1
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    (tmp_path / "resources").mkdir()
    shutil.copyfile(ROOT / "resources/musescore-4.7.8-files.json",
                    tmp_path / "resources/musescore-4.7.8-files.json")
    return tmp_path


def modify_manifest(root, action):
    path = root / "license_manifest.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    action(data)
    path.write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize("license_id", ["CC-BY-NC-4.0", "CC-BY-NC-SA-4.0", "UNKNOWN"])
def test_restricted_and_unknown_licenses_block(audit_copy, license_id):
    modify_manifest(audit_copy, lambda d: d["models"][0].update(license=license_id))
    with pytest.raises(ValueError, match="license"):
        validate_manifest(audit_copy)
    with pytest.raises(ValueError, match="допущена"):
        approved_model(audit_copy)


def test_missing_notice_blocks(audit_copy):
    data = json.loads((audit_copy / "license_manifest.json").read_text())
    (audit_copy / data["models"][0]["notices"][0]["path"]).unlink()
    with pytest.raises(ValueError, match="Missing notice"):
        validate_manifest(audit_copy)


def test_changed_model_checksum_requires_new_approval(audit_copy):
    modify_manifest(audit_copy, lambda d: d["models"][0]["artifacts"][0].update(sha256="0" * 64))
    with pytest.raises(ValueError, match="requires approval"):
        validate_manifest(audit_copy)


def test_unreviewed_dependency_cannot_be_added(audit_copy):
    _, packages = validate_manifest(audit_copy)
    path = audit_copy / "pyproject.toml"
    text = path.read_text().replace('dependencies = [', 'dependencies = ["unknown-model==1.0",')
    path.write_text(text)
    with pytest.raises(ValueError, match="Unreviewed"):
        validate_project(packages, root=audit_copy)


def test_manifest_and_pins_are_consistent():
    _, packages = validate_manifest(ROOT)
    validate_project(packages, root=ROOT)


def test_unapproved_packager_version_blocks_even_without_install(audit_copy):
    _, packages = validate_manifest(audit_copy)
    path = audit_copy / "pyproject.toml"
    path.write_text(path.read_text().replace("Nuitka==2.7.12", "Nuitka==4.4.1"))
    with pytest.raises(ValueError, match="Version changed"):
        validate_project(packages, root=audit_copy)


def test_unknown_bundled_packager_license_blocks(audit_copy):
    modify_manifest(audit_copy, lambda d: next(
        p for p in d["packages"] if p["name"] == "Nuitka"
    )["bundled_components"].update(tqdm="UNKNOWN"))
    with pytest.raises(ValueError, match="Unknown bundled"):
        validate_manifest(audit_copy)


def test_system_service_approval_cannot_authorize_bundled_os_binaries(audit_copy):
    modify_manifest(audit_copy, lambda d: d["system_services"][0].update(bundled=True))
    with pytest.raises(ValueError, match="Unreviewed OS system service"):
        validate_manifest(audit_copy)
