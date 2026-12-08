"""Run the actual EXE from an unrelated directory without a developer Python path."""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--separator-directory", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    executable = args.executable.resolve(strict=True)
    report_path = args.report.resolve()
    with tempfile.TemporaryDirectory(prefix="noteforge-smoke-") as temporary:
        directory = Path(temporary)
        environment = os.environ.copy()
        for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "TCL_LIBRARY", "TK_LIBRARY"):
            environment.pop(key, None)
        environment["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
        environment["NOTEFORGE_DATA_DIR"] = str(directory / "userdata")
        output = directory / "result"
        command = [str(executable), "self-test", "--output", str(output),
                   "--model", str(args.model.resolve(strict=True))]
        if args.separator_directory:
            command += ["--separator-directory", str(args.separator_directory.resolve(strict=True))]
        result = subprocess.run(command, cwd=directory, env=environment, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=180)
        if result.returncode:
            raise SystemExit(f"EXE smoke test failed ({result.returncode}):\n"
                             f"{result.stdout}\n{result.stderr}")
        report = json.loads((output / "self-test.json").read_text(encoding="utf-8"))
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        if report["packaged"] is not True or Path(report["executable"]).resolve() != executable:
            raise SystemExit(f"Self-test must execute inside the compiled NoteForge.exe: {report}")
        print("Packaged CPU/GUI/MIDI/MusicXML/SQLite smoke test passed")


if __name__ == "__main__":
    main()
