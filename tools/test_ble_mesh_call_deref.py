# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify_ble_mesh.CALL_DEREF: the opt-in call-time dereference of pointer arguments.

wave60_callbacks.observe() appends, for an opted-in (body, callee), the len bytes each listed
argument register points to. These checks drive observe() with a fake CPU:
- a machine without call_deref records exactly what it did before;
- an opted-in callee records its argument registers (the case's call_args count, else the
  entry's n) and then the bytes (None for NULL, "<unmapped ...>" for an unreadable pointer);
- the bytes are read before any call_writes output the stub fills;
- every CALL_DEREF entry is well-formed (callee names a wave60 callback, 0 < n <= 8, 0 <= p < 8,
  len > 0).
"""
import queue as _stdlib_queue
import sys
import unittest
from pathlib import Path

# rv32-capacity has its own queue.py: left on sys.path it shadows the stdlib queue for every
# later test in the run (the gate failure of fe2c46dc, fixed the same way in f8ef062c). Import
# what this test needs with it on the path, then restore sys.path and the stdlib queue.
_saved_path = list(sys.path)
sys.path.insert(0, str(Path(__file__).resolve().parent / "rv32-capacity"))
try:
    import wave60_callbacks as w60
    import verify_ble_mesh as vbm
    from unicorn import riscv_const as rv
except ImportError:  # unicorn missing
    w60 = vbm = None
finally:
    sys.path[:] = _saved_path
    sys.modules["queue"] = _stdlib_queue


class FakeCpu:
    def __init__(self, regs, mem):
        self.regs = dict(regs)
        self.mem = dict(mem)  # address -> bytes

    def reg_read(self, r):
        return self.regs.get(r, 0)

    def reg_write(self, r, v):
        self.regs[r] = v

    def mem_read(self, addr, n):
        for base, raw in self.mem.items():
            if base <= addr and addr + n <= base + len(raw):
                return bytearray(raw[addr - base:addr - base + n])
        raise ValueError(f"unmapped {addr:#x}")

    def mem_write(self, addr, raw):
        for base, old in self.mem.items():
            if base <= addr and addr + len(raw) <= base + len(old):
                self.mem[base] = old[:addr - base] + bytes(raw) + old[addr - base + len(raw):]
                return
        raise ValueError(f"unmapped {addr:#x}")


class Machine:
    def __init__(self, **kw):
        self.band_calls = []
        self.__dict__.update(kw)


SP = 0x802f00
ARENA_RET = w60.RET_SLOT if w60 else 0


@unittest.skipIf(w60 is None, "needs unicorn")
class CallDeref(unittest.TestCase):
    def cpu(self, a0=SP, a1=0, a2=0x123456):
        return FakeCpu({rv.UC_RISCV_REG_A0: a0, rv.UC_RISCV_REG_A1: a1, rv.UC_RISCV_REG_A2: a2},
                       {SP: bytes(range(0x40)), ARENA_RET & ~0xfff: bytes(0x1000)})

    def test_not_opted_in_is_unchanged(self):
        m = Machine(call_args={"send_dep_node_update": 2})
        w60.observe(m, "send_dep_node_update", 0x400000, self.cpu(a0=0x400100, a1=SP), rv)
        self.assertEqual(m.band_calls, [("send_dep_node_update", 0x400100, "SP")])
        m = Machine(call_deref={})
        w60.observe(m, "add_discovery_table_entry", 0x400000, self.cpu(), rv)
        self.assertEqual(m.band_calls, [("add_discovery_table_entry", "SP")])

    def test_opted_in_records_bytes(self):
        m = Machine(call_deref={"add_forwarding_table_entry": (2, ((1, 3), (2, 3), (0, 4)))},
                    call_args={"add_forwarding_table_entry": 4})
        w60.observe(m, "add_forwarding_table_entry", 0x400000, self.cpu(a0=SP + 4, a1=0), rv)
        self.assertEqual(m.band_calls, [("add_forwarding_table_entry", "SP", 0, 0x123456, 0,
                                         None, "<unmapped 0x123456>", "04050607")])

    def test_entry_count_without_case_args(self):
        m = Machine(call_deref={"prb_client_recv": (4, ((2, 2),))})
        w60.observe(m, "prb_client_recv", 0x400000, self.cpu(a0=0x400100, a1=0x400200, a2=SP + 2), rv)
        self.assertEqual(m.band_calls, [("prb_client_recv", 0x400100, 0x400200, "SP", 0, "0203")])

    def test_read_before_call_writes(self):
        m = Machine(call_deref={"send_dep_node_update": (1, ((0, 2),))},
                    call_writes={"send_dep_node_update": [[0, "aaaa"]]})
        cpu = self.cpu()
        w60.observe(m, "send_dep_node_update", 0x400000, cpu, rv)
        self.assertEqual(m.band_calls[-1], ("send_dep_node_update", "SP", "0001"))
        self.assertEqual(bytes(cpu.mem_read(SP, 2)), b"\xaa\xaa")

    def test_table_is_well_formed(self):
        self.assertTrue(vbm.CALL_DEREF)
        for body, callees in vbm.CALL_DEREF.items():
            for callee, specs in callees.items():
                self.assertIn(callee, w60.CALLBACKS, (body, callee))
                n_regs, specs = specs
                self.assertTrue(0 < n_regs <= 8 and specs, (body, callee))
                for p, n in specs:
                    self.assertTrue(0 <= p < 8 and n > 0, (body, callee, p, n))


if __name__ == "__main__":
    unittest.main()
