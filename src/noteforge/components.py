"""Verified original-publisher download and transactional external tool preparation."""

import hashlib
import json
import logging
import os
import shutil
import subprocess
import tempfile
import urllib.request
import uuid
import zipfile
from pathlib import Path

from noteforge.models import data_root, resource_root, sha256_file


def verify_audio(directory, entry):
    directory = Path(directory).resolve()
    for relative, expected in entry["bundle_files"].items():
        path = (directory / relative).resolve()
        if (
            not path.is_relative_to(directory)
            or not path.is_file()
            or sha256_file(path) != expected
        ):
            raise ValueError("Аудиокомпонент требует восстановления")


def repair_audio(root, entry, token):
    """Repair from an embedded, pinned local archive without private GitHub access."""
    root = Path(root).resolve()
    destination = root / "components/ffmpeg"
    try:
        verify_audio(destination, entry)
        return
    except (OSError, ValueError):
        pass
    archive = (root / entry["repair_archive"]["path"]).resolve()
    if (
        not archive.is_relative_to(root)
        or not archive.is_file()
        or sha256_file(archive) != entry["repair_archive"]["sha256"]
    ):
        raise ValueError("Резервный компонент повреждён. Повторите установку NoteForge.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="noteforge-audio-", dir=destination.parent) as temp:
        prepared = Path(temp) / "prepared"
        prepared.mkdir()
        with zipfile.ZipFile(archive) as source:
            names = source.namelist()
            if len(names) != len(set(names)) or set(names) != set(entry["bundle_files"]):
                raise ValueError("Состав резервного компонента не совпадает")
            for name in names:
                token.check()
                target = (prepared / name).resolve()
                if not target.is_relative_to(prepared.resolve()):
                    raise ValueError("Недопустимый путь резервного компонента")
                data = source.read(name)
                if hashlib.sha256(data).hexdigest() != entry["bundle_files"][name]:
                    raise ValueError("Контрольная сумма резервного файла не совпадает")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        token.check()
        backup = destination.with_name(destination.name + ".previous-" + uuid.uuid4().hex)
        if destination.exists():
            destination.replace(backup)
        try:
            prepared.replace(destination)
        except OSError:
            if backup.exists():
                backup.replace(destination)
            raise


def renderer_approval():
    root = resource_root()
    manifest = json.loads((root / "license_manifest.json").read_text(encoding="utf-8"))
    entry = next(e for e in manifest["external_programs"] if e["name"] == "musescore-studio")
    approval = entry.get("managed_install", {})
    if (
        entry.get("status") != "approved"
        or entry.get("integration") != "separate-process"
        or entry.get("bundled") is not False
        or approval.get("status") != "approved"
        or approval.get("delivery") != "original-publisher-download"
    ):
        raise ValueError("Установка нотного движка не допущена")
    index = (root / approval["file_map"]).resolve()
    if (
        not index.is_relative_to(root.resolve())
        or sha256_file(index) != approval["file_map_sha256"]
    ):
        raise ValueError("Реестр нотного движка повреждён")
    return entry, json.loads(index.read_text(encoding="utf-8"))


def verify_renderer(directory, files=None, token=None):
    if files is None:
        _, files = renderer_approval()
    directory = Path(directory).resolve()
    for relative, expected in files.items():
        if token:
            token.check()
        path = (directory / relative).resolve()
        if (
            not path.is_relative_to(directory)
            or not path.is_file()
            or sha256_file(path) != expected
        ):
            raise ValueError("Компонент создания нот требует восстановления")
    return directory / "MuseScore 4/bin/MuseScore4.exe"


def download_verified(artifact, destination, token, progress=None):
    """Never expose partial or unverified content at destination."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    token.check()
    if (
        destination.is_file()
        and destination.stat().st_size == artifact["size"]
        and sha256_file(destination) == artifact["sha256"]
    ):
        if progress:
            progress(artifact["size"], artifact["size"])
        return destination
    logging.getLogger("noteforge.components").info(
        "Downloading approved %s", artifact.get("filename")
    )
    descriptor, temporary = tempfile.mkstemp(dir=destination.parent, suffix=".part")
    try:
        with os.fdopen(descriptor, "wb") as stream:
            with urllib.request.urlopen(artifact["url"], timeout=15) as response:
                received = 0
                while block := response.read(64 * 1024):
                    token.check()
                    received += len(block)
                    if received > artifact["size"]:
                        raise ValueError("Размер загруженного компонента не совпадает")
                    stream.write(block)
                    if progress:
                        progress(received, artifact["size"])
        token.check()
        path = Path(temporary)
        if path.stat().st_size != artifact["size"] or sha256_file(path) != artifact["sha256"]:
            raise ValueError("Контрольная сумма загруженного компонента не совпадает")
        path.replace(destination)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return destination


def install_renderer(destination, token, progress=None):
    entry, files = renderer_approval()
    artifact = next(a for a in entry["artifacts"] if a["filename"].endswith(".msi"))
    expected_url = "https://github.com/musescore/MuseScore/releases/download/v4.7.8/"
    if artifact["url"] != expected_url + artifact["filename"]:
        raise ValueError("Источник нотного движка не разрешён")
    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    # The compressed download, expanded publisher payload and rollback need space.
    if shutil.disk_usage(destination.parent).free < artifact["size"] + 1000 * 1024**2:
        raise OSError("Недостаточно места для установки нотного движка")
    # Windows Installer rejects some paths around MAX_PATH, even though the
    # application itself supports Unicode/long paths. Extract in a short OS temp
    # directory, then copy the verified image beside its final destination.
    with tempfile.TemporaryDirectory(prefix="nf-") as temp:
        folder = Path(temp)
        installer = download_verified(
            artifact,
            data_root() / "downloads" / (artifact["sha256"] + ".msi"),
            token,
            progress,
        )
        target = folder / "prepared"
        # Administrative image extraction writes only to the staging directory;
        # it neither registers MuseScore nor installs another global application.
        # MSI properties require quotes around the value rather than the whole token.
        system = Path(os.environ.get("SystemRoot", "C:/Windows"))
        executable = system / "System32/msiexec.exe"
        log = data_root() / "logs" / ("renderer-msi-" + uuid.uuid4().hex + ".log")
        log.parent.mkdir(parents=True, exist_ok=True)
        command = (
            f'"{executable}" /a "{installer}" /qn /norestart TARGETDIR="{target}" /l*v "{log}"'
        )
        process = subprocess.Popen(
            command,
            executable=str(executable),
            shell=False,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        # Do not terminate an extracting publisher installer: defer cancellation
        # until it exits, so temporary files are never removed underneath it.
        try:
            code = process.wait(timeout=180)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise RuntimeError("Установка нотного движка превысила время ожидания") from None
        token.check()
        logging.getLogger("noteforge.components").info("Renderer MSI exit code: %s", code)
        if code:
            raise RuntimeError("Не удалось установить нотный движок")
        verify_renderer(target, files, token)
        for notice in entry["notices"]:
            source = resource_root() / notice["path"]
            if sha256_file(source) != notice["sha256"]:
                raise ValueError("Лицензионное уведомление нотного движка повреждено")
            shutil.copyfile(source, target / source.name)
        (target / "SOURCE.txt").write_text(
            entry["managed_install"]["source_url"] + "\n", encoding="utf-8"
        )
        # Keep the previous directory intact, including any unexpected user files.
        with tempfile.TemporaryDirectory(prefix="nf-", dir=destination.parent) as local:
            promoted = Path(local) / "ready"
            shutil.copytree(target, promoted)
            verify_renderer(promoted, files, token)
            backup = destination.with_name(destination.name + ".previous-" + uuid.uuid4().hex)
            if destination.exists():
                destination.replace(backup)
            try:
                promoted.replace(destination)
            except OSError:
                if backup.exists():
                    backup.replace(destination)
                raise
    return destination / "MuseScore 4/bin/MuseScore4.exe"
