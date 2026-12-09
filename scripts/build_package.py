"""Build a development candidate with audited Nuitka/MSVC; never publish a release."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from noteforge import __version__

ROOT = Path(__file__).resolve().parents[1]


def main():
    if sys.platform != "win32":
        raise SystemExit("Windows x64 and MSVC are required")
    if not shutil.which("cl"):
        raise SystemExit("Activate the Visual Studio 2022 x64 developer environment first")
    subprocess.run([sys.executable, "scripts/check_licenses.py", "--installed", "--build"],
                   cwd=ROOT, check=True)
    output = ROOT / "dist/candidate"
    output.mkdir(parents=True, exist_ok=True)
    if (output / "main.dist").exists():
        raise SystemExit("Candidate directory exists; choose a fresh checkout for a new build")
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(ROOT / "src")
    arguments = [
        sys.executable, "-m", "nuitka", "--standalone", "--msvc=14.3", "--lto=no",
        "--enable-plugin=tk-inter", "--disable-cache=ccache",
        "--noinclude-dlls=api-ms-win-crt-*.dll",
        "--experimental=force-dependencies-pefile", "--windows-console-mode=attach",
        "--output-filename=NoteForge.exe", f"--output-dir={output}",
        f"--report={output / 'compilation-report.xml'}", "--report-diffable",
        "--company-name=Bred Studio", "--product-name=NoteForge",
        f"--file-version={__version__.replace('-alpha.', '.')}",
        f"--product-version={__version__.replace('-alpha.', '.')}",
        "--file-description=NoteForge Alpha development candidate",
        f"--windows-icon-from-ico={ROOT / 'assets/NoteForge.ico'}",
        "--nofollow-import-to=pytest,ruff,pip,setuptools,meson,mesonpy,Cython,nuitka,"
        "ordered_set,zstandard,sympy,onnxruntime.tools,onnxruntime.quantization",
        "--noinclude-unittest-mode=nofollow", "--jobs=4", str(ROOT / "main.py"),
    ]
    # EOF denies every download prompt. pefile and disabled compiler caches avoid
    # fetching Dependency Walker, MinGW or ccache, including on unattended runners.
    subprocess.run(arguments, stdin=subprocess.DEVNULL, env=environment, cwd=ROOT, check=True)
    package = output / "main.dist"
    if not (package / "NoteForge.exe").is_file():
        raise SystemExit("NoteForge.exe is missing")
    for name in ("license_manifest.json", "model_approvals.json", "THIRD_PARTY_LICENSES.md",
                 "LICENSE_AUDIT.md", "WORK_REPORT_RU.md"):
        shutil.copyfile(ROOT / name, package / name)
    guide = "PORTABLE_RU.md" if __version__ == "0.1.0-alpha.1" else "INSTALLATION_RU.md"
    shutil.copyfile(ROOT / "docs" / guide, package / "README.md")
    (package / "docs").mkdir()
    for name in ("MANAGED_RENDERER_AUDIT_RU.md", "FFMPEG_COMPONENT_AUDIT_RU.md",
                 "PACKAGING_AUDIT_RU.md", "INSTALLER_AUDIT_RU.md"):
        shutil.copyfile(ROOT / "docs" / name, package / "docs" / name)
    shutil.copytree(ROOT / "licenses", package / "licenses")
    shutil.copytree(ROOT / "assets", package / "assets")
    shutil.copytree(ROOT / "resources", package / "resources")
    from stage_components import stage_package_components

    stage_package_components(package)
    files = sorted(path.relative_to(package).as_posix() for path in package.rglob("*")
                   if path.is_file())
    (output / "file-list.json").write_text(json.dumps(files, indent=2), encoding="utf-8")
    print(package)


if __name__ == "__main__":
    main()
