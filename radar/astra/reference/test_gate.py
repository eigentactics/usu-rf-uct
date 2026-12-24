# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Small synthetic replies for the two-board timing and power checks."""
import unittest

from gate import Stop, review


class GateTest(unittest.TestCase):
    def setUp(self):
        cfg = "REF cfg role={} ch=1 side=0 qdbm=40 gain=159 fft=1"
        sent = "REF sent id=1 rc=0 result=1 rate=0 elapsed=1700"
        loop = ("REF loopback calls=2 tone=537329696 at=60200 hold=4400 entire=5000 "
                "off=1 sample=2500 i=25 q=-86 ok=1")
        self.source = [cfg.format("s"), sent, loop, "REF done"]
        self.witness = [cfg.format("w"), "REF ready", "REF stats own=1 bins=500 errors=0",
                        "REF match delay=900 gain=79 fft=0 len=91 rate=0 rssi=-80",
                        "REF prior n=60 lo=8 med=10 hi=12", "REF frame n=35 lo=75 med=90 hi=95",
                        "REF gated own=0 bins=770 errors=0 locked=1",
                        "REF before n=116 lo=8 med=10 hi=12",
                        "REF early n=60 lo=35 med=40 hi=50",
                        "REF middle n=60 lo=35 med=40 hi=50",
                        "REF late n=60 lo=35 med=40 hi=50",
                        "REF after n=116 lo=8 med=10 hi=12", "REF done"]

    def test_contrast(self):
        self.assertIn("-3.01 dB", review(self.source, self.witness, False))

    def test_level_or_timing_change(self):
        for value in (10, 100):
            self.witness[10] = f"REF late n=60 lo=8 med={value} hi=110"
            with self.assertRaises(Stop):
                review(self.source, self.witness, False)

    def test_fail_closed(self):
        for old, new in (("ok=1", "ok=0"), ("qdbm=40", "qdbm=41"),
                         ("result=1", "result=2"), ("hold=4400", ""), ("off=1", "off=0")):
            with self.assertRaises(Stop):
                review([s.replace(old, new) for s in self.source], self.witness, False)
        for old, new in (("gain=79", "gain=78"), ("locked=1", "locked=0"),
                         ("errors=0", "errors=1"), ("n=116", "n=5"), ("REF done", "")):
            with self.assertRaises(Stop):
                review(self.source, [s.replace(old, new) for s in self.witness], False)

    def test_marker(self):
        self.source[2] = self.source[1].replace("id=1", "id=2")
        self.witness[6] = self.witness[6].replace("own=0", "own=1")
        self.witness[7:7] = ["REF marker offset=700"] + self.witness[3:6]
        self.assertIn("passed", review(self.source, self.witness, True))
        self.witness[7] = "REF marker offset=1700"
        with self.assertRaises(Stop):
            review(self.source, self.witness, True)
