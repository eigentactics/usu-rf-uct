# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""run_ab.py --chip: refuse images built for another chip; the hello reply check accepts S3 boards."""
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_run_ab():
    sys.modules.setdefault("serial", types.ModuleType("serial"))  # run_ab imports pyserial at top level
    saved = list(sys.path)
    sys.path.insert(0, str(HERE / "app-ab"))
    try:
        import run_ab
        return run_ab
    finally:
        sys.path[:] = saved


def header(chip_id):
    head = bytearray(24)
    head[0], head[3] = 0xE9, 0x2f  # magic, 4MB
    head[12:14] = chip_id.to_bytes(2, "little")
    return bytes(head)


class RunAbChip(unittest.TestCase):
    def setUp(self):
        self.run_ab = load_run_ab()
        self.tmp = tempfile.TemporaryDirectory()
        self.c3 = Path(self.tmp.name) / "c3.bin"
        self.s3 = Path(self.tmp.name) / "s3.bin"
        self.c3.write_bytes(header(5))
        self.s3.write_bytes(header(9))

    def tearDown(self):
        self.tmp.cleanup()

    def test_image_chip_must_match(self):
        self.assertIsNone(self.run_ab.image_mismatch(self.c3, "esp32c3"))
        self.assertIsNone(self.run_ab.image_mismatch(self.s3, "esp32s3"))
        self.assertIn("built for esp32c3, not esp32s3", self.run_ab.image_mismatch(self.c3, "esp32s3"))
        self.assertIn("built for esp32s3, not esp32c3", self.run_ab.image_mismatch(self.s3, "esp32c3"))

    def test_default_chip_is_c3(self):
        self.assertEqual(self.run_ab.CHIP, "esp32c3")

    def test_hello_reply_pattern(self):
        source = (HERE / "app-ab" / "run_ab.py").read_text()
        pattern = re.search(r'rb"(hello from [^"]+)"', source)[1].encode().decode("unicode_escape").encode()
        for reply in (b"hello from esp32c3 n=3\n", b"hello from esp32s3 n=3\n"):
            self.assertTrue(re.fullmatch(pattern, reply))
        self.assertIsNone(re.fullmatch(pattern, b"hello from esp32 n=3\n"))


if __name__ == "__main__":
    unittest.main()
