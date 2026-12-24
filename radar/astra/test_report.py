# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Synthetic protocol checks, no USB or SDK needed."""
from io import BytesIO, StringIO
import unittest

from capture import collect, plan
from report import read, spread


class Reply(BytesIO):
    def write(self, data):
        self.command = data


class Protocol(unittest.TestCase):
    def setUp(self):
        cfg = "ASTRA cfg ch=1 second=0 qdbm=8 gain=65 fft=65 wide=1\n"
        self.adc = (cfg + "ASTRA burst d 1 2 0 1 1\n"
                    "ADC 128 8192 8192 16800 -512 0 77 65.0 -0.0625\n" + cfg + "ASTRA done\n")

    def test_capture(self):
        device = Reply(("startup text\n" + self.adc).encode())
        self.assertEqual(collect(device, "d1"), self.adc)
        self.assertEqual(device.command, b"astra d1\n")
        self.assertEqual(read(StringIO(self.adc))[1]["1"][0].turns, -512)

    def test_reject_invalid(self):
        for record in (self.adc[:-12], self.adc.replace("qdbm=8", "qdbm=48"),
                       self.adc.replace("8192 8192", "8192 512"),
                       self.adc.replace("d 1 2 0", "d 1 2 1")):
            with self.assertRaises(ValueError):
                read(StringIO(record))

    def test_channel_and_wrap(self):
        for test in ("survey", "drift", "repeat"):
            self.assertTrue(all(op[1] in "16" for op in plan(test)))
        self.assertAlmostEqual(spread([179.5, -179.5]), 0.5)


if __name__ == "__main__":
    unittest.main()
