# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The libmesh scan-result feed (wave51_callbacks SCAN_FEED_*) serves the case's initial table.

verify.py's Machine.run snapshots the feed (magic, count, entries) from the case's starting
arena once, for retail and candidate alike, and the stubs answer only from that copy. These
tests drive the getter stubs with a stand-in CPU and check that
  - writing the feed region in the arena mid-run (as a body or a mutant could: it lies inside
    the compared arena) changes neither the info length, the record, the IE, nor the end of
    the table;
  - a machine with no snapshot (seqdiff drives the CPU without Machine.run) gets no feed;
  - a case without the magic gets no snapshot.
They need uv (unicorn), as the callbacks module does.
"""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UV = ["uv", "run", "-q", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4", "python3", "-B", "-c"]

SCRIPT = r'''
import struct, sys
sys.path.insert(0, sys.argv[1])
import wave51_callbacks as W

ARENA = 0x400000
SP = 0x800000

class Cpu:
    def __init__(self):
        self.mem = bytearray(0x4000)
        self.stack = bytearray(0x400)
        self.a0 = None
    def _buf(self, a):
        return (self.mem, a - ARENA) if a < SP else (self.stack, a - SP)
    def mem_read(self, a, n):
        b, o = self._buf(a)
        return bytes(b[o:o + n])
    def mem_write(self, a, d):
        b, o = self._buf(a)
        b[o:o + len(d)] = d

class M:
    name = "esp_mesh_scan_done"
    def __init__(self):
        self.band_calls = []

def entry(bssid_last, rssi, ie_id):
    e = bytearray(W.SCAN_FEED_ENTRY)
    e[0:6] = bytes([0x30, 0xae, 0xa4, 1, 0, bssid_last])
    e[6] = 4
    e[7:11] = b"mesh"
    e[39], e[41], e[43] = 6, rssi, 3
    e[44 + 8:44 + 14] = bytes([ie_id] * 6)
    return bytes(e)

cpu = Cpu()
off = W.SCAN_FEED_OFF
cpu.mem[off:off + 8] = struct.pack("<II", W.SCAN_FEED_MAGIC, 1)
cpu.mem[off + 8:off + 8 + W.SCAN_FEED_ENTRY] = entry(7, 0xc4, 0x11)
m = M()
m.scan_feed = W.scan_feed_snapshot(cpu.mem)

def call(cb, a0, a1, a2=0):
    m.band_calls.append((cb, a0))
    assert W.scan_feed_handles(cb, m), cb
    return W.scan_feed_serve(m, cb, ARENA, cpu, a0, a1, a2)

info, rec = W.SCAN_FEED_INFO[0], W.SCAN_FEED_RECORD[0]
# The body (or a mutant) rewrites the whole feed region after the case started.
cpu.mem[off:off + 8 + 3 * W.SCAN_FEED_ENTRY] = struct.pack("<II", W.SCAN_FEED_MAGIC, 3) + entry(9, 0xb0, 0x22) * 3
assert call(info, 9, SP) == 0
assert cpu.mem_read(SP, 4) == struct.pack("<I", 71), cpu.mem_read(SP, 4)
# Clearing the magic mid-run does not switch the feed off either.
cpu.mem[off:off + 4] = bytes(4)
assert call(rec, 9, SP + 0x100, SP + 0x200) == 0
r = cpu.mem_read(SP + 0x100, 92)
assert r[5] == 7 and r[44] == 0xc4 and r[39] == 6, r.hex()
assert cpu.mem_read(SP + 0x200 + 8, 6) == bytes([0x11] * 6)
# One entry in the snapshot, though the live count now says 3: the table is exhausted.
assert call(info, 9, SP) == 0xffffffff

# No snapshot (seqdiff, or a case without the magic): no feed.
bare = M()
assert not W.scan_feed_handles(info, bare)
assert W.scan_feed_snapshot(bytes(0x4000)) is None
print("ok")
'''


@unittest.skipUnless(shutil.which("uv"), "needs uv (unicorn)")
class ScanFeedSnapshot(unittest.TestCase):
    def test_feed_is_read_once_from_the_initial_arena(self):
        out = subprocess.run([*UV, SCRIPT, str(ROOT / "oracle/rv32")],
                             capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(out.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
