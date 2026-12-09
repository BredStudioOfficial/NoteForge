"""Fetch only the preselected CC-BY-4.0 held-out pairs, bounded ZIP byte ranges."""

import argparse
import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path

URL = "https://storage.googleapis.com/magentadata/datasets/e-gmd/v1.0.0/e-gmd-v1.0.0.zip"


class RemoteZip(io.RawIOBase):
    def __init__(self):
        with urllib.request.urlopen(urllib.request.Request(URL, method="HEAD"), timeout=30) as r:
            self.size = int(r.headers["Content-Length"])
        self.position = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        self.position = offset if whence == 0 else (
            self.position if whence == 1 else self.size) + offset
        return self.position

    def read(self, size=-1):
        size = self.size - self.position if size < 0 else min(size, self.size - self.position)
        if size > 16 * 1024**2:
            raise RuntimeError("Refusing a large ZIP range")
        if size <= 0:
            return b""
        request = urllib.request.Request(URL, headers={
            "Range": f"bytes={self.position}-{self.position + size - 1}",
        })
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 206:
                raise RuntimeError("Server ignored Range; refusing whole archive")
            data = response.read(size)
        if len(data) != size:
            raise RuntimeError("Incomplete ZIP range")
        self.position += len(data)
        return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path,
                        default=Path("docs/benchmarks/alpha2-evaluation-plan.json"))
    parser.add_argument("--destination", type=Path, default=Path(".tools/evaluation/alpha2"))
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    if plan["license"] != "CC-BY-4.0" or not plan["selected_before_inference"]:
        raise ValueError("Evaluation selection/license not approved")
    with zipfile.ZipFile(RemoteZip()) as archive:
        names = set(archive.namelist())
        for index, row in enumerate(plan["samples"], 1):
            folder = args.destination / f"sample{index:02}"
            folder.mkdir(parents=True, exist_ok=True)
            hashes = {}
            for field, filename in (("audio_filename", "sample.wav"),
                                    ("midi_filename", "reference.mid")):
                destination = folder / filename
                if destination.exists():
                    data = destination.read_bytes()
                else:
                    name = next(n for n in names if n == row[field]
                                or n.endswith("/" + row[field]))
                    if archive.getinfo(name).file_size > 16 * 1024**2:
                        raise ValueError("Sample exceeds download budget")
                    data = archive.read(name)
                    destination.write_bytes(data)
                hashes[filename] = hashlib.sha256(data).hexdigest()
            provenance = {"dataset": "E-GMD", "version": "1.0.0", "license": "CC-BY-4.0",
                          "archive": URL, "sample": row, "sha256": hashes,
                          "attribution": "Google LLC; Callender, Hawthorne, Engel (2020).",
                          "distributed": False}
            (folder / "provenance.json").write_text(json.dumps(provenance, indent=2),
                                                    encoding="utf-8")
            print(folder.name, row["id"], row["kit_name"], flush=True)


if __name__ == "__main__":
    main()
