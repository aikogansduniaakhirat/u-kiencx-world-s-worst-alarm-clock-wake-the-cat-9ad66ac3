"""Ship the committed artwork to the path the make.fun gate reads.

The graded box has no network and no imaging stack, so the drawing is made
ahead of time by art/render.py (Pillow, operator machine only) and stored as
art/entry.png. This entrypoint never draws anything: it loads those exact
bytes, inspects the PNG header by hand with `struct`, and hands the same byte
string to ${MAKEFUN_OUTPUT_DIR:-/output}/entry.png.

Every rule the gate can complain about is checked before the copy, so a bad
artifact fails in this process with a readable message instead of failing
silently inside the scorer. Nothing in this file reads the clock, samples
randomness, or re-encodes the image, which is why repeated runs are
byte-identical.
"""

# ---------------------------------------------------------------------------
# Check map: kit rule -> what is inspected -> exact bytes touched
#
#   signature        "the submission must be a PNG"       bytes 0..8
#                    (8-byte magic 89 50 4E 47 0D 0A 1A 0A)
#   ihdr / first     "the header must be well formed"     bytes 12..16
#                    (chunk type of the opening chunk, "IHDR")
#   dimensions       "exactly 1024x1024"                  bytes 16..24
#                    (IHDR width + height, big-endian uint32 each)
#   size             "at most 1,048,576 bytes"            whole file length
#   trailer          "the image must be complete"         last 12 bytes
#                    (zero-length IEND chunk + fixed CRC AE 42 60 82)
#   pinned digest    "ship the reviewed art"              whole file, sha256
#   copy             "the shipped bytes are the art"      whole file, re-read
#   reproducibility  "two runs give the same file"        whole file, sha256
#
# Only the 24-byte prefix is interpreted with `struct`; the IDAT chunk that
# holds the pixels is never parsed or re-encoded, it is copied verbatim. No
# trailing chunks (IEND, or anything an encoder may append) are inspected
# either, because the gate scores the bytes as delivered.
# ---------------------------------------------------------------------------

from __future__ import annotations

import hashlib
import os
import shutil
import struct
import sys
from pathlib import Path

ART_REL = Path("art") / "entry.png"
OUTPUT_NAME = "entry.png"

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
SIDE = 1024
BYTE_CAP = 1_048_576

# The last chunk of every complete PNG: zero-length IEND plus its fixed CRC.
IEND_CHUNK = b"\x00\x00\x00\x00IEND\xaeB`\x82"

# sha256 of the committed art/entry.png. Pinned so the copy step can prove it
# shipped the reviewed picture and not a truncated or regenerated lookalike.
ART_SHA256 = "2aba834177bb96640c8377effd67fa1a698b535810e41011458412f238c79992"

# Byte layout of a PNG stream's opening chunk:
#   0..8    signature
#   8..12   IHDR chunk length (always 13)
#   12..16  chunk type, must be the ASCII bytes "IHDR"
#   16..24  width, height as big-endian unsigned 32-bit integers
CHUNK_TYPE = slice(12, 16)
CHUNK_SIZE = slice(16, 24)


class GateError(Exception):
    """A check the bounty's scorer would also reject."""


def fail(rule: str, detail: str) -> "GateError":
    """Build the error for a failed rule; kept separate so the text is uniform."""
    return GateError(f"{rule}: {detail}")


def art_file() -> Path:
    """The committed PNG, resolved against this file rather than the cwd."""
    return Path(__file__).resolve().parent / ART_REL


def load_art(path: Path | None = None) -> bytes:
    """Read the committed artwork once and return its bytes unchanged."""
    source = path or art_file()
    try:
        return source.read_bytes()
    except OSError as exc:
        raise fail("art", f"cannot read {source}: {exc}") from exc


def check_signature(data: bytes) -> None:
    """The stream must open with the eight PNG signature bytes."""
    if not data:
        raise fail("signature", "file is empty")
    if data[: len(PNG_MAGIC)] != PNG_MAGIC:
        got = data[: len(PNG_MAGIC)].hex(" ")
        raise fail("signature", f"expected {PNG_MAGIC.hex(' ')}, got {got or 'nothing'}")


def check_first_chunk(data: bytes) -> None:
    """A valid PNG starts with the IHDR chunk; anything else is malformed."""
    if len(data) < CHUNK_SIZE.stop:
        raise fail("ihdr", f"file is only {len(data)} bytes, header is cut off")
    kind = data[CHUNK_TYPE]
    if kind != b"IHDR":
        raise fail("ihdr", f"first chunk is {kind!r}, expected b'IHDR'")


def read_dimensions(data: bytes) -> tuple[int, int]:
    """Unpack width and height straight from IHDR — no image decoder involved."""
    width, height = struct.unpack(">II", data[CHUNK_SIZE])
    return width, height


def check_dimensions(width: int, height: int) -> None:
    """The judged canvas is square at exactly 1024 pixels a side."""
    if (width, height) != (SIDE, SIDE):
        raise fail("dimensions", f"image is {width}x{height}, gate wants {SIDE}x{SIDE}")


def check_size(data: bytes) -> None:
    """Stay under the bounty's upload ceiling before writing anything."""
    if len(data) > BYTE_CAP:
        raise fail("size", f"{len(data)} bytes exceeds the {BYTE_CAP}-byte cap")


def check_trailer(data: bytes) -> None:
    """A complete PNG ends with IEND; a truncated download does not."""
    if len(data) < len(PNG_MAGIC) + len(IEND_CHUNK):
        raise fail("trailer", f"file is only {len(data)} bytes, shorter than a PNG skeleton")
    if not data.endswith(IEND_CHUNK):
        tail = data[-len(IEND_CHUNK):]
        raise fail(
            "trailer",
            f"stream is truncated: last {len(IEND_CHUNK)} bytes are {tail.hex(' ')}, "
            f"not the IEND chunk",
        )


def check_pinned_digest(data: bytes) -> None:
    """The bytes in hand must hash to the committed art file's recorded digest."""
    actual = fingerprint(data)
    if actual != ART_SHA256:
        raise fail(
            "reproducibility",
            f"sha256 {actual} does not match the pinned {ART_SHA256} for art/entry.png",
        )


def inspect(data: bytes) -> tuple[int, int]:
    """Run every header rule in reading order and return the verified size."""
    check_size(data)
    check_signature(data)
    check_first_chunk(data)
    width, height = read_dimensions(data)
    check_dimensions(width, height)
    check_trailer(data)
    check_pinned_digest(data)
    return width, height


def destination() -> Path:
    """Honour MAKEFUN_OUTPUT_DIR, defaulting to the sealed path /output."""
    return Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")) / OUTPUT_NAME


def publish(source: Path, target: Path) -> None:
    """Copy the artifact byte for byte after making sure the directory exists."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.resolve() == source.resolve():
        return
    shutil.copyfile(source, target)


def fingerprint(blob: bytes) -> str:
    """Content hash used to prove the copy is the same bytes, not just as long."""
    return hashlib.sha256(blob).hexdigest()


def confirm(target: Path, data: bytes) -> str:
    """Re-read the file on disk and refuse to report success on any mismatch."""
    try:
        landed = target.read_bytes()
    except OSError as exc:
        raise fail("copy", f"cannot read back {target}: {exc}") from exc
    if len(landed) != len(data):
        raise fail(
            "copy",
            f"{target} holds {len(landed)} bytes, the source has {len(data)}",
        )
    if landed != data:
        raise fail("copy", f"{target} differs byte-wise from {art_file().name}")
    expected = fingerprint(load_art(art_file()))
    actual = fingerprint(landed)
    if actual != expected:
        raise fail(
            "reproducibility",
            f"sha256 {actual} for {target} != {expected} for {art_file().name}",
        )
    return actual


def run() -> int:
    source = art_file()
    data = load_art(source)
    width, height = inspect(data)
    print(f"art  {source.name}: {len(data)} bytes, {width}x{height}")

    target = destination()
    publish(source, target)
    digest = confirm(target, data)
    print(f"wrote {target} ({len(data)} bytes, sha256 {digest})")
    return 0


def main() -> int:
    try:
        return run()
    except GateError as exc:
        print(f"gate rejected the entry -> {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
