"""Publish the exact installer accepted in clean Windows, never an untested rebuild."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from noteforge import __version__
from noteforge.models import sha256_file
from scripts.verify_installer_acceptance import verify

REPOSITORY = "BredStudioOfficial/NoteForge"
DOCUMENTS = {"README.md", "CHANGELOG.md", "ROADMAP.md", "IMPLEMENTATION_PLAN.md",
             "WORK_REPORT_RU.md", "RESUME_RU.md", "release-readiness.json",
             "validation/INSTALLER_TEST_REPORT.json"}


def document_only(path):
    return path in DOCUMENTS or path.startswith("docs/")


def validate_source(run, comparison, source):
    if (not re.fullmatch(r"[0-9a-f]{40}", source) or run.get("headSha") != source
            or run.get("status") != "completed" or run.get("conclusion") != "success"
            or run.get("workflowName") != "Windows build"):
        raise ValueError("Release blocked: accepted build provenance not verified")
    files = comparison.get("files", [])
    if (comparison.get("status") not in ("identical", "ahead") or len(files) >= 300
            or any(not document_only(f["filename"])
                   or (f.get("previous_filename") and not document_only(f["previous_filename"]))
                   for f in files)):
        raise ValueError("Release blocked: application/build inputs changed since acceptance")


def gh_json(*arguments):
    result = subprocess.run(["gh", *arguments], capture_output=True, text=True,
                            encoding="utf-8", check=True)
    return json.loads(result.stdout)


def main():
    if os.environ.get("GITHUB_REPOSITORY") != REPOSITORY:
        raise ValueError("Release blocked: unexpected repository")
    acceptance = Path("validation/INSTALLER_TEST_REPORT.json")
    report = json.loads(acceptance.read_text(encoding="utf-8"))
    run_id, source = report.get("build_run_id"), report.get("source_commit", "")
    if not isinstance(run_id, int) or run_id <= 0 or not re.fullmatch(r"[0-9a-f]{40}", source):
        raise ValueError("Release blocked: missing accepted build run/commit")
    current = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    run = gh_json("run", "view", str(run_id), "--repo", REPOSITORY,
                  "--json", "headSha,status,conclusion,workflowName")
    comparison = gh_json("api", f"repos/{REPOSITORY}/compare/{source}...{current}")
    validate_source(run, comparison, source)
    destination = Path("dist/release")
    if destination.exists():
        raise ValueError("Release destination already exists")
    subprocess.run(["gh", "run", "download", str(run_id), "--repo", REPOSITORY,
                    "--name", "windows-candidate", "--dir", str(destination)], check=True)
    expected_names = {f"NoteForge_{__version__}_Setup.exe", "PACKAGE_TEST_REPORT.json",
                      "WORK_REPORT_RU.md", "SHA256SUMS.txt"}
    if {p.name for p in destination.iterdir()} != expected_names:
        raise ValueError("Release blocked: unexpected candidate assets")
    verified = set()
    for line in (destination / "SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines():
        checksum, name = line.split("  ", 1)
        if (name not in expected_names or name in verified
                or not re.fullmatch(r"[0-9a-f]{64}", checksum)
                or sha256_file(destination / name) != checksum):
            raise ValueError("Release blocked: candidate checksum mismatch")
        verified.add(name)
    if verified != expected_names - {"SHA256SUMS.txt"}:
        raise ValueError("Release blocked: incomplete candidate checksum list")
    installer = destination / f"NoteForge_{__version__}_Setup.exe"
    verify(installer, acceptance)
    shutil.copyfile(acceptance, destination / acceptance.name)
    shutil.copyfile("WORK_REPORT_RU.md", destination / "WORK_REPORT_RU.md")
    sums = [f"{sha256_file(p)}  {p.name}" for p in sorted(destination.iterdir())
            if p.name != "SHA256SUMS.txt"]
    (destination / "SHA256SUMS.txt").write_bytes(("\n".join(sums) + "\n").encode("utf-8"))
    print("Accepted installer promoted without rebuilding or changing its SHA-256")


if __name__ == "__main__":
    main()
