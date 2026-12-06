# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Bounded Arm M33 execution of independent Thumb leaf functions."""

from dataclasses import dataclass

from unicorn import (Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_MEM_WRITE, UC_MODE_MCLASS,
                     UC_MODE_THUMB, UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE)
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_R4,
                               UC_ARM_REG_R11, UC_ARM_REG_R12)

ARM_M33_MODEL = 11  # Arm M33 CPU model ID in Unicorn 2.1.4.
CODE = 0x10000
RETURN = CODE + 0x800
RAM = 0x20000000
PAGE = 4096
SAVED = (*range(UC_ARM_REG_R4, UC_ARM_REG_R11 + 1), UC_ARM_REG_SP)
SCRATCH = (UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12)


@dataclass(frozen=True)
class Observation:
    result: int
    saved: tuple
    accesses: tuple
    memory: bytes


def execute(code, ram, arguments, fill):
    if len(code) >= RETURN - CODE or len(ram) != PAGE or len(arguments) != 2:
        raise ValueError("leaf fixture exceeds the engine's mapped code, RAM, or argument limits")
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.ctl_set_cpu_model(ARM_M33_MODEL)
    uc.mem_map(CODE, PAGE, UC_PROT_READ | UC_PROT_EXEC)
    uc.mem_map(RAM, PAGE, UC_PROT_READ | UC_PROT_WRITE)
    uc.mem_write(CODE, code)
    uc.mem_write(RAM, ram)
    stack = RAM + PAGE - 16
    for register in (*SAVED[:-1], *SCRATCH):
        uc.reg_write(register, fill * 0x01010101 ^ register)
    uc.reg_write(UC_ARM_REG_SP, stack)
    uc.reg_write(UC_ARM_REG_R0, arguments[0])
    uc.reg_write(UC_ARM_REG_R1, arguments[1])
    uc.reg_write(UC_ARM_REG_LR, RETURN | 1)
    accesses, visited = [], []

    def memory(core, access, address, size, value, _):
        write = access == UC_MEM_WRITE
        if not write:
            value = int.from_bytes(core.mem_read(address, size), "little")
        accesses.append((write, address, size, value & ((1 << (size * 8)) - 1)))

    def instruction(_core, address, _size, _user):
        visited.append(address - CODE)

    uc.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, memory)
    uc.hook_add(UC_HOOK_CODE, instruction)
    uc.emu_start(CODE | 1, RETURN, count=64)
    if uc.reg_read(UC_ARM_REG_PC) != RETURN:
        raise ValueError("leaf did not return within its instruction budget")
    return (Observation(uc.reg_read(UC_ARM_REG_R0), tuple(uc.reg_read(r) for r in SAVED),
                        tuple(accesses), bytes(uc.mem_read(RAM, PAGE))), visited)
