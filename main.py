"""Entrypoint for the make.fun bounty "World's Worst Alarm Clock: Wake the Cat".

The graded sandbox has no network and no image library, so the picture itself
is committed at art/entry.png (rendered by art/render.py on the author's
machine with Pillow) and this program's only job is to copy those exact bytes
to ${MAKEFUN_OUTPUT_DIR:-/output}/entry.png.

The gate wants a whole PNG, at most 1,048,576 bytes, exactly 1024x1024, so the
file is checked by reading its header directly with `struct` -- no decoder, and
the same numbers the sealed scorer will read. Nothing here is random or clock
dependent, so two runs write identical bytes.
"""

from __future__ import annotations

import os
import struct
from pathlib import Path

ART = Path(__file__).resolve().parent / "art" / "entry.png"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
SIDE = 1024


def read_art() -> bytes:
    data = ART.read_bytes()
    return data


def verify(data: bytes) -> tuple[int, int]:
    """Fail loudly on anything the gate would refuse: shape, size, header."""
    if len(data) > MAX_BYTES:
        raise SystemExit(f"gate: {len(data)} bytes is over the {MAX_BYTES} cap")
    if data[:8] != PNG_SIGNATURE:
        raise SystemExit("gate: not a PNG (bad signature)")
    if data[12:16] != b"IHDR":
        raise SystemExit("gate: first chunk is not IHDR")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (SIDE, SIDE):
        raise SystemExit(f"gate: image is {width}x{height}, the gate wants {SIDE}x{SIDE}")
    return width, height


def main() -> None:
    data = read_art()
    width, height = verify(data)

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(data)

    written = target.read_bytes()
    if written != data:
        raise SystemExit("gate: the file on disk differs from the source bytes")
    print(f"wrote {target} ({width}x{height}, {len(data)} bytes)")


if __name__ == "__main__":
    main()
