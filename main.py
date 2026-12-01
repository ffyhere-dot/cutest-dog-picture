"""Cutest Dog Picture Showdown — make.fun entry.

Copies the AI-generated golden-puppy portrait shipped in this
repository (dog.png) to /output/entry.png (or ./output/entry.png when
run locally without a sandbox /output directory).

Python 3 standard library only. Fully deterministic: no randomness,
no network, no arguments, no environment reads. The image is copied
byte for byte, never re-encoded or altered — so the picture the
harness grades is exactly the picture rehearsed here.
"""

from __future__ import annotations

import os
import shutil
import struct
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dog.png")

MAX_BYTES = 1_048_576  # gate: at most 1 MiB
MAX_DIMENSION = 1024  # gate: at most 1024 x 1024 pixels

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

OUTPUT_DIR = "/output"
FALLBACK_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")


def choose_output_path() -> str:
    """Prefer the sandbox /output; fall back to ./output locally."""
    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        return os.path.join(OUTPUT_DIR, "entry.png")
    except OSError:
        os.makedirs(FALLBACK_DIR, exist_ok=True)
        return os.path.join(FALLBACK_DIR, "entry.png")


def png_dimensions(data: bytes) -> tuple[int, int]:
    """Read width and height from a PNG's IHDR chunk (stdlib only)."""
    if len(data) < 24 or data[:8] != PNG_SIGNATURE:
        raise ValueError("not a PNG file")
    if data[12:16] != b"IHDR":
        raise ValueError("PNG has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def main() -> int:
    if not os.path.isfile(SOURCE):
        print(f"error: source image missing: {SOURCE}", file=sys.stderr)
        return 1
    with open(SOURCE, "rb") as handle:
        source_bytes = handle.read()

    try:
        width, height = png_dimensions(source_bytes)
    except ValueError as exc:
        print(f"error: invalid source image: {exc}", file=sys.stderr)
        return 1
    if len(source_bytes) > MAX_BYTES:
        print(
            f"error: source image {len(source_bytes)} bytes exceeds "
            f"{MAX_BYTES}",
            file=sys.stderr,
        )
        return 1
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        print(
            f"error: source image {width}x{height} exceeds "
            f"{MAX_DIMENSION}x{MAX_DIMENSION}",
            file=sys.stderr,
        )
        return 1

    path = choose_output_path()
    shutil.copyfile(SOURCE, path)
    os.chmod(path, 0o644)

    # Read-back verification: the graded file must be byte-for-byte the
    # rehearsed portrait and still inside the gate.
    with open(path, "rb") as handle:
        written = handle.read()
    if written != source_bytes:
        print("error: entry.png differs from dog.png", file=sys.stderr)
        return 1
    width, height = png_dimensions(written)
    if len(written) > MAX_BYTES or width > MAX_DIMENSION or height > MAX_DIMENSION:
        print("error: entry.png outside the gate", file=sys.stderr)
        return 1
    print(f"wrote {len(written)} bytes, {width}x{height} PNG to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
