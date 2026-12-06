# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""phy_hooks.py read kinds (MMIO, TICK, BITS) on a fake CPU: no unicorn needed."""
import struct
import sys
import unittest
from pathlib import Path

import syspath_guard

with syspath_guard.rv32_capacity():
    import phy_hooks

# rv32-capacity stays on sys.path only while this module's own tests run (syspath_guard.py).
setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

ARENA = 0x400000
REG = 0x60035000


class FakeCpu:
    def __init__(self):
        self.mem = {}

    def mem_write(self, address, data):
        for i, b in enumerate(data):
            self.mem[address + i] = b

    def mem_read(self, address, size):
        return bytes(self.mem.get(address + i, 0) for i in range(size))

    def word(self, address):
        return struct.unpack("<I", self.mem_read(address, 4))[0]


def armed(entries):
    cpu = FakeCpu()
    for address, data in phy_hooks.writes(ARENA, entries, []):
        cpu.mem_write(address, data)
    return cpu


def reads(cpu, address, n):
    out = []
    for _ in range(n):
        phy_hooks.mmio_read(cpu, ARENA, address, 4)
        out.append(cpu.word(address & ~3))
    return out


class ReadKinds(unittest.TestCase):
    def test_no_magic_is_a_no_op(self):
        cpu = FakeCpu()
        cpu.mem_write(REG, struct.pack("<I", 0x1234))
        self.assertEqual(reads(cpu, REG, 3), [0x1234] * 3)
        self.assertFalse(phy_hooks.has_read_entry(cpu, ARENA, REG))

    def test_mmio_last_value_repeats(self):
        cpu = armed([(phy_hooks.MMIO, REG, [5, 6])])
        self.assertEqual(reads(cpu, REG, 4), [5, 6, 6, 6])

    def test_tick_counts_up_and_wraps(self):
        cpu = armed([(phy_hooks.TICK, REG, phy_hooks.tick(0xfffffff0, 8))])
        self.assertEqual(reads(cpu, REG + 2, 4), [0xfffffff0, 0xfffffff8, 0, 8])
        self.assertTrue(phy_hooks.has_read_entry(cpu, ARENA, REG + 1))
        self.assertFalse(phy_hooks.has_read_entry(cpu, ARENA, REG + 4))

    def test_bits_keep_written_word_and_set_after_n(self):
        cpu = armed([(phy_hooks.BITS, REG, [2, 0x40000])])
        cpu.mem_write(REG, struct.pack("<I", 0xffffffff))
        first = reads(cpu, REG, 1)[0]
        self.assertEqual(first, 0xfffbffff)
        cpu.mem_write(REG, struct.pack("<I", 0x81))  # a store between reads sticks
        self.assertEqual(reads(cpu, REG, 3), [0x81, 0x40081, 0x40081])

    def test_busy_clears_after_n_reads_with_bit_set(self):
        cpu = armed([(phy_hooks.BUSY, REG, [3, 0x20000000]), (phy_hooks.BUSY, REG, [1, 0x40000000])])
        cpu.mem_write(REG, struct.pack("<I", 0x00000005))
        self.assertEqual(reads(cpu, REG, 2), [5, 5])  # not busy: nothing counts
        cpu.mem_write(REG, struct.pack("<I", 0x60000005))  # body starts both
        self.assertEqual(reads(cpu, REG, 4), [0x20000005, 0x20000005, 0x5, 0x5])
        cpu.mem_write(REG, struct.pack("<I", 0x20000005))  # restart: count begins again
        self.assertEqual(reads(cpu, REG, 3), [0x20000005, 0x20000005, 0x5])

    def test_runs_without_unicorn_layout(self):
        self.assertEqual(phy_hooks.runs((300, 1), (1, 0)), [300, 1, 1, 0])

    def test_other_register_untouched(self):
        cpu = armed([(phy_hooks.TICK, REG, [1, 1])])
        cpu.mem_write(REG + 4, struct.pack("<I", 9))
        self.assertEqual(reads(cpu, REG + 4, 2), [9, 9])


if __name__ == "__main__":
    unittest.main()
