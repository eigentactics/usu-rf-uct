# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""verify.py's realization hooks on a real Unicorn run (review 47 R-H: the glue M1, M6 and M16 reached).

Run by tools/test_label_realize.py at tier 2 (needs unicorn and pyelftools). Each scenario runs a few
instructions with verify.Machine's own hook methods bound to a stand-in holding a label_realize.Session, and
prints the Session's realized reasons as JSON:
- stub: the body calls a stub; a fixture hook added first delivers a0 = 0x55 (as a ret_by_cb script or a
  feed does: review 45 R4) while the stub's RET slot holds 0; the body then branches on a0. The realization
  must see the delivered 0x55 (hooks run in the order they were added);
- stub_dead: the same, but the body overwrites a0 before using it: nothing realized;
- global_word / global_byte / global_miss: a load overlapping a 2-byte field (value 3, out of set {0}) from
  below with a word, inside it with a byte, or just past it; then a branch on the result. The mem-read hook
  must see the loading instruction's PC.
"""
import importlib.util
import json
import sys
import types
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RV32 = ROOT / "oracle/rv32"
sys.path.insert(0, str(RV32))
spec = importlib.util.spec_from_file_location("rv32_verify", RV32 / "verify.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)
import label_realize as LR  # noqa: E402
from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32, UC_HOOK_CODE, UC_HOOK_MEM_READ  # noqa: E402
from unicorn import riscv_const as rv  # noqa: E402

BODY, STUB, ARENA = 0x10000, 0x20000, V.shared.ARENA
A0, A5, RA = 10, 15, 1


def enc_i(op, f3, rd, rs1, imm):
    return ((imm & 0xFFF) << 20 | rs1 << 15 | f3 << 12 | rd << 7 | op).to_bytes(4, "little")


def enc_beq(rs1, rs2, off):
    return ((off >> 12 & 1) << 31 | (off >> 5 & 0x3F) << 25 | rs2 << 20 | rs1 << 15 | (off >> 1 & 0xF) << 8
            | (off >> 11 & 1) << 7 | 0x63).to_bytes(4, "little")


def enc_jal(rd, off):
    return ((off >> 20 & 1) << 31 | (off >> 1 & 0x3FF) << 21 | (off >> 11 & 1) << 20 | (off >> 12 & 0xFF) << 12
            | rd << 7 | 0x6F).to_bytes(4, "little")


NOP = enc_i(0x13, 0, 0, 0, 0)


def machine(program, conds):
    mu = Uc(UC_ARCH_RISCV, UC_MODE_RISCV32)
    mu.mem_map(BODY, 0x1000)
    mu.mem_map(STUB, 0x1000)
    mu.mem_map(ARENA, 0x200000)
    mu.mem_map(V.shared.STACK, 0x4000)
    code = b"".join(program) + NOP * 2
    mu.mem_write(BODY, code)
    mu.mem_write(STUB, (0x8082).to_bytes(2, "little") + b"\0\0")         # c.jr ra
    body = (BODY, BODY + len(program) * 4)
    fake = types.SimpleNamespace(_session=LR.Session(conds, (V.shared.STACK, V.shared.STACK + 0x4000), set(), body,
                                                     None, (10,)))
    begin, end = LR.step_range(body[0], body[1] - body[0])            # as verify.py installs it
    mu.hook_add(UC_HOOK_CODE, partial(V.Machine._cond_step, fake), begin=begin, end=end)
    return mu, fake, body


def stub_case(dead):
    cond = {"kind": "stub", "cb": "esp_mesh_ap_list_clear", "real": [0]}
    prog = [enc_jal(RA, STUB - BODY)]
    if dead:
        prog.append(enc_i(0x13, 0, A0, 0, 0))                              # li a0, 0
    prog += [enc_beq(A0, 0, 8), NOP]
    mu, fake, body = machine(prog, [cond])
    mu.hook_add(UC_HOOK_CODE, lambda u, a, s, d: u.reg_write(rv.UC_RISCV_REG_A0, 0x55), begin=STUB, end=STUB)
    mu.hook_add(UC_HOOK_CODE, partial(V.Machine._cond_stub, fake, cond["cb"]), begin=STUB, end=STUB)
    mu.emu_start(BODY, body[1])
    return fake._session.finish()[0]


def global_case(insn, base):
    cond = {"kind": "global", "name": "g", "off": 0, "at": 0x100, "width": 2, "values": [0]}
    mu, fake, body = machine([insn, enc_beq(A5, 0, 8), NOP], [cond])
    mu.mem_write(ARENA + 0x100, bytes([3, 0]))
    mu.reg_write(rv.UC_RISCV_REG_A0, ARENA + base)
    mu.hook_add(UC_HOOK_MEM_READ, partial(V.Machine._cond_read, fake), begin=ARENA, end=ARENA + 0x200000 - 1)
    mu.emu_start(BODY, body[1])
    return fake._session.finish()[0]


def late_use_case():
    """review 49 U16: a delivered stub result used only at the end of a longer body realizes (the step hook
    covers every instruction of the body)."""
    cond = {"kind": "stub", "cb": "esp_mesh_ap_list_clear", "real": [0]}
    prog = [enc_jal(RA, STUB - BODY), enc_i(0x13, 0, 8, A0, 0)] + [NOP] * 12 + [enc_beq(8, 0, 8), NOP]
    mu, fake, body = machine(prog, [cond])
    mu.hook_add(UC_HOOK_CODE, lambda u, a, s, d: u.reg_write(rv.UC_RISCV_REG_A0, 0x55), begin=STUB, end=STUB)
    mu.hook_add(UC_HOOK_CODE, partial(V.Machine._cond_stub, fake, cond["cb"]), begin=STUB, end=STUB)
    mu.emu_start(BODY, body[1])
    return fake._session.finish()[0]


print(json.dumps({
    "late_use": late_use_case(),
    "stub": stub_case(False),
    "stub_dead": stub_case(True),
    "global_word": global_case(enc_i(0x03, 2, A5, A0, 0), 0xFE),          # lw a5, 0(a0): bytes 0xfe..0x101
    "global_byte": global_case(enc_i(0x03, 4, A5, A0, 1), 0x100),         # lbu a5, 1(a0): byte 0x101
    "global_miss": global_case(enc_i(0x03, 5, A5, A0, 0), 0x102),         # lhu a5, 0(a0): past the field
}))
