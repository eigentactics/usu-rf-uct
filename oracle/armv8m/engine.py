# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Bounded Arm M33 execution with an optional returning call stub."""

from dataclasses import dataclass

from unicorn import (Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_MEM_WRITE, UC_MODE_MCLASS,
                     UC_MODE_THUMB, UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE)
from unicorn.arm_const import (UC_ARM_REG_APSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_R4,
                               UC_ARM_REG_R11, UC_ARM_REG_R12)

from .accessors import PAGE, RAM

ARM_M33_MODEL = 11  # Arm M33 CPU model ID in Unicorn 2.1.4.
CODE = 0x10000
RETURN = CODE + 0x800
STACK = RAM + PAGE
STACK_FRAME = 128
ARGUMENT_REGISTERS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
SAVED = (*range(UC_ARM_REG_R4, UC_ARM_REG_R11 + 1), UC_ARM_REG_SP)
SCRATCH = (UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12)


@dataclass(frozen=True)
class Observation:
    result: int
    saved: tuple
    accesses: tuple
    memory: bytes
    calls: tuple


def execute(code, ram, arguments, fill, *, stub_offset=None, stub_argument_count=3):
    if len(code) >= RETURN - CODE or len(ram) != PAGE or len(arguments) > len(ARGUMENT_REGISTERS):
        raise ValueError("leaf fixture exceeds the engine's mapped code, RAM, or argument limits")
    if stub_offset is not None and (stub_offset & 1 or not len(code) <= stub_offset <= RETURN - CODE - 2):
        raise ValueError("stub is unaligned or overlaps the body or return address")
    if not 0 <= stub_argument_count <= len(ARGUMENT_REGISTERS):
        raise ValueError("stub arguments exceed the core register limit")
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.ctl_set_cpu_model(ARM_M33_MODEL)
    uc.mem_map(CODE, PAGE, UC_PROT_READ | UC_PROT_EXEC)
    uc.mem_map(RAM, PAGE, UC_PROT_READ | UC_PROT_WRITE)
    uc.mem_write(CODE, code)
    uc.mem_write(RAM, ram)
    stack = RAM + PAGE - 16
    if stub_offset is not None:
        uc.mem_write(CODE + stub_offset, bytes.fromhex("7047"))  # bx lr
        uc.mem_map(STACK, PAGE, UC_PROT_READ | UC_PROT_WRITE)
        uc.mem_write(STACK, bytes([fill]) * PAGE)
        stack = STACK + PAGE - 16
        uc.reg_write(UC_ARM_REG_APSR, (fill & 0xf) << 28)
    for register in (*SAVED[:-1], *ARGUMENT_REGISTERS, UC_ARM_REG_R12):
        uc.reg_write(register, fill * 0x01010101 ^ register)
    uc.reg_write(UC_ARM_REG_SP, stack)
    for register, value in zip(ARGUMENT_REGISTERS, arguments):
        uc.reg_write(register, value)
    uc.reg_write(UC_ARM_REG_LR, RETURN | 1)
    accesses, calls, visited = [], [], []

    def memory(core, access, address, size, value, _):
        if stub_offset is not None and address < STACK + PAGE and STACK < address + size:
            if not (stack - STACK_FRAME <= address and address + size <= stack):
                raise ValueError("access outside the fixture's private stack frame")
            return
        write = access == UC_MEM_WRITE
        if not write:
            value = int.from_bytes(core.mem_read(address, size), "little")
        accesses.append((write, address, size, value & ((1 << (size * 8)) - 1)))

    def instruction(core, address, size, _user):
        offset = address - CODE
        visited.append(offset)
        if stub_offset is None:
            return
        if offset == stub_offset:
            sp = core.reg_read(UC_ARM_REG_SP)
            if sp % 8 or not stack - STACK_FRAME <= sp <= stack:
                raise ValueError("callee reached with an invalid stack pointer")
            registers = ARGUMENT_REGISTERS[:stub_argument_count]
            calls.append((len(accesses), tuple(core.reg_read(reg) for reg in registers)))
            for reg in (UC_ARM_REG_R0, UC_ARM_REG_R1, *SCRATCH):
                core.reg_write(reg, fill * 0x01010101 ^ reg)
            core.reg_write(UC_ARM_REG_APSR, (~fill & 0xf) << 28)
        elif not 0 <= offset < offset + size <= len(code):
            raise ValueError("execution escaped the body and the call stub")

    uc.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, memory)
    uc.hook_add(UC_HOOK_CODE, instruction)
    uc.emu_start(CODE | 1, RETURN, count=64)
    if uc.reg_read(UC_ARM_REG_PC) != RETURN:
        raise ValueError("leaf did not return within its instruction budget")
    return (Observation(uc.reg_read(UC_ARM_REG_R0), tuple(uc.reg_read(r) for r in SAVED),
                        tuple(accesses), bytes(uc.mem_read(RAM, PAGE)), tuple(calls)), visited)
