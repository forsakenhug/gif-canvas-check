import json
from pathlib import Path
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

PALETTE = b"\x00\x00\x00\xff\xff\xff"
SCRIPT = Path(__file__).with_name("gif_canvas_check.py")


def gif(canvas, frames, local_palette=False, comment=False):
    out = bytearray(b"GIF89a" + pack("<HHBBB", *canvas, 0x80, 0, 0) + PALETTE)
    if comment:
        out.extend(b"!\xfe\x03,;!\x00")
    for x, y, w, h in frames:
        out.extend(b"," + pack("<HHHHB", x, y, w, h, 0x80 if local_palette else 0))
        if local_palette:
            out.extend(PALETTE)
        # Clear + black for each pixel keeps the LZW code width at 3 bits.
        n = acc = 0
        data = bytearray()
        for c in [4, 0] * (w * h) + [5]:
            acc |= c << n
            n += 3
            if n >= 8:
                data.append(acc & 255)
                acc >>= 8
                n -= 8
        if n:
            data.append(acc)
        out.append(2)
        for i in range(0, len(data), 255):
            block = data[i:i + 255]
            out.extend(bytes([len(block)]) + block)
        out.append(0)
    return bytes(out) + b";"


class CLI(unittest.TestCase):
    def check(self, data):
        with TemporaryDirectory() as temp:
            file = Path(temp) / "probe.gif"
            file.write_bytes(data)
            return subprocess.run([sys.executable, str(SCRIPT), str(file)],
                                  capture_output=True, text=True, timeout=10)

    def test_first_page_canvas_clips_two_later_frames(self):
        r = self.check(gif((48, 36), [(0, 0, 48, 36), (0, 0, 96, 72), (0, 0, 75, 53)]))
        self.assertEqual(r.returncode, 1)
        result = json.loads(r.stdout)
        self.assertEqual(result["frames"], 3)
        self.assertEqual([f["frame"] for f in result["overflow"]], [2, 3])

    def test_same_frames_fit_common_canvas(self):
        r = self.check(gif((96, 72), [(0, 0, 48, 36), (0, 0, 96, 72), (0, 0, 75, 53)]))
        self.assertEqual(r.returncode, 0)
        self.assertFalse(json.loads(r.stdout)["overflow"])

    def test_bottom_only_and_offset_overflows(self):
        r = self.check(gif((84, 34), [(0, 0, 84, 34), (0, 0, 44, 68), (80, 0, 9, 3)]))
        self.assertEqual(r.returncode, 1)
        self.assertEqual([(f["right"], f["bottom"]) for f in json.loads(r.stdout)["overflow"]],
                         [(44, 68), (89, 3)])

    def test_exact_edge_local_palette_and_extension(self):
        r = self.check(gif((8, 8), [(7, 7, 1, 1)], local_palette=True, comment=True))
        self.assertEqual(r.returncode, 0)

    def test_truncated_image_data(self):
        r = self.check(gif((8, 8), [(0, 0, 8, 8)])[:-4])
        self.assertEqual(r.returncode, 2)
        self.assertIn("truncated GIF", r.stderr)

    def test_non_gif(self):
        self.assertEqual(self.check(b"not a GIF").returncode, 2)

    def test_empty_gif(self):
        self.assertEqual(self.check(gif((8, 8), [])).returncode, 2)


if __name__ == "__main__":
    unittest.main()
