# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""targets.w49_received_header_cases keeps every field it writes inside what its writers store.

On a synthetic base (fill pattern in the table, both a0 values) this checks that each
received-table case gives four cases and that
- the header fields agree with one set of received bytes b40..b44 (sc_recv_completed
  0x262..0x2d6): 7-bit and 1-bit halves in range, +0xaf4 == (+0xa3a >> 1) & 3 in {1, 2},
  +0xa3d and +0xa38 recomputed for the band word;
- every data word of the argument's 312 entries is a length sc_data_frame accepts and keeps the
  base word's bits 0..5 (all sc_decode_data reads); every count is 101 or one of its halvings;
- the "lost" case differs from the band-2 case only in the eight counts of group
  (+0xa3d + 4) // 5 + 2, now 0; the "wrong" case only in bit 0 of that group's first data word;
- nothing outside the argument's entries and the header fields changes.
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV = ROOT / "oracle/rv32"

CHECK = r"""
import sys
sys.path.insert(0, sys.argv[1])
import targets as T
import wave49_callbacks as w

ARENA = 0x3fc80000
TAB = 0x1000
COUNTS = {0, 1, 3, 6, 12, 25, 50, 101}
HEADER = {0xa38, 0xa3a, 0xa3b, 0xa3c, 0xa3d, 0xa3f, 0xa40, 0xa41, 0xa42, 0xaf4}
size = 0x2400                        # table (0x1000..0x1af6) and the LAYOUT globals
base = []
for a0 in (0, 1):
    m = bytearray((k * 37 + 11) & 0xff for k in range(size))
    g = w.LAYOUT["g_config_data"][1]
    m[g:g + 4] = (ARENA + TAB).to_bytes(4, "little")
    m[w.LAYOUT["g_change_ap"][1]] = 0
    for k in range(312 * 2):            # some unreceived slots, as base fills have
        if k % 5 == 0:
            m[TAB + 42 + 4 * k] = 0
    base.append(((a0, 0, 0, 0), T.CaseMemory(bytes(m))))
rt = list(T.w49_received_table_cases("sc_get_ssid_passwd", base, ARENA))
got = list(T.w49_received_header_cases("sc_get_ssid_passwd", base, ARENA))
assert len(rt) == 2 and len(got) == 4 * len(rt), (len(rt), len(got))
for r, (rargs, rmem) in enumerate(rt):
    rmem = bytes(rmem)
    a0 = rargs[0]
    first = TAB + 40 + 1248 * a0
    entries = range(first, first + 1248)
    four = [bytes(m) for a, m in got[4 * r:4 * r + 4]]
    assert all(a == rargs for a, m in got[4 * r:4 * r + 4])
    for band, m in zip((1, 2, 2, 2), four):
        t = lambda o: m[TAB + o]
        for o in (0xa3b, 0xa3f, 0xa41):
            assert t(o) < 0x80
        for o in (0xa3c, 0xa40, 0xa42):
            assert t(o) < 2
        assert t(0xaf4) == band == (t(0xa3a) >> 1) & 3
        assert t(0xa3a) & 0xf9 == rmem[TAB + 0xa3a] & 0xf9
        assert t(0xa3d) == (t(0xa3b) + t(0xa41) + 16) & 0xf0
        assert t(0xa38) == (t(0xa3f) + t(0xa3b) + t(0xa41) + (16 if band == 2 else 0)) & 0xff
        for k in range(len(m)):
            if k in entries or k - TAB in HEADER:
                continue
            assert m[k] == rmem[k], hex(k)
    for m in four[:2]:
        for e in range(first, first + 1248, 4):
            d = int.from_bytes(m[e:e + 2], "little")
            assert (d >> 6) & 1 and (d >> 6) < 16, (hex(e), d)          # sc_data_frame accepts
            assert d & 0x3f == rmem[e] & 0x3f
            assert m[e + 2] in COUNTS and (m[e + 2] == 0) == (rmem[e + 2] == 0)
            assert m[e + 3] == rmem[e + 3]
    full, lost, wrong = four[1:]
    n = (full[TAB + 0xa3d] + 4) // 5 + 2
    group = [first + 4 * k for k in range(8 * n - 7, 8 * n + 1)]
    dl = [k for k in range(len(full)) if full[k] != lost[k]]
    assert set(dl) <= {e + 2 for e in group} and all(lost[e + 2] == 0 for e in group), dl
    dw = [k for k in range(len(full)) if full[k] != wrong[k]]
    assert dw == [group[0]] and full[group[0]] ^ wrong[group[0]] == 1, dw
print("ok", len(got))
"""


@unittest.skipUnless(shutil.which("uv"), "needs uv")
class ReceivedHeaderCases(unittest.TestCase):
    def test_fields_stay_in_their_writers_ranges(self):
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-c", CHECK, str(RV)], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        self.assertIn("ok 8", p.stdout)


_needs.apply(globals())
