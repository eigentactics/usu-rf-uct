# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Positive control for the review-23 pp_wdev_funcs slot walk (evidence/c3-snowball-07/strength/wdevslots/tools/scan3x.py).

The C3 libpp no-c3-caller dispositions for lmacReachLongLimit/ShortLimit rest on that walk finding every
ROM reader of slots 272/276. A reader can address a slot either as `lw rX,SLOT(base)` or through a base
adjusted first (`addi base,base,K` then `lw rX,SLOT-K(base)`). This test runs the walk on a synthetic
listing (no retail code) with one reader of each form and checks that both resolve to the right slot."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCAN3X = Path(__file__).resolve().parent.parent / "evidence/c3-snowball-07/strength/wdevslots/tools/scan3x.py"

# 0x3fce0 << 12 - 1704 is pp_wdev_funcs (the walk's TGT): the table pointer the ROM loads.
LISTING = """\
40100000 <synthetic_reader>:
40100000:\taddi\tsp,sp,-16
40100002:\tlui\ts1,0x3fce0
40100006:\tlw\ta5,-1704(s1)
4010000a:\taddi\ta5,a5,256
4010000e:\tlw\ta5,20(a5)
40100012:\tjalr\ta5
40100014:\tlw\ta4,-1704(s1)
40100018:\tlw\ta4,272(a4)
4010001c:\tjalr\ta4
40100020:\tret
"""
STARTS = "synthetic_reader\t40100006\tlw\tENTRY:s1\tTABLE\n" "synthetic_reader\t40100014\tlw\tENTRY:s1\tTABLE\n"


class Scan3xPositiveControl(unittest.TestCase):
    def test_adjusted_and_plain_slot_reads_resolve(self):
        with tempfile.TemporaryDirectory() as tmp:
            listing, starts = Path(tmp, "synthetic.dis"), Path(tmp, "starts.tsv")
            listing.write_text(LISTING)
            starts.write_text(STARTS)
            run = subprocess.run([sys.executable, "-B", str(SCAN3X), str(listing)], capture_output=True, text=True,
                                 env=dict(os.environ, STARTS=str(starts)), check=True)
        rows = [line.split("\t") for line in run.stdout.splitlines()]
        uses = {(r[1], r[2]) for r in rows if len(r) >= 3}
        self.assertIn(("0x4010000a", "DERIVE"), {(r[1], r[2].split()[0]) for r in rows if len(r) >= 3})
        self.assertIn(("0x4010000e", "USE lw slot=276"), uses)  # 256 + 20: the adjusted-base form
        self.assertIn(("0x40100018", "USE lw slot=272"), uses)  # the plain form


if __name__ == "__main__":
    unittest.main()
