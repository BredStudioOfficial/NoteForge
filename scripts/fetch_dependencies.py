"""Download only audited Windows wheels; all content is verified before installation."""

import argparse
import hashlib
import json
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    manifest = json.loads((ROOT / "license_manifest.json").read_text(encoding="utf-8"))
    target = ROOT / ".tools" / "audited-wheels"
    target.mkdir(parents=True, exist_ok=True)
    for package in manifest["packages"]:
        if package.get("scope") == "packager" and not args.build:
            continue
        if package["status"] != "approved":
            raise SystemExit(f"Unapproved dependency: {package['name']}")
        for artifact in package["artifacts"]:
            name = artifact["filename"]
            if Path(name).name != name or not name.endswith((".whl", ".tar.gz")):
                raise SystemExit("Unsafe artifact filename")
            path = target / name
            if path.exists():
                if sha256_file(path) != artifact["sha256"]:
                    raise SystemExit(f"Invalid existing wheel: {name}")
                continue
            if not artifact["url"].startswith("https://files.pythonhosted.org/"):
                raise SystemExit(f"Download reviewed private artifact first: {name}")
            with tempfile.NamedTemporaryFile(dir=target, suffix=".part", delete=False) as stream:
                temporary = Path(stream.name)
                try:
                    with urllib.request.urlopen(artifact["url"], timeout=60) as response:
                        total = 0
                        while block := response.read(64 * 1024):
                            total += len(block)
                            if total > 200 * 1024 * 1024:
                                raise ValueError("Oversized dependency")
                            stream.write(block)
                except BaseException:
                    stream.close()
                    temporary.unlink(missing_ok=True)
                    raise
            try:
                if sha256_file(temporary) != artifact["sha256"]:
                    raise ValueError(f"Checksum mismatch: {name}")
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
            print(f"Verified {name}", flush=True)


if __name__ == "__main__":
    main()
