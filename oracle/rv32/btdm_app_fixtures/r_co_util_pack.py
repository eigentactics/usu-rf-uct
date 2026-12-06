# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_co_util_pack (co_utils.o, libbtdm_app.a, wave55; arity-crossarchive-01 btdm lead).

(out, in, &out_len, in_len, format), the packing mirror of r_co_util_unpack: walks a format
string ('<'/'>' prefix; B, G, n byte arrays, H, N halfwords, D 24-bit and L 32-bit words;
decimal repeat counts) over an aligned source structure of in_len bytes and writes the packed
stream to out, storing its length at *out_len (sh s0,0(a5) at +0x2b0, a5 = the a2 spilled at
+0x1c). The format is a4 (spilled at +0x1e, lbu 0(a5) at +0x52: retail's '<' test), so a4 and
a2 are pointers: the generic cases' six-buffer rule passes buffers there, but a buffer address
as in_len (a3, added to in as the source end at +0x24), which never bounded the walk.
The repeat count comes from r_modules_funcs_p[5] (lw a5,20(a5) at +0xa8,
r_co_util_read_array_size), modelled exactly as r_co_util_unpack's fixture does.
Model: format, source (an aligned structure), destination (0xee) and length word at
R = 0x427000. Observation: R..R+0x200 compared.
Domain: the HCI format letters with counts 1..32, sources long enough and short (in_len
inside a field), out NULL (length-only pass), an unknown letter."""
from struct import pack

from btdm_app_fixtures import case_memory
from btdm_app_fixtures.r_co_util_unpack import _array_size

R = 0x427000
FMT, SRC, DST, LEN = R, R + 0x40, R + 0x100, R + 0x1f0
EXTRA_COMPARE = ((R, 0x200),)
CALLBACK_EFFECTS = {"mod_slot_20": _array_size}


def _case(base, fmt, src=bytes(range(0x11, 0x51)), src_len=None, out_null=False):
    args, mem = base[0]
    overlay = [(R, bytes(0x200)), (FMT, fmt.encode() + b"\0"), (SRC, src),
               (DST, bytes([0xee]) * 0x80), (LEN, pack("<H", 0x5a5a))]
    s_len = len(src) if src_len is None else src_len
    return ((0 if out_null else DST), SRC, LEN, s_len, FMT), case_memory(mem, overlay)


SCENARIOS = [
    dict(fmt="<BHL"), dict(fmt=">BHL"), dict(fmt="BHDL"), dict(fmt=">HD"),
    dict(fmt="<G"), dict(fmt=">3G"), dict(fmt="6B"), dict(fmt="12BH"), dict(fmt="2H3L"),
    dict(fmt="nB", src=bytes([3, 7, 8, 9]) + bytes(8)),
    dict(fmt="NH", src=bytes([2, 0, 1, 2, 3, 4]) + bytes(8)),
    dict(fmt="BBHH", src=bytes(3)), dict(fmt="L", src=bytes(2)), dict(fmt="D", src=bytes(1)),
    dict(fmt="4B", src=bytes(2)), dict(fmt="BX"), dict(fmt="<BHL", out_null=True),
    dict(fmt="3H", src_len=4), dict(fmt="", src=bytes(4)), dict(fmt=">", src=bytes(4)),
    dict(fmt="B2L", src_len=6), dict(fmt="H", src_len=0),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
