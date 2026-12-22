"""Check whether GIF frame rectangles fit their declared canvas."""
import argparse
import json
from pathlib import Path
from struct import unpack
import sys


def read_exact(stream, length):
    data = stream.read(length)
    if len(data) != length:
        raise ValueError("truncated GIF")
    return data


def skip_blocks(stream):
    while length := read_exact(stream, 1)[0]:
        read_exact(stream, length)


def skip_palette(stream, flags):
    if flags & 0x80:
        read_exact(stream, 3 * (2 << (flags & 7)))


def inspect(stream):
    if read_exact(stream, 6) not in (b"GIF87a", b"GIF89a"):
        raise ValueError("not a GIF87a or GIF89a file")
    width, height, flags, _, _ = unpack("<HHBBB", read_exact(stream, 7))
    if not width or not height:
        raise ValueError("zero-sized canvas")
    skip_palette(stream, flags)
    count = 0
    overflow = []
    while True:
        tag = read_exact(stream, 1)
        if tag == b";":
            if not count:
                raise ValueError("GIF contains no image frames")
            return {"canvas": [width, height], "frames": count, "overflow": overflow}
        if tag == b"!":
            read_exact(stream, 1)
            skip_blocks(stream)
        elif tag == b",":
            x, y, w, h, flags = unpack("<HHHHB", read_exact(stream, 9))
            if not w or not h:
                raise ValueError("zero-sized frame")
            count += 1
            if x + w > width or y + h > height:
                overflow.append({"frame": count, "x": x, "y": y, "width": w,
                                 "height": h, "right": x + w, "bottom": y + h})
            skip_palette(stream, flags)
            read_exact(stream, 1)  # LZW minimum code size; no pixel decoding
            skip_blocks(stream)
        else:
            raise ValueError(f"unexpected GIF block {tag.hex()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gif", type=Path)
    args = parser.parse_args()
    try:
        with args.gif.open("rb") as stream:
            result = inspect(stream)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(bool(result["overflow"]))


if __name__ == "__main__":
    raise SystemExit(main())
