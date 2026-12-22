# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Opt-in per-call hooks for the wave43/wave44 libphy fixtures.

The libphy stubs return one constant per callback (RET_MAP) and the PHY register
windows hold one fill per case, so a body that reads the same callee or register
twice and compares the two results (a hardware poll that ends, a measurement that
changes between iterations, an out-parameter written by a ROM helper) sees the
same value every time.  A case opts in by writing HOOK_MAGIC at arena + HOOK_OFFSET,
followed by up to HOOK_SLOTS entries.  Without the magic word nothing changes, so
every existing case keeps its stream.

Entry kinds (each entry: kind, key, spec, next position, count, values[HOOK_VALUES]):

  RET   key = callback index: the callback returns values[pos] (the last repeats)
        instead of its RET_MAP slot; its call record is unchanged.
  OUT   key = callback index, spec = arg | width << 8 | offset << 16: on each call
        the callback stores values[pos] (`width` bytes, little-endian) at
        (argument `arg`) + offset, when that pointer is in fixture RAM; this models a
        ROM/PHY helper that fills its caller's out-parameter.
  ABS   key = callback index: the callback returns |a0| (a0 as signed 32-bit), what
        g_phyFuns slot 256 computes in ROM (wave43_callbacks and wave44_callbacks now apply
        the same model to every target); values are unused (give [0]).
  SNAP  key = callback index, spec = arg | length << 8 | offset << 16: on each call
        the `length` bytes at (argument `arg`) + offset, as they are when the call is
        made, are added to the call log as ("snap", callback, arg, bytes), when that
        range is in fixture RAM; this observes an array the body builds on its stack
        and hands to a ROM/PHY helper (a DCO pattern, a gain table) that the plain call
        record shows only as "SP".  It adds observations and changes no value.
  FILL  key = callback index, spec = arg | length << 8 | offset << 16: on each call
        the callback stores `length` bytes (at most 4 * HOOK_VALUES; values read as a
        little-endian byte string) at (argument `arg`) + offset, when that range is in
        fixture RAM; this models a helper that fills a whole buffer, such as a flash
        read into the caller's stack array.  Give the values with fill_values().
  MMIO  key = register address (word aligned): each 32-bit read of that register
        returns values[pos], the last value repeating, as a status bit that changes
        while a body polls it.  The read hook is installed only for targets whose
        phy_hook_cases module sets MMIO = True (verify.py), so only they pay for it.
  TICK  key = register address (word aligned): the n-th 32-bit read (n = 0, 1, ...)
        of that register returns values[0] + n * values[1] (mod 2**32), a free-running
        timer that a body polls for elapsed time (librftest's 0x60035000 MAC timer):
        a last-value-repeating MMIO entry would never let such a poll end.  Same
        opt-in as MMIO (wave43/wave44 and wave52).
  BITS  key = register address (word aligned), values = [N, mask]: a status bit that
        hardware sets after N polls.  Reads 0..N-1 return the register's current
        word (what was last written, so read-modify-write sequences keep their
        meaning) with `mask` clear; read N and later return it with `mask` set.
        Same opt-in as MMIO.  In wave52 an address with any MMIO/TICK/BITS entry is
        left alone by the family's generic read sequence (verify.wave52_mmio_read).
  BUSY  key = register address (word aligned), values = [N, mask]: a busy bit that the
        body sets by writing it and hardware clears when the operation ends.  Each read
        that finds `mask` set counts and a read that finds it clear resets the count, so
        N counts the reads since the body armed it; the N-th returns the word with `mask`
        cleared (stored, so later reads see it clear until the body sets it again).  Several BUSY entries may share a register (one per bit,
        each with its own N).  Same opt-in as MMIO.
  RUNS  key = callback index, values = [n0, v0, n1, v1, ...]: the callback returns v0 for
        its first n0 calls, then v1 for n1 calls, and so on; the last value repeats.  A
        run-length RET for sequences longer than HOOK_VALUES, such as a stop command that
        stays clear for a few hundred polls.

Values must stay inside what the hardware or the callee really returns; each case
that uses a hook says why in its comment (phy_hook_cases/).
"""
import struct

HOOK_OFFSET = 0x3400
HOOK_MAGIC = 0x51455350  # "PSEQ"
HOOK_SLOTS = 8
HOOK_VALUES = 16
ENTRY = 20 + 4 * HOOK_VALUES
RET, OUT, MMIO, ABS, SNAP, FILL, TICK, BITS, BUSY, RUNS = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
READ_KINDS = (MMIO, TICK, BITS, BUSY)


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def writes(arena, entries, callbacks):
    """Arena writes for `entries`: (kind, key, values) or (kind, key, values, spec).
    `key` is a callback name for RET/OUT/SNAP/FILL/ABS/RUNS and an address for MMIO/TICK/BITS/BUSY."""
    assert len(entries) <= HOOK_SLOTS
    blob = bytearray(struct.pack("<I", HOOK_MAGIC))
    for e in entries:
        kind, key, values = e[0], e[1], list(e[2])
        spec = e[3] if len(e) > 3 else 0
        assert 1 <= len(values) <= HOOK_VALUES, e
        index = key if kind in READ_KINDS else callbacks.index(key)
        values += [values[-1]] * (HOOK_VALUES - len(values))
        blob += struct.pack(f"<IIIII{HOOK_VALUES}I", kind, index, spec, 0, len(e[2]),
                            *[v & 0xffffffff for v in values])
    blob += bytes(ENTRY * (HOOK_SLOTS - len(entries)))
    return [(arena + HOOK_OFFSET, bytes(blob))]


def snap_spec(arg, length, offset=0):
    assert 1 <= length <= 255 and 0 <= arg < 8
    return arg | (length << 8) | (offset << 16)


def fill_values(data):
    """FILL values for the byte string `data` (padded to whole words)."""
    data = bytes(data) + bytes(-len(data) % 4)
    assert len(data) <= 4 * HOOK_VALUES
    return list(struct.unpack(f"<{len(data) // 4}I", data))


def out_spec(arg, width, offset=0):
    assert width in (1, 2, 4) and 0 <= arg < 8
    return arg | (width << 8) | (offset << 16)


def _entries(cpu, arena, kind, key):
    base = arena + HOOK_OFFSET
    if _u32(cpu, base) != HOOK_MAGIC:
        return
    for slot in range(HOOK_SLOTS):
        entry = base + 4 + slot * ENTRY
        if _u32(cpu, entry) == kind and _u32(cpu, entry + 4) == key:
            yield entry


def _next(cpu, entry):
    pos, count = _u32(cpu, entry + 12), _u32(cpu, entry + 16)
    if not 0 < count <= HOOK_VALUES:
        return None
    cpu.mem_write(entry + 12, struct.pack("<I", pos + 1))
    return _u32(cpu, entry + 20 + 4 * min(pos, count - 1))


def snapshots(cpu, arena, callbacks, callback, regs):
    """SNAP records for one call, read before the callback's handler runs (so a stub
    that fills the buffer does not hide what the body passed); `regs` are a0..a7."""
    if callback not in callbacks or _u32(cpu, arena + HOOK_OFFSET) != HOOK_MAGIC:
        return []
    out = []
    for entry in _entries(cpu, arena, SNAP, callbacks.index(callback)):
        spec = _u32(cpu, entry + 8)
        arg, length, offset = spec & 0xff, (spec >> 8) & 0xff, spec >> 16
        ptr = (regs[arg] + offset) & 0xffffffff
        if length and 0x400000 <= ptr <= 0x900000 - length:
            out.append(("snap", callback, arg, bytes(cpu.mem_read(ptr, length))))
    return out


def after_callback(cpu, arena, callbacks, callback, regs):
    """Apply OUT and RET entries for one call; `regs` are a0..a7 at the call."""
    if callback not in callbacks or _u32(cpu, arena + HOOK_OFFSET) != HOOK_MAGIC:
        return
    index = callbacks.index(callback)
    for entry in _entries(cpu, arena, OUT, index):
        spec = _u32(cpu, entry + 8)
        arg, width, offset = spec & 0xff, (spec >> 8) & 0xff, spec >> 16
        value = _next(cpu, entry)
        ptr = (regs[arg] + offset) & 0xffffffff
        if value is not None and 0x400000 <= ptr <= 0x900000 - width:
            cpu.mem_write(ptr, (value & ((1 << (8 * width)) - 1)).to_bytes(width, "little"))
    for entry in _entries(cpu, arena, FILL, index):
        spec = _u32(cpu, entry + 8)
        arg, length, offset = spec & 0xff, (spec >> 8) & 0xff, spec >> 16
        ptr = (regs[arg] + offset) & 0xffffffff
        if 0 < length <= 4 * HOOK_VALUES and 0x400000 <= ptr <= 0x900000 - length:
            cpu.mem_write(ptr, bytes(cpu.mem_read(entry + 20, length)))
    for entry in _entries(cpu, arena, ABS, index):
        from unicorn import riscv_const as rv
        a0 = regs[0] & 0xffffffff
        cpu.reg_write(rv.UC_RISCV_REG_A0, (0x100000000 - a0 if a0 & 0x80000000 else a0) & 0xffffffff)
        break
    for entry in _entries(cpu, arena, RET, index):
        value = _next(cpu, entry)
        if value is not None:
            from unicorn import riscv_const as rv
            cpu.reg_write(rv.UC_RISCV_REG_A0, value)
        break
    for entry in _entries(cpu, arena, RUNS, index):
        pos, count = _u32(cpu, entry + 12), _u32(cpu, entry + 16)
        if not 0 < count <= HOOK_VALUES or count % 2:
            break
        cpu.mem_write(entry + 12, struct.pack("<I", pos + 1))
        value, seen = None, 0
        for k in range(0, count, 2):
            value = _u32(cpu, entry + 24 + 4 * k)
            seen += _u32(cpu, entry + 20 + 4 * k)
            if pos < seen:
                break
        from unicorn import riscv_const as rv
        cpu.reg_write(rv.UC_RISCV_REG_A0, value)
        break


def runs(*pairs):
    """RUNS values from (count, value) pairs."""
    out = []
    for n, v in pairs:
        out += [n, v]
    return out


def tick(start, step):
    """TICK values: a timer read as start, start + step, start + 2 * step, ..."""
    return [start & 0xffffffff, step & 0xffffffff]


def mmio_read(cpu, arena, address, size):
    """Read hook: the next value of an MMIO or TICK entry for this register, if any."""
    word = address & ~3
    for entry in _entries(cpu, arena, MMIO, word):
        value = _next(cpu, entry)
        if value is not None:
            cpu.mem_write(word, struct.pack("<I", value))
        return
    for entry in _entries(cpu, arena, TICK, word):
        pos = _u32(cpu, entry + 12)
        cpu.mem_write(entry + 12, struct.pack("<I", pos + 1))
        value = (_u32(cpu, entry + 20) + pos * _u32(cpu, entry + 24)) & 0xffffffff
        cpu.mem_write(word, struct.pack("<I", value))
        return
    for entry in _entries(cpu, arena, BITS, word):
        pos = _u32(cpu, entry + 12)
        cpu.mem_write(entry + 12, struct.pack("<I", pos + 1))
        n, mask = _u32(cpu, entry + 20), _u32(cpu, entry + 24)
        current = _u32(cpu, word)
        cpu.mem_write(word, struct.pack("<I", (current | mask) if pos >= n else (current & ~mask)))
        return
    current = None
    for entry in _entries(cpu, arena, BUSY, word):
        if current is None:
            current = _u32(cpu, word)
        n, mask = _u32(cpu, entry + 20), _u32(cpu, entry + 24)
        pos = 0
        if current & mask:
            pos = _u32(cpu, entry + 12) + 1
            if pos >= n:
                current &= ~mask
                pos = 0
        cpu.mem_write(entry + 12, struct.pack("<I", pos))
    if current is not None:
        cpu.mem_write(word, struct.pack("<I", current & 0xffffffff))


def has_read_entry(cpu, arena, address):
    """Whether a case's hooks give the register at `address` an MMIO/TICK/BITS entry."""
    word = address & ~3
    return any(True for kind in READ_KINDS for _ in _entries(cpu, arena, kind, word))
