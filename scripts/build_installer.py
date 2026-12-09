"""Compile an internal NSIS candidate from a separately audited native package."""

import argparse
import json
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

from noteforge import __version__
from noteforge.models import sha256_file

ROOT = Path(__file__).resolve().parents[1]


def nsis_toolchain():
    manifest = json.loads((ROOT / "license_manifest.json").read_text(encoding="utf-8"))
    entry = next(e for e in manifest["installer_tools"] if e["name"] == "nsis")
    if entry["status"] != "approved" or entry["compressor"] != "zlib":
        raise ValueError("Installer toolchain not approved")
    artifact = entry["artifact"]
    cache = ROOT / ".tools/downloads" / artifact["filename"]
    cache.parent.mkdir(parents=True, exist_ok=True)
    if not cache.exists():
        temporary = cache.with_suffix(".part")
        try:
            urllib.request.urlretrieve(artifact["url"], temporary)
            if (
                temporary.stat().st_size != artifact["size"]
                or sha256_file(temporary) != artifact["sha256"]
            ):
                raise ValueError("NSIS download hash mismatch")
            temporary.replace(cache)
        finally:
            temporary.unlink(missing_ok=True)
    if cache.stat().st_size != artifact["size"] or sha256_file(cache) != artifact["sha256"]:
        raise ValueError("NSIS archive hash mismatch")
    destination = ROOT / ".tools/nsis"
    with zipfile.ZipFile(cache) as archive:
        for info in archive.infolist():
            path = (destination / info.filename).resolve()
            if (
                not path.is_relative_to(destination.resolve())
                or (info.external_attr >> 16) & 0o170000 == 0o120000
            ):
                raise ValueError("Unsafe NSIS archive member")
        archive.extractall(destination)
    folder = destination / "nsis-3.13"
    for relative, expected in entry["selected_files"].items():
        if sha256_file(folder / relative) != expected:
            raise ValueError(f"NSIS toolchain file mismatch: {relative}")
    return folder / "makensis.exe"


def write_uninstall_lists(package):
    package = Path(package).resolve()
    # Never include user data in a removable file list. The separate package audit
    # also rejects these formats; this is kept local to the deletion contract.
    protected = {
        ".nforge",
        ".wav",
        ".mp3",
        ".flac",
        ".m4a",
        ".ogg",
        ".pdf",
        ".mid",
        ".midi",
        ".musicxml",
        ".mxl",
        ".onnx",
        ".db",
        ".sqlite",
    }
    files = sorted(
        p.relative_to(package).as_posix()
        for p in package.rglob("*")
        if p.is_file() and p.name not in ("install-files.txt", "install-dirs.txt")
    )
    if not files or any(
        Path(p).suffix.lower() in protected or "\n" in p or "\r" in p or ".." in p or ":" in p
        for p in files
    ):
        raise ValueError("User data or unsafe path in installer payload")
    directories = sorted(
        {str(Path(p).parent).replace("\\", "/") for p in files}
        | {p.relative_to(package).as_posix() for p in package.rglob("*") if p.is_dir()},
        key=lambda p: (-p.count("/"), p),
        reverse=False,
    )
    for filename, values in (
        ("install-files.txt", files),
        ("install-dirs.txt", [p for p in directories if p != "."]),
    ):
        # FileReadUTF16LE reads code units directly; omit BOM from the first path.
        (package / filename).write_bytes(("\r\n".join(values) + "\r\n").encode("utf-16-le"))
    return len(files)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    package = args.package.resolve(strict=True)
    subprocess.run([sys.executable, str(ROOT / "scripts/check_licenses.py")], cwd=ROOT, check=True)
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/audit_package.py"),
            str(package),
            "--report",
            str(ROOT / "reports/installer-payload.json"),
        ],
        cwd=ROOT,
        check=True,
    )
    write_uninstall_lists(package)
    compiler = nsis_toolchain()
    output = (
        args.output or ROOT / "dist/installer-candidate" / f"NoteForge_{__version__}_Setup.exe"
    ).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise ValueError("Installer already exists; preserve the previous candidate")
    subprocess.run(
        [
            str(compiler),
            "/V3",
            f"/DAPP_VERSION={__version__}",
            f"/DPACKAGE_DIR={package}",
            f"/DOUTPUT_FILE={output}",
            str(ROOT / "installer/NoteForge.nsi"),
        ],
        cwd=ROOT,
        check=True,
    )
    print(output)


if __name__ == "__main__":
    main()
