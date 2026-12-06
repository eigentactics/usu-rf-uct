# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Bounded Arm M33 execution with observable memory and calls."""

from collections import defaultdict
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
STUB_OFFSET = 0x400
STACK = RAM + PAGE
STACK_FRAME = 128
ARGUMENT_REGISTERS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
SAVED = (*range(UC_ARM_REG_R4, UC_ARM_REG_R11 + 1), UC_ARM_REG_SP)


@dataclass(frozen=True)
class Observation:
    result: int | None
    saved: tuple
    accesses: tuple
    memory: bytes
    calls: tuple


def execute(code, ram, arguments, fill, mmio=(), call_results=(), callbacks=(), call_outputs=(), *,
            calls=(), observe_result=True, instruction_budget=64, relocated_data=False):
    if len(code) >= RETURN - CODE or len(ram) != PAGE or len(arguments) > len(ARGUMENT_REGISTERS):
        raise ValueError("leaf fixture exceeds the engine's mapped code, RAM, or argument limits")
    stubs = {STUB_OFFSET + index * 2: call for index, call in enumerate(calls)}
    if stubs and (min(stubs) < len(code) or max(stubs) >= RETURN - CODE):
        raise ValueError("call stubs overlap the body or return address")
    results = dict(call_results)
    if results.keys() - {call.symbol for call in calls}:
        raise ValueError("fixture specifies a return value for an unknown callee")
    call_counts = defaultdict(int)
    outputs = dict(call_outputs)
    if outputs.keys() - {call.symbol for call in calls if call.stack_output is not None}:
        raise ValueError("fixture specifies output bytes for an unknown callee or a callee without stack output")
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.ctl_set_cpu_model(ARM_M33_MODEL)
    uc.mem_map(CODE, PAGE, UC_PROT_READ | UC_PROT_EXEC)
    uc.mem_map(RAM, PAGE, UC_PROT_READ | UC_PROT_WRITE)
    uc.mem_write(CODE, code)
    uc.mem_write(RAM, ram)
    indirect_targets = {call.symbol: (CODE + offset) | 1 for offset, call in stubs.items() if call.indirect}
    for address, name in callbacks:
        if not RAM <= address <= RAM + PAGE - 4 or address % 4:
            raise ValueError("callback pointer lies outside the aligned fixture RAM")
        uc.mem_write(address, indirect_targets[name].to_bytes(4, "little"))
    mmio_registers = {register.address: register for register in mmio}
    if len(mmio_registers) != len(mmio):
        raise ValueError("duplicate MMIO fixture address")
    mmio_pages = {register.address & -PAGE for register in mmio}
    for page in sorted(mmio_pages):
        uc.mem_map(page, PAGE, UC_PROT_READ | UC_PROT_WRITE)
    for register in mmio:
        if register.width not in (1, 2, 4) or register.address % register.width:
            raise ValueError("unsupported MMIO fixture alignment or width")
        uc.mem_write(register.address, register.value.to_bytes(register.width, "little"))
    stack = RAM + PAGE - 16
    if stubs:
        uc.mem_write(CODE + STUB_OFFSET, bytes.fromhex("7047") * len(stubs))  # bx lr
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
    accesses, called, visited = [], [], []

    def memory(core, access, address, size, value, _):
        write = access == UC_MEM_WRITE
        if (address & -PAGE) in mmio_pages:
            register = mmio_registers.get(address)
            if register is None or size != register.width or not (register.writable if write else register.readable):
                raise ValueError(f"unexpected MMIO access at {address:#x} (width {size})")
        if (mmio or stubs or relocated_data) and not write and CODE <= address and address + size <= CODE + len(code):
            # Internal literal and jump-table reads can differ between the two bodies.
            return
        if stubs and address < STACK + PAGE and STACK < address + size:
            if not (stack - STACK_FRAME <= address and address + size <= stack):
                raise ValueError("access outside the fixture's private stack frame")
            return
        if not write:
            value = int.from_bytes(core.mem_read(address, size), "little")
        accesses.append((write, address, size, value & ((1 << (size * 8)) - 1)))

    def instruction(core, address, size, _user):
        offset = address - CODE
        visited.append(offset)
        if offset in stubs:
            call = stubs[offset]
            sp = core.reg_read(UC_ARM_REG_SP)
            if sp % 8 or not stack - STACK_FRAME <= sp <= stack:
                raise ValueError("callee reached with an invalid stack pointer")
            values = [core.reg_read(reg) for reg in ARGUMENT_REGISTERS[:len(call.arguments)]]
            stack_words = max(0, len(call.arguments) - len(ARGUMENT_REGISTERS))
            if stack_words:
                if sp + stack_words * 4 > stack:
                    raise ValueError("callee arguments lie outside the private stack")
                values.extend(int.from_bytes(core.mem_read(sp + index * 4, 4), "little")
                              for index in range(stack_words))
            if call.stack_output is not None:
                index, size = call.stack_output
                pointer = values[index]
                if not sp + stack_words * 4 <= pointer <= stack - size or pointer % 4:
                    raise ValueError("callee output lies outside its aligned private stack frame")
                output = outputs.get(call.symbol, bytes(size))
                if len(output) != size:
                    raise ValueError("fixture output has the wrong size")
                core.mem_write(pointer, output)
                values[index] = "stack output"
            called.append((len(accesses), call.symbol, tuple(value for argument, value in zip(call.arguments, values)
                                                            if argument is not None)))
            for index, reg in enumerate((*ARGUMENT_REGISTERS, UC_ARM_REG_R12)):
                if index not in call.preserves:
                    core.reg_write(reg, fill * 0x01010101 ^ reg)
            if call.symbol in results:
                result = results[call.symbol]
                if isinstance(result, tuple):
                    index = call_counts[call.symbol]
                    if index >= len(result):
                        raise ValueError(f"unexpected additional call to {call.symbol}")
                    result = result[index]
                    call_counts[call.symbol] += 1
                core.reg_write(UC_ARM_REG_R0, result)
            core.reg_write(UC_ARM_REG_APSR, (~fill & 0xf) << 28)
        elif stubs and not 0 <= offset < offset + size <= len(code):
            raise ValueError("execution escaped the body and the call stub")

    uc.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, memory)
    uc.hook_add(UC_HOOK_CODE, instruction)
    uc.emu_start(CODE | 1, RETURN, count=instruction_budget)
    if uc.reg_read(UC_ARM_REG_PC) != RETURN:
        raise ValueError("leaf did not return within its instruction budget")
    result = uc.reg_read(UC_ARM_REG_R0) if observe_result else None
    return (Observation(result, tuple(uc.reg_read(r) for r in SAVED),
                        tuple(accesses), bytes(uc.mem_read(RAM, PAGE)), tuple(called)), visited)
