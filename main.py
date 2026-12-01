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


def _dir_writable(directory: str) -> bool:
    """True when directory exists as a directory and accepts a new file.

    makedirs(exist_ok=True) alone cannot tell us this: it succeeds
    when the directory already exists even if it is read-only, so a
    later copyfile would raise an uncaught PermissionError instead of
    falling back. A tiny probe file settles writability up front.
    """
    try:
        os.makedirs(directory, exist_ok=True)
    except FileExistsError:
        # The path exists but is a regular file, not a directory.
        return False
    except OSError:
        return False
    if not os.path.isdir(directory):
        return False
    probe = os.path.join(directory, ".write-probe")
    try:
        with open(probe, "wb") as handle:
            handle.write(b"")
    except OSError:
        return False
    try:
        os.unlink(probe)
    except OSError:
        pass
    return True


def choose_output_path() -> str:
    """Prefer the sandbox /output; fall back to ./output locally.

    /output is used only when it is provably writable; otherwise the
    entry lands in ./output. Raises OSError when neither directory
    can be used, so main() can report it instead of trace-backing.
    """
    for directory in (OUTPUT_DIR, FALLBACK_DIR):
        if _dir_writable(directory):
            return os.path.join(directory, "entry.png")
    raise OSError(f"no writable output directory ({OUTPUT_DIR} or {FALLBACK_DIR})")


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

    try:
        path = choose_output_path()
    except OSError as exc:
        print(f"error: cannot pick an output path: {exc}", file=sys.stderr)
        return 1
    try:
        shutil.copyfile(SOURCE, path)
    except OSError as exc:
        print(f"error: cannot write {path}: {exc}", file=sys.stderr)
        return 1
    try:
        os.chmod(path, 0o644)
    except OSError as exc:
        # Best effort only: the entry is already written byte-for-byte,
        # and a filesystem that rejects chmod must not fail the run.
        print(f"warning: chmod {path} failed: {exc}", file=sys.stderr)

    # Read-back verification: the graded file must be byte-for-byte the
    # rehearsed portrait and still inside the gate.
    try:
        with open(path, "rb") as handle:
            written = handle.read()
    except OSError as exc:
        print(f"error: cannot read back {path}: {exc}", file=sys.stderr)
        return 1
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
