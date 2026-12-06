# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_aes_cmac_continue (aes_cmac.o, libbtdm_app.a, wave55).

(context, result): one step of the AES-CMAC state machine after an AES block result.
Context at R = 0x427000: +24 message pointer, +28 key pointer, +32 chain (16 B), +48
u16 message length, [50] number of blocks, [51] step (blocks done; 254 = final
subkey step, 255 = done). The result block, message and key at R+0x80..; subkey and
last-block scratch live on the stack.
Callee models (CALLBACK_EFFECTS), exactly the shared rate_helpers bodies:
r_modules_funcs_p[808] r_aes_xor_128(dst, a, b, n) and [800] r_aes_shift_left_128(src,
dst), so the chain and subkeys the body computes are the CMAC values; [804]
(r_aes_encrypt, asynchronous) is a stub whose call and 16-byte data block (a2) are
snapshotted, as are the XOR operands (a1, a2) and the shift input (a0).
The models apply to the hand cases only (marked in ret_by_cb); generic cases keep the
plain stubs. Observation: R..R+0x100 compared (context, chain).
Domain: messages of 0..64 bytes, blocks 0..4, every step value, results with the top
bit set and clear (subkey carry)."""
from struct import pack

from btdm_app_fixtures import case_memory

R = 0x427000
CTX, RES, MSG, KEY = R, R + 0x80, R + 0x90, R + 0xe0
EXTRA_COMPARE = ((R, 0x100),)
CALLBACK_MEMORY = {"mod_slot_804": ((2, 16),), "mod_slot_808": ((1, 16), (2, 16)), "mod_slot_800": 16}


def _hand(machine):
    # The models run only for this module's hand cases: the generic cases hand the
    # stubs arbitrary pointers, and keep the plain stub behaviour they always had.
    return "w55_cmac" in (getattr(machine, "ret_by_cb", None) or {})


def _xor(machine, cpu, rv, n, regs):
    if not _hand(machine):
        return
    dst, a, b, count = regs[0], regs[1], regs[2], regs[3]
    off = (count - 1) & 0xff
    while off < 0x80:
        cpu.mem_write(dst + off, bytes([cpu.mem_read(a + off, 1)[0] ^ cpu.mem_read(b + off, 1)[0]]))
        off = (off - 1) & 0xffffffff
    cpu.reg_write(rv.UC_RISCV_REG_A0, dst)


def _shift(machine, cpu, rv, n, regs):
    if not _hand(machine):
        return
    src = bytes(cpu.mem_read(regs[0], 16))
    out = bytearray(16)
    for i in range(15, 0, -1):
        out[i] = ((src[i] << 1) | (src[i - 1] >> 7)) & 0xff
    out[0] = (src[0] << 1) & 0xff
    cpu.mem_write(regs[1], bytes(out))
    cpu.reg_write(rv.UC_RISCV_REG_A0, regs[0])


CALLBACK_EFFECTS = {"mod_slot_808": _xor, "mod_slot_800": _shift}


def _case(base, step=0, blocks=2, length=32, top=False):
    args, mem = base[0]
    ctx = bytearray(64)
    ctx[24:32] = pack("<II", MSG, KEY)
    ctx[32:48] = bytes(range(0x40, 0x50))
    ctx[48:50] = pack("<H", length)
    ctx[50], ctx[51] = blocks, step
    res = bytearray(range(0x10, 0x20))
    if top:
        res[15] |= 0x80
    overlay = [(R, bytes(0x100)), (CTX, bytes(ctx)), (RES, bytes(res)),
               (MSG, bytes((7 * i + 1) & 0xff for i in range(0x50))), (KEY, bytes(range(0xa0, 0xb0)))]
    return (CTX, RES), case_memory(mem, overlay, {"w55_cmac": 1})


SCENARIOS = [
    dict(step=0, blocks=2), dict(step=1, blocks=2),   # message blocks
    dict(step=2, blocks=2),                           # all blocks: subkey step
    dict(step=0, blocks=0, length=0),                 # empty message: subkey step
    dict(step=254, blocks=2, length=32),              # final, complete last block
    dict(step=254, blocks=2, length=32, top=True),    # ... subkey carry
    dict(step=254, blocks=2, length=21),              # final, padded last block
    dict(step=254, blocks=2, length=21, top=True),
    dict(step=254, blocks=0, length=0),               # empty message, padded
    dict(step=254, blocks=1, length=16, top=True),
    dict(step=254, blocks=4, length=63),
    dict(step=255),                                   # done -> 1
    dict(step=253, blocks=0),                         # last value below 254
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
