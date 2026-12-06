# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""esp_mesh_push_to_nwk_queue records the queued message for NWK_MSG_TARGETS only.

mesh_wifi_event_cb and mesh_parent_select_done produce a 184-byte network-task message on
their stack and hand its address to esp_mesh_push_to_nwk_queue. The stub recorded only
the address class ("SP"), so no field of the message was compared
(libmesh-unreached-01). For the two bodies in wave51_callbacks.NWK_MSG_TARGETS the call
now also records the message bytes; every other body records the call as before.
Needs uv (unicorn), as the callbacks module does.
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
    def reg_write(self, r, v):
        self.regs[r] = v

class M:
    def __init__(self, name):
        self.name = name
        self.band_calls = []

msg = struct.pack("<I", 13) + bytes(range(180))
for name, recorded in (("mesh_wifi_event_cb", True), ("mesh_parent_select_done", True),
                       ("mesh_nwk_process_scan_done", False)):
    cpu = Cpu()
    cpu.mem_write(SP + 40, msg)
    cpu.regs = {rv.UC_RISCV_REG_A0: SP + 40, rv.UC_RISCV_REG_A1: 0}
    m = M(name)
    W._observe(m, "esp_mesh_push_to_nwk_queue", ARENA, cpu, None)
    call = m.band_calls[-1]
    assert call[:2] == ("esp_mesh_push_to_nwk_queue", "SP"), call
    if recorded:
        assert call[-1] == msg.hex(), call
    else:
        assert all(not isinstance(v, str) or len(v) < 368 for v in call), call
print("ok")
'''


@unittest.skipUnless(shutil.which("uv"), "needs uv (unicorn)")
class NwkMessageRecord(unittest.TestCase):
    def test_message_bytes_recorded_for_targets_only(self):
        out = subprocess.run([*UV, SCRIPT, str(ROOT / "oracle/rv32")],
                             capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(out.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
