# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Varied-fill second pass for the RV32 verifiers (verifier-audit-01 class F).

The generic fixtures fill memory with period 4: ENV_BUF data words are `00 01 00 00`
repeated and the six pointer-argument buffers (arena + 0x2800 + 0x180 * i) hold
`(j + c) & 3`. A field offset that is wrong by a multiple of 4 then reads the same value in
every generic case (mutant F1; the real bug C1-2 in r_lld_llcp_rx_ind_handler_hack).

The second pass re-runs every case with those fills replaced, after all fixture memory is
written and just before emulation starts:
  - ENV_BUF word k equal to `00 01 00 00` becomes ENV_WORDS[k & 7] (neighbouring words differ);
  - a pointer-argument buffer that holds exactly `(j + c) & 3` becomes `(j - j // 4 + c) & 3`
    (same four byte values; byte j and byte j + 4 always differ), or the map-safe 4..6 fallback
    described below when the preferred form would resemble a mapped callback address.

No fill value may decode to a mapped address, at any alignment. The audit prototype varied
byte 2 of the ENV word, which made aligned words 0x100xx, inside the per-image CODE mapping
(blemesh-mbt-triage-01); and an unaligned pointer inside ENV_BUF (bt_rf_coex_cfg_p =
0x425aff for r_lld_conn_dynamic_pti_process_hack) reads a word that straddles two fill words.
The preferred byte values are at most 3, so a 4-byte window lands below 0x04000000; the CODE
window (0x10000..) is reached only when a window's top byte is 0 and its third byte is 1 or 2.
Both preferred fills therefore keep the rule "a 0 byte only follows a 0 or a 3". (The main
pass's own `00 01 00 00` breaks it: its window at offset 3 is 0x00010000.) BLE-mesh and flash
also map callback stubs at 0x30000; when a preferred argument-buffer fill would decode there,
the helper tries a 4..6-byte fallback whose pure windows are above all verifier maps. At run
time every 4-byte window, at every alignment, that overlaps a changed byte is checked against
the machine's live memory map (cpu.mem_regions()): a window of fill bytes only may not be
mapped; a window that mixes fill bytes with neighbouring memory (a pointer next to a buffer)
may not land in a region the main pass's window did not. Otherwise the case is skipped, never
compared.

The pass only compares; it never counts for branch coverage or exemptions. A case where the
fill changes nothing is identical to the main pass and is not re-run.
"""

ENV_LO, ENV_HI = 0x425000, 0x428000
ENV_WORD = b"\x00\x01\x00\x00"
# (byte 0, byte 1, 0, 0); byte 1 in {0, 3}, and byte 0 in {0, 3} where byte 1 is 0.
ENV_WORDS = tuple(bytes([a, b, 0, 0]) for a, b in
                  ((0, 3), (1, 3), (0, 0), (3, 0), (2, 3), (3, 3), (1, 3), (3, 0)))
ARG_BUFFERS = tuple(0x400000 + 0x2800 + 0x180 * i for i in range(6))
ARG_BYTES = 0x160


class Unchanged(Exception):
    """The varied fill changed no byte of this case: the run would repeat the main pass."""


class Skip(Exception):
    """The varied fill cannot be applied to this case safely (reason in the message)."""


def env_word(k):
    return ENV_WORDS[k & 7]


def arg_fill(c, fallback=False):
    """A non-periodic argument-buffer fill.

    The preferred form preserves the original 0..3 byte alphabet.  Some
    verifiers also map callback stubs at 0x30000; a preferred-form window can
    then decode into that mapping.  The fallback keeps every byte at least 4, so
    every pure-fill 32-bit window is above the verifier maps.  ``apply`` still
    checks all windows, including those that straddle neighbouring memory,
    before selecting either form.
    """
    if fallback:
        return bytes(4 + ((j + j // 4 + c) % 3) for j in range(ARG_BYTES))
    return bytes(((j - j // 4 + c) & 3) for j in range(ARG_BYTES))


def _periodic(c):
    return bytes(((j + c) & 3) for j in range(ARG_BYTES))


def _covered(regions, lo, hi):
    """True if [lo, hi) lies entirely inside mapped regions."""
    a = lo
    while a < hi:
        for begin, end, _ in regions:
            if begin <= a <= end:
                a = end + 1
                break
        else:
            return False
    return True


def region(regions, value):
    """The mapped region (begin, end) holding address `value`, or None."""
    for begin, end, _ in regions:
        if begin <= value <= end:
            return begin, end
    return None


def bad_windows(regions, old, new, fill):
    """Little-endian 4-byte windows of `new`, at every alignment, that the varied fill makes
    decode to a mapped address. `fill[i]` is true for bytes the fill owns (replaced words).
    A window made only of fill bytes may not be mapped at all. A window that mixes fill bytes
    with other memory (a pointer next to the buffer) may not land in a region that the same
    window of `old` (the main pass) did not land in."""
    bad = set()
    seen = {}
    for s in range(len(new) - 3):
        if not any(fill[s:s + 4]) or new[s:s + 4] == old[s:s + 4]:
            continue
        value = int.from_bytes(new[s:s + 4], "little")
        pure = all(fill[s:s + 4])
        key = (value, pure, None if pure else int.from_bytes(old[s:s + 4], "little"))
        if key in seen:
            continue
        hit = region(regions, value)
        seen[key] = hit is not None and (pure or hit != region(regions, key[2]))
        if seen[key]:
            bad.add(value)
    return sorted(bad)


def _bad_for_write(cpu, regions, address, old, new, fill):
    """Mapped pointer-like windows in one proposed write, including its edges."""
    end = address + len(new)
    before = bytes(cpu.mem_read(address - 3, 3)) if _covered(regions, address - 3, address) else b""
    after = bytes(cpu.mem_read(end, 3)) if _covered(regions, end, end + 3) else b""
    return bad_windows(regions, before + old + after, before + new + after,
                       [False] * len(before) + fill + [False] * len(after))


def apply(cpu):
    """Rewrite the period-4 fills in place. Raises Unchanged or Skip."""
    regions = list(cpu.mem_regions())
    writes = []
    if _covered(regions, ENV_LO, ENV_HI):
        old = bytes(cpu.mem_read(ENV_LO, ENV_HI - ENV_LO))
        data = bytearray(old)
        for k in range(0, len(data), 4):
            if data[k:k + 4] == ENV_WORD:
                data[k:k + 4] = env_word(k // 4)
        if data != old:
            fill = [old[k & ~3:(k & ~3) + 4] == ENV_WORD for k in range(len(old))]
            writes.append((ENV_LO, old, bytes(data), fill))
    for base in ARG_BUFFERS:
        if not _covered(regions, base, base + ARG_BYTES):
            continue
        buf = bytes(cpu.mem_read(base, ARG_BYTES))
        if buf == _periodic(buf[0]):
            fill = [True] * ARG_BYTES
            preferred = arg_fill(buf[0])
            if _bad_for_write(cpu, regions, base, buf, preferred, fill):
                preferred = arg_fill(buf[0], fallback=True)
            writes.append((base, buf, preferred, fill))
    if not writes:
        raise Unchanged()
    bad = set()
    for address, old, new, fill in writes:
        bad.update(_bad_for_write(cpu, regions, address, old, new, fill))
    if bad:
        raise Skip(f"altfill window(s) {[hex(w) for w in sorted(bad)[:4]]} decode to mapped addresses")
    for address, _, new, _ in writes:
        cpu.mem_write(address, new)


def arm(cpu):
    """Apply the varied fill once, at the next emu_start (after the run wrote the case)."""
    try:
        del cpu.emu_start  # a wrapper left by a run that stopped before emu_start
    except AttributeError:
        pass
    start = cpu.emu_start

    def emu_start(*args, **kwargs):
        cpu.emu_start = start
        apply(cpu)
        return start(*args, **kwargs)
    cpu.emu_start = emu_start
