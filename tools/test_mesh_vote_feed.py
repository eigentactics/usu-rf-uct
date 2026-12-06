# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The libmesh vote-count feed (wave51_callbacks VOTE_FEED_*) serves the case's initial deltas.

verify.py's Machine.run snapshots the feed (magic, then u16 d_votes, d_voters for
mesh_find_root_competitor and for mesh_process_root_candidate) from the case's starting
arena once, for esp_mesh_parent_select only. These tests drive the two stubs with a
stand-in CPU and check that
  - the stubs add the snapshot's deltas to the caller's u16 counters (wrapping), as the
    retail callees' esp_mesh_compute_votes does, and return 0;
  - rewriting the feed region mid-run (it lies inside the compared arena) changes nothing;
  - a NULL voters pointer returns 0x4008 and writes nothing, and a NULL votes pointer
    skips only the votes counter (retail +0x1a / +0x12, compute_votes +0xda);
  - deltas no retail callee produces are refused;
  - no snapshot (seqdiff, other bodies, a case without the magic) means no feed.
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
from unicorn import riscv_const as rv

ARENA = 0x400000
SP = 0x800000

class Cpu:
    def __init__(self):
        self.mem = bytearray(0x4000)
        self.stack = bytearray(0x400)
        self.regs = {}
    def _buf(self, a):
        return (self.mem, a - ARENA) if a < SP else (self.stack, a - SP)
    def mem_read(self, a, n):
        b, o = self._buf(a)
        return bytes(b[o:o + n])
    def mem_write(self, a, d):
        b, o = self._buf(a)
        b[o:o + len(d)] = d
    def reg_read(self, r):
        return self.regs.get(r, 0)

class M:
    name = "esp_mesh_parent_select"

FIND, PROC = "mesh_find_root_competitor", "mesh_process_root_candidate"
cpu = Cpu()
off = W.VOTE_FEED_OFF
cpu.mem[off:off + 12] = struct.pack("<IHHHH", W.VOTE_FEED_MAGIC, 2, 5, 1, 1)
m = M()
m.vote_feed = W.vote_feed_snapshot(cpu.mem)
assert m.vote_feed == {FIND: (2, 5), PROC: (1, 1)}, m.vote_feed

def call(cb, votes, voters):
    regs = {FIND: (3, 4), PROC: (1, 2)}[cb]
    cpu.regs = {rv.UC_RISCV_REG_A0 + regs[0]: votes, rv.UC_RISCV_REG_A0 + regs[1]: voters}
    assert W.vote_feed_handles(cb, m), cb
    return W.vote_feed_serve(m, cb, cpu)

def counters():
    return struct.unpack("<HH", cpu.mem_read(SP + 248, 4))

# The caller zeroes both counters (esp_mesh_parent_select +0xe2, +0xe6); a mutant then
# rewrites the feed region: the stubs still serve the snapshot.
cpu.mem_write(SP + 248, bytes(4))
cpu.mem[off:off + 12] = struct.pack("<IHHHH", W.VOTE_FEED_MAGIC, 9, 9, 0, 0)
assert call(FIND, SP + 248, SP + 250) == 0
assert counters() == (2, 5), counters()
cpu.mem[off:off + 4] = bytes(4)
assert call(PROC, SP + 248, SP + 250) == 0
assert counters() == (3, 6), counters()
# u16 counters wrap.
cpu.mem_write(SP + 248, struct.pack("<HH", 0xffff, 0xfffe))
assert call(FIND, SP + 248, SP + 250) == 0
assert counters() == (1, 3), counters()
# NULL voters: 0x4008, nothing written. NULL votes: only voters grows.
cpu.mem_write(SP + 248, bytes(4))
assert call(FIND, SP + 248, 0) == 0x4008 and counters() == (0, 0)
assert call(PROC, SP + 248, 0) == 0x4008 and counters() == (0, 0)
assert call(FIND, 0, SP + 250) == 0 and counters() == (0, 5)

# Deltas outside the retail callees' range are refused.
for bad in ((3, 2, 0, 0), (0, 511, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 2)):
    mem = bytearray(0x4000)
    mem[off:off + 12] = struct.pack("<IHHHH", W.VOTE_FEED_MAGIC, *bad)
    try:
        W.vote_feed_snapshot(mem)
    except ValueError:
        continue
    raise AssertionError(bad)

# No snapshot, another body, or no magic: no feed.
bare = M()
assert not W.vote_feed_handles(FIND, bare)
other = M(); other.name = "mesh_nwk_task_main"; other.vote_feed = m.vote_feed
assert not W.vote_feed_handles(FIND, other)
assert not W.vote_feed_handles("esp_mesh_is_roots_found", m)
assert W.vote_feed_snapshot(bytes(0x4000)) is None
print("ok")
'''


@unittest.skipUnless(shutil.which("uv"), "needs uv (unicorn)")
class VoteFeedSnapshot(unittest.TestCase):
    def test_feed_is_read_once_from_the_initial_arena(self):
        out = subprocess.run([*UV, SCRIPT, str(ROOT / "oracle/rv32")],
                             capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(out.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
