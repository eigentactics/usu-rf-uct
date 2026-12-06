# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_co_util_unpack (co_utils.o, libbtdm_app.a, wave55).

(dst, src, &dst_len, src_len, format): unpacks a little- or big-endian byte stream
into an aligned structure following a format string ('<' or '>' prefix; B, G, n
byte arrays, n's count from the last byte; H, N halfwords, N's count from the last
halfword; D 24-bit and L 32-bit words; decimal repeat counts). Model: format strings,
source bytes, the destination (filled with 0xee) and its length word at R = 0x427000.
The repeat count is read by r_modules_funcs_p[5] (r_co_util_read_array_size, the
shared rate_helpers body): CALLBACK_EFFECTS models it exactly as that body does
(parse decimal digits at *cursor, advance the cursor, return the value).
Observation: R..R+0x200 compared (destination, its length).
Domain: format strings the controller's HCI tables use (letters above, counts 1..32)
plus one unknown letter (status 3), copies that overrun the source (1) or the
destination (2), and dst/src NULL (length-only pass)."""
from struct import pack

from btdm_app_fixtures import case_memory

R = 0x427000
FMT, SRC, DST, LEN = R, R + 0x40, R + 0x100, R + 0x1f0
EXTRA_COMPARE = ((R, 0x200),)


def _array_size(machine, cpu, rv, n, regs):
    cursor = regs[0]
    p = int.from_bytes(cpu.mem_read(cursor, 4), "little")
    size = (cpu.mem_read(p, 1)[0] - 48) & 0xffff
    p += 1
    while True:
        c = cpu.mem_read(p, 1)[0]
        if ((c - 48) & 0xff) > 9:
            break
        p += 1
        size = (size * 10 + c - 48) & 0xffff
    cpu.mem_write(cursor, pack("<I", p))
    cpu.reg_write(rv.UC_RISCV_REG_A0, size)


CALLBACK_EFFECTS = {"mod_slot_20": _array_size}


def _case(base, fmt, src=bytes(range(0x11, 0x51)), src_len=None, dst_len=0x60, nulls=False):
    args, mem = base[0]
    overlay = [(R, bytes(0x200)), (FMT, fmt.encode() + b"\0"), (SRC, src),
               (DST, bytes([0xee]) * 0x80), (LEN, pack("<H", dst_len))]
    s_len = len(src) if src_len is None else src_len
    return ((0 if nulls else DST), (0 if nulls else SRC), LEN, s_len, FMT), case_memory(mem, overlay)


SCENARIOS = [
    dict(fmt="<BHL"), dict(fmt=">BHL"), dict(fmt="BHDL"), dict(fmt=">HD"),
    dict(fmt="<G"), dict(fmt=">3G"), dict(fmt="6B"), dict(fmt="12BH"), dict(fmt="2H3L"),
    dict(fmt="nB", src=bytes([3, 7, 8, 9]) + bytes(8)),            # count from the last byte
    dict(fmt="NH", src=bytes([2, 0, 1, 2, 3, 4]) + bytes(8)),      # count from the last halfword
    dict(fmt="BBHH", src=bytes(3)),                                # source overrun -> 1
    dict(fmt="L", src=bytes(2)), dict(fmt="D", src=bytes(1)), dict(fmt="4B", src=bytes(2)),
    dict(fmt="8B", dst_len=4),                                     # destination overrun -> 2
    dict(fmt="H", dst_len=1), dict(fmt="BL", dst_len=6), dict(fmt="BD", dst_len=5),
    dict(fmt="BX"),                                                # unknown letter -> 3
    dict(fmt="<BHL", nulls=True),                                  # length only
    dict(fmt="3H", src_len=4),                                     # src_len short of the walk
    dict(fmt="", src=bytes(4)), dict(fmt=">", src=bytes(4)),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
