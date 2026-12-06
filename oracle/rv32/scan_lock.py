# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shared scan-lock observable effects and their pinned ABI slots."""
from hashlib import sha256
from itertools import product
from struct import pack

CALLBACKS = ("fixture_lock", "fixture_unlock", "wifi_log")
CALLBACK_BASE = 0x2F000
# A stub is a fixed-width RET. Pointers below address its true linked location.
STUBS = "\n".join(f".global {name}\n.type {name}, @function\n{name}:\n.word 0x00008067"
                  for name in CALLBACKS)


def fixtures(name, arena, case):
    for scan, value, changed in product((arena + 0x1800, arena + 0x2800),
                                        (0, 1, 0x3C12, 0x80000000, 0xFFFFFFFF), (0, 1)):
        table = arena + 0x1400
        args = (value,) if name == "scan_set_scan_id" else ()
        yield case(args, [(arena + 0x824, pack("<I", scan)),
                          (arena + 0x840, pack("<III", table, arena + 0x1500, changed)),
                          (table + 84, pack("<II", CALLBACK_BASE, CALLBACK_BASE + 4)),
                          (scan + 276, pack("<I", value ^ 0x81029103))])


def observe(machine, name, arena, arena_bytes, cpu, reg_a0):
    if name == "wifi_log":
        values = [cpu.reg_read(reg_a0 + i) for i in range(5)]
        text = bytes(cpu.mem_read(values[3], 15))
        machine.band_calls.append((name, values[:3], text.hex(), values[4]))
        return
    state = bytes(cpu.mem_read(arena, arena_bytes))
    machine.band_calls.append((name, cpu.reg_read(reg_a0), sha256(state).hexdigest()))
    if name == "fixture_unlock" and int.from_bytes(state[0x848:0x84c], "little"):
        scan = int.from_bytes(state[0x824:0x828], "little")
        # This dependency changes the ID during release. It separates a saved
        # pre-release value from the value passed to the later logger.
        cpu.mem_write(scan + 276, pack("<I", 0x71AE0243))
