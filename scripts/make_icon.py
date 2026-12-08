"""Rasterize NoteForge's own geometric SVG design to Windows ICO using only stdlib."""

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def color(x, y):
    if (x < 52 or x > 204) and (y < 52 or y > 204):
        if (x - (52 if x < 52 else 204)) ** 2 + (y - (52 if y < 52 else 204)) ** 2 > 52**2:
            return (0, 0, 0, 0)
    note = (76 <= x <= 181 and 75 - (x - 76) * 25 / 105 <= y <= 102 - (x - 76) * 25 / 105)
    note |= 76 <= x <= 94 and 88 <= y <= 183
    note |= 163 <= x <= 181 and 65 <= y <= 158
    angle = math.radians(20)
    for cx, cy in ((65, 183), (152, 158)):
        dx, dy = x - cx, y - cy
        u = dx * math.cos(angle) - dy * math.sin(angle)
        v = dx * math.sin(angle) + dy * math.cos(angle)
        note |= (u / 30) ** 2 + (v / 21) ** 2 <= 1
    return (161, 122, 255, 255) if note else (28, 32, 43, 255)


def png(size):
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            pixels = [color((x + dx) * 256 / size, (y + dy) * 256 / size)
                      for dx in (0.25, 0.75) for dy in (0.25, 0.75)]
            alpha = sum(p[3] for p in pixels)
            rows.extend([round(sum(p[c] * p[3] for p in pixels) / alpha)
                         if alpha else 0 for c in range(3)] + [round(alpha / 4)])

    def chunk(name, data):
        return (struct.pack(">I", len(data)) + name + data
                + struct.pack(">I", zlib.crc32(name + data)))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">2I5B", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))


def main():
    sizes = (16, 32, 48, 64, 128, 256)
    images = [png(size) for size in sizes]
    offset = 6 + len(sizes) * 16
    directory = bytearray(struct.pack("<3H", 0, 1, len(sizes)))
    for size, data in zip(sizes, images, strict=True):
        directory.extend(struct.pack("<4B2H2I", size % 256, size % 256, 0, 0,
                                     1, 32, len(data), offset))
        offset += len(data)
    (ROOT / "assets/NoteForge.ico").write_bytes(directory + b"".join(images))
    preview = ROOT / ".tools/NoteForge-icon-preview.png"
    preview.parent.mkdir(exist_ok=True)
    preview.write_bytes(images[-1])


if __name__ == "__main__":
    main()
