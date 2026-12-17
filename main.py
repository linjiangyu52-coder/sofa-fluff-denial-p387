#!/usr/bin/env python3
"""Sofa Fluff Denial entry: "Untitled (Sofa, 2026)".

Writes the finished 1024x1024 picture to /output/entry.png, where the
pairwise judge reads it. The picture shows a proud golden retriever in a
bow tie, sitting amid exploded sofa cushion fluff behind a velvet rope,
presenting the wreckage as a museum exhibit plaque-read "UNTITLED" while
pretending it never touched the cushion.

The picture ships beside this file as entry.jpg. Before writing, the
program checks the bytes really are a 1024x1024 JPEG under the 1 MiB cap,
then writes them verbatim (atomically, via a temp file) so both grading
runs produce byte-identical output.
"""

import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.jpg")
TARGET = "/output/entry.png"
MAX_BYTES = 1_048_576
EXPECTED = (1024, 1024)


def jpeg_size(data: bytes) -> tuple[int, int]:
    """Return (width, height) from a JPEG's start-of-frame marker."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG (missing SOI marker)")
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            raise ValueError(f"bad marker at offset {i}")
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/SOF1/SOF2 carry the size
            height, width = struct.unpack(">HH", data[i + 5 : i + 9])
            return width, height
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2  # standalone markers have no length field
            continue
        (length,) = struct.unpack(">H", data[i + 2 : i + 4])
        i += 2 + length
    raise ValueError("no start-of-frame marker found")


def main() -> int:
    try:
        with open(SOURCE, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        print(f"cannot read picture: {exc}", file=sys.stderr)
        return 1

    if len(data) > MAX_BYTES:
        print(f"picture is {len(data)} bytes, over the {MAX_BYTES} cap",
              file=sys.stderr)
        return 1
    try:
        size = jpeg_size(data)
    except ValueError as exc:
        print(f"invalid picture: {exc}", file=sys.stderr)
        return 1
    if size != EXPECTED:
        print(f"picture is {size[0]}x{size[1]}, expected "
              f"{EXPECTED[0]}x{EXPECTED[1]}", file=sys.stderr)
        return 1

    out_dir = os.path.dirname(TARGET)
    os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(out_dir, ".entry.png.tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, TARGET)
    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {TARGET}: {size[0]}x{size[1]}, {len(data)} bytes, "
          f"sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
