# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""mesh_set_root_candidate_ie arguments and the router-BSSID feed (libmesh-callee-args-01).

The wave50/wave51 stubs record each callee's argument registers. These tests check that
  - mesh_set_root_candidate_ie records a0..a3 in wave51, as its retail body reads them
    (wave50 already did);
  - dead registers of esp_mesh_push_to_nwk_queue and mesh_malloc/mesh_free stay unrecorded
    under the LIVE_ARGS rule, and other callees keep their records;
  - the router-BSSID feed (wave51_callbacks ROUTER_FEED_*) is read once from the case's
    initial arena for mesh_parent_select_done only, copies the snapshot's 6 bytes to a0 and
    returns 0, returns 258 for a NULL buffer, and ignores a mid-run rewrite of the region;
  - no snapshot, another body or no magic means no feed.
They need uv (unicorn), as the callbacks modules do.
"""
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SDK = Path(os.environ.get("IDF_PATH", Path.home() / "esp/esp-idf")) / \
    "components/esp_wifi/lib/esp32c3/libmesh.a"
UV = ["uv", "run", "-q", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4", "python3", "-B", "-c"]

SCRIPT = r'''
import sys
sys.path.insert(0, sys.argv[1])
import wave50_callbacks as W50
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

def call(fam, m, cpu, cb, *regs):
    cpu.regs = {rv.UC_RISCV_REG_A0 + i: r for i, r in enumerate(regs)}
    fam.observe(m, cb, ARENA, cpu, rv)
    return m.band_calls[-1], cpu.regs.get(rv.UC_RISCV_REG_A0)

regs = (0x123, 0xffffffb0, 128, 1, 5)
for fam, body in ((W, "mesh_parent_select_done"), (W50, "esp_mesh_send_rtable_ack")):
    cpu = Cpu()
    m = M(body)
    rec, _ = call(fam, m, cpu, "mesh_set_root_candidate_ie", *regs)
    assert rec == ("mesh_set_root_candidate_ie", 0x123, 0xffffffb0, 128, 1), rec
    rec, _ = call(fam, m, cpu, "esp_mesh_push_to_nwk_queue", 0x123, 7, 9)
    assert rec == ("esp_mesh_push_to_nwk_queue", 0x123), rec
    rec, _ = call(fam, m, cpu, "mesh_malloc", 64, 0x456, 1234, 9)
    assert rec == ("mesh_malloc", 64), rec
    rec, _ = call(fam, m, cpu, "mesh_free", 0x123, 0x456, 1651, 9)
    assert rec == ("mesh_free", 0x123), rec
    # Unchanged callees: an ARITY entry, and a LIVE_ARGS entry.
    rec, _ = call(fam, m, cpu, "esp_mesh_free_mbox", 0x123, 0x456)
    assert rec == ("esp_mesh_free_mbox", 0x123), rec
# The a1..a3 expansion is opt-in by real caller body. A fabricated wave51 call elsewhere
# retains the old a0-only observation.
cpu = Cpu(); m = M("esp_mesh_send_rtable_ack")
rec, _ = call(W, m, cpu, "mesh_set_root_candidate_ie", *regs)
assert rec == ("mesh_set_root_candidate_ie", 0x123), rec
assert W.ROOT_CANDIDATE_ARGS_TARGETS == {
    "esp_mesh_clear_parent.part.0", "esp_mesh_parent_select", "mesh_check_rc_expire",
    "mesh_nwk_manual_networking", "mesh_nwk_process_rootless", "mesh_nwk_process_vote_done",
    "mesh_nwk_task_main", "mesh_parent_select_done", "mesh_process_root_candidate",
    "mesh_vote_root_candidate",
}
# Router-BSSID feed: snapshot once; rewriting the region mid-run changes nothing.
cpu = Cpu()
off = W.ROUTER_FEED_OFF
bssid = bytes([0x24, 0x0a, 0xc4, 0, 0, 3])
cpu.mem[off:off + 10] = W.ROUTER_FEED_MAGIC.to_bytes(4, "little") + bssid
m = M("mesh_parent_select_done")
m.router_feed = W.router_feed_snapshot(cpu.mem)
assert m.router_feed == bssid
cpu.mem[off:off + 10] = bytes(10)
rec, ret = call(W, m, cpu, "esp_mesh_get_router_bssid", SP + 16)
assert rec == ("esp_mesh_get_router_bssid", "SP") and ret == 0, (rec, ret)
assert cpu.mem_read(SP + 16, 6) == bssid
rec, ret = call(W, m, cpu, "esp_mesh_get_router_bssid", 0)
assert ret == 258, ret

# No snapshot, another body, or no magic: the generic stub (its RET slot, buffer untouched).
bare = M("mesh_parent_select_done")
assert not W.router_feed_handles("esp_mesh_get_router_bssid", bare)
other = M("esp_mesh_is_same_router"); other.router_feed = bssid
assert not W.router_feed_handles("esp_mesh_get_router_bssid", other)
assert not W.router_feed_handles("esp_mesh_set_router_bssid", m)
assert W.router_feed_snapshot(bytes(0x4000)) is None
print("ok")
'''

RETAIL_CALLERS = r'''
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
sys.path.insert(0, sys.argv[2])
import retail_arity as ra
import wave51_callbacks as W

target = "mesh_set_root_candidate_ie"
funcs = ra.load(Path(sys.argv[3]))
# The pinned archive uses CALL/CALL_PLT relocations for all 24 sites. Derive the caller set
# directly from those relocations, and independently make the existing call-site helper walk
# the same functions so aliases/tail-call decoding cannot silently change the answer.
sites = [(f.name, ins.off) for f in funcs for ins in f.insns
         for kind, symbol in ins.relocs if kind in ("CALL", "CALL_PLT") and symbol == target]
reloc_callers = {name for name, _ in sites}
helper_callers = {f.name for f in funcs if ra.call_sites(f, f.text_labels, {target})}
assert len(sites) == 24, sites
assert helper_callers == reloc_callers, (helper_callers, reloc_callers)
assert reloc_callers == W.ROOT_CANDIDATE_ARGS_TARGETS, \
    (reloc_callers, W.ROOT_CANDIDATE_ARGS_TARGETS)
print("24 sites in 10 callers")
'''


def _retail_tools():
    return SDK.is_file() and all(shutil.which(f"riscv32-esp-elf-{tool}")
                                 for tool in ("objdump", "ar", "readelf"))


@unittest.skipUnless(shutil.which("uv"), "needs uv (unicorn)")
class CalleeArgs(unittest.TestCase):
    def test_records_and_router_feed(self):
        out = subprocess.run([*UV, SCRIPT, str(ROOT / "oracle/rv32")],
                             capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(out.stdout.strip(), "ok")

    @unittest.skipUnless(_retail_tools(), "needs the pinned ESP-IDF libmesh.a and RISC-V tools")
    def test_root_candidate_targets_match_retail_relocations(self):
        out = subprocess.run([*UV, RETAIL_CALLERS, str(ROOT / "tools"),
                              str(ROOT / "oracle/rv32"), str(SDK)],
                             capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(out.stdout.strip(), "24 sites in 10 callers")


if __name__ == "__main__":
    unittest.main()
