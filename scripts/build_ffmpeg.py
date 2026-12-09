"""Build the reviewed, audio-only FFmpeg source; output is not approved for shipping yet."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "9.1"
SOURCE_SHA256 = "1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433"
MAKE_SHA256 = "af0bdba17f06fe037f0194069adaa31a8fe45f1a11381501896aea1fae37bd5d"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if sys.platform != "win32" or not shutil.which("cl"):
        raise SystemExit("An activated Windows MSVC x64 environment is required")
    bash = Path("C:/msys64/usr/bin/bash.exe")
    if not bash.is_file():
        raise SystemExit("Preinstalled MSYS2 bash required")
    work = ROOT / ".tools/ffmpeg-build"
    work.mkdir(parents=True, exist_ok=True)
    tool_package = work / "make-4.4.1-3-x86_64.pkg.tar.zst"
    with urllib.request.urlopen("https://repo.msys2.org/msys/x86_64/" + tool_package.name,
                                timeout=60) as response:
        tool_package.write_bytes(response.read(2 * 1024 * 1024))
    if sha256(tool_package) != MAKE_SHA256:
        raise SystemExit("GNU Make package checksum mismatch")
    tool_directory = work / "build-tools"
    tool_directory.mkdir(exist_ok=True)
    tar = Path(os.environ["SystemRoot"]) / "System32/tar.exe"
    subprocess.run([tar, "-xf", tool_package, "-C", tool_directory, "usr/bin/make.exe"],
                   check=True)
    make = tool_directory / "usr/bin/make.exe"
    archive_path = work / f"ffmpeg-{VERSION}.tar.xz"
    if not archive_path.exists():
        with urllib.request.urlopen(f"https://ffmpeg.org/releases/{archive_path.name}",
                                    timeout=60) as response:
            archive_path.write_bytes(response.read(32 * 1024 * 1024))
    if sha256(archive_path) != SOURCE_SHA256:
        raise SystemExit("FFmpeg source checksum mismatch")
    source = work / f"ffmpeg-{VERSION}"
    if source.exists():
        raise SystemExit("Build source directory exists; use a fresh checkout")
    with tarfile.open(archive_path) as archive:
        for member in archive.getmembers():
            target = (work / member.name).resolve()
            if (not target.is_relative_to(work.resolve())
                    or not (member.isfile() or member.isdir())):
                raise SystemExit("Unsafe source archive member")
        archive.extractall(work)
    output = ROOT / "dist/ffmpeg"
    output.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment["NOTEFORGE_FFMPEG_SOURCE"] = str(source)
    environment["NOTEFORGE_FFMPEG_OUTPUT"] = str(output)
    environment["NOTEFORGE_MAKE"] = str(make)
    # These are semicolon-separated Windows SDK/MSVC paths, not POSIX path lists.
    environment["MSYS2_ENV_CONV_EXCL"] = "INCLUDE;LIB;LIBPATH"
    # Do not mix Git-for-Windows MSYS DLLs/sed/sh with the MSYS2 make process.
    # Keep MSVC's link.exe ahead of the unrelated MSYS utility with that name.
    compiler_directory = str(Path(shutil.which("cl")).parent)
    environment["PATH"] = os.pathsep.join([compiler_directory, str(bash.parent),
                                           environment["PATH"]])
    subprocess.run([make, "--version"], env=environment, check=True)
    subprocess.run([bash, "--noprofile", "--norc", "scripts/build_ffmpeg.sh"],
                   cwd=ROOT, env=environment, check=True)
    binary = output / "bin"
    # Use only already audited, unmodified CPython Microsoft runtime binaries.
    manifest = json.loads((ROOT / "license_manifest.json").read_text(encoding="utf-8"))
    accepted = {a["sha256"] for e in manifest["platform_components"] for a in e["artifacts"]}
    for name in ("vcruntime140.dll", "vcruntime140_1.dll"):
        runtime = Path(sys.base_prefix) / name
        if not runtime.is_file() or sha256(runtime) not in accepted:
            raise SystemExit("Unreviewed Microsoft runtime")
        shutil.copyfile(runtime, binary / name)
    shutil.copyfile(archive_path, output / archive_path.name)
    shutil.copytree(ROOT / "licenses/ffmpeg/9.1", output / "licenses")
    shutil.copyfile(ROOT / "scripts/build_ffmpeg.sh", output / "BUILD_RECIPE.sh")
    subprocess.run([binary / "ffmpeg.exe", "-version"], check=True)
    license_text = subprocess.check_output([binary / "ffmpeg.exe", "-L"],
                                          stderr=subprocess.STDOUT).decode(errors="replace")
    if "Lesser General Public License" not in license_text or "--enable-gpl" in license_text:
        raise SystemExit("Unexpected FFmpeg license/configuration")
    with wave.open(str(work / "authored-silence.wav"), "wb") as audio:
        audio.setparams((1, 2, 44100, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(44100 * 2))
    clean = environment.copy()
    clean["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    subprocess.run([binary / "ffmpeg.exe", "-v", "error", "-nostdin", "-i",
                    work / "authored-silence.wav", "-ac", "2", "-ar", "22050",
                    "-c:a", "pcm_s16le", work / "decoded.wav"],
                   env=clean, cwd=work, check=True)
    inventory = {p.relative_to(output).as_posix(): sha256(p)
                 for p in output.rglob("*") if p.is_file()}
    (output / "BUILD_REPORT.json").write_text(json.dumps({
        "version": VERSION, "source_sha256": SOURCE_SHA256,
        "license": "LGPL-2.1-or-later", "binary_redistribution_approved": False,
        "integration": "separate-process", "source_modified": False,
        "network_enabled": False, "artifacts": inventory,
        "license_output": license_text,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
