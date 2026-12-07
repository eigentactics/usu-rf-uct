# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Bounded Arm M33 execution with observable memory and calls."""

from collections import defaultdict
from dataclasses import dataclass
import struct

from unicorn import (Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_MEM_WRITE, UC_MODE_MCLASS,
                     UC_MODE_THUMB, UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE)
from unicorn.arm_const import (UC_ARM_REG_APSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_XPSR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_R4,
                               UC_ARM_REG_R11, UC_ARM_REG_R12)

from .spec import PAGE, RAM

ARM_M33_MODEL = 11  # Arm M33 CPU model ID in Unicorn 2.1.4.
IT_STATE = 0x0600fc00  # xPSR IT[1:0] and IT[7:2]
CODE = 0x10000
RETURN_OFFSET = 0x800
RETURN = CODE + RETURN_OFFSET
STUB_OFFSET = 0x400
STACK = RAM + PAGE
STACK_FRAME = 128
ARGUMENT_REGISTERS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
CALLER_SCRATCH = (*ARGUMENT_REGISTERS, UC_ARM_REG_R12)
SAVED = (*range(UC_ARM_REG_R4, UC_ARM_REG_R11 + 1), UC_ARM_REG_SP)


@dataclass(frozen=True)
class Observation:
    result: int | None
    saved: tuple
    accesses: tuple
    memory: bytes
    calls: tuple


def validate_thumb32(first, second):
    # EFR32MG21's Armv8-M core has no Advanced SIMD extension.  Objdump can
    # nevertheless decode this VST1 single-element encoding, and Unicorn's
    # M-class model otherwise accepts it instead of raising an undefined
    # instruction exception.
    if first & 0xfff0 == 0xf980:
        raise ValueError("UNDEFINED Advanced SIMD VST1 on Arm M33")

    # Armv8-M DDI0553, CLZ T1 and ORR (immediate) T1.
    if first & 0xfff0 == 0xfab0 and second & 0xf0f0 == 0xf080:
        if (first & 15) != (second & 15):
            raise ValueError("UNPREDICTABLE Thumb CLZ source encoding")
    if first & 0xfbef == 0xf04d and second & 0x8000 == 0:
        raise ValueError("UNPREDICTABLE Thumb ORR (immediate) with SP as source")

    # DDI0553B.y C2.4.9 and C2.4.252. With S set, Rd == 15 selects TST.
    if first & 0xfbe0 == 0xf000 and second & 0x8000 == 0:
        source = first & 15
        destination = (second >> 8) & 15
        if source in (13, 15) or destination == 13 or (destination == 15 and not first & 0x10):
            raise ValueError("UNPREDICTABLE Thumb AND/TST immediate encoding")

    # DDI0553B.y C2.4.21–22, BFC and BFI T1. Rn == 15 selects BFC.
    if first & 0xfff0 == 0xf360 and second & 0x8020 == 0:
        source = first & 15
        destination = (second >> 8) & 15
        low_bit = (((second >> 12) & 7) << 2) | ((second >> 6) & 3)
        high_bit = second & 31
        if source == 13 or destination in (13, 15) or high_bit < low_bit:
            raise ValueError("UNPREDICTABLE Thumb BFI/BFC encoding")

    # DDI0553B.y C1.2.3. The multiple-transfer encodings require a clear
    # SP list bit, and the store forms require a clear PC list bit as well.
    multiple_transfer = first & 0xffd0
    if multiple_transfer in (0xe880, 0xe890, 0xe900, 0xe910):
        reserved = 0x2000 if first & 0x10 else 0xa000
        if second & reserved:
            raise ValueError("CONSTRAINED UNPREDICTABLE Thumb multiple-transfer register list")

    # A zero byte cannot use the replicated forms of T32ExpandImm_C.
    modified_immediate = first & 0xfa00 == 0xf000 and second & 0x8000 == 0
    expansion = ((first >> 10) & 1) << 3 | ((second >> 12) & 7)
    replicated_zero = 1 <= expansion <= 3 and second & 0xff == 0
    if modified_immediate and replicated_zero:
        raise ValueError("UNPREDICTABLE Thumb replicated zero immediate")


def thumb_it_slots(halfword):
    mask = halfword & 15
    if halfword >> 8 == 0xbf and mask and ((halfword >> 4) & 15) < 14:
        return 5 - (mask & -mask).bit_length()
    return 0


def thumb_it_end(code, offset, slots):
    address = offset + 2
    for slot in range(slots):
        if address + 2 > len(code):
            raise ValueError("Thumb IT block extends beyond the body")
        instruction, = struct.unpack_from("<H", code, address)
        if thumb_it_slots(instruction):
            raise ValueError("UNPREDICTABLE nested Thumb IT block")
        if instruction & 0xf500 == 0xb100:
            raise ValueError("UNPREDICTABLE Thumb CBZ or CBNZ inside an IT block")
        if slot + 1 < slots and instruction & 0xff00 == 0x4700:
            raise ValueError("UNPREDICTABLE Thumb BX or BLX before the last IT slot")
        address += 4 if instruction >= 0xe800 else 2
    return address


def default_entry_flags(fill, private_frame):
    return (fill & 0xf) << 28 if private_frame else 0


def execute(code, ram, arguments, fill, mmio=(), call_results=(), callbacks=(), call_outputs=(),
            entry_flags=None, saved_registers=(), call_writes=(), readonly_data=(), call_registers=(), *,
            calls=(), result_words=1,
            instruction_budget=64, relocated_data=False, private_frame=False, resume_after_it_store=False,
            code_base=CODE, stub_offset=STUB_OFFSET):
    return_address = code_base + RETURN_OFFSET
    stubs = {stub_offset + index * 2: call for index, call in enumerate(calls)}
    indirect_targets = {call.symbol: (code_base + offset) | 1 for offset, call in stubs.items() if call.indirect}
    arguments = tuple(indirect_targets[value] if isinstance(value, str) else value for value in arguments)
    stack_arguments = arguments[len(ARGUMENT_REGISTERS):]
    if len(code) >= RETURN_OFFSET or len(ram) != PAGE or len(stack_arguments) > 4:
        raise ValueError("leaf fixture exceeds the engine's mapped code, RAM, or argument limits")
    if stubs and (min(stubs) < len(code) or max(stubs) >= RETURN_OFFSET):
        raise ValueError("call stubs overlap the body or return address")
    results = dict(call_results)
    if results.keys() - {call.symbol for call in calls}:
        raise ValueError("fixture specifies a return value for an unknown callee")
    call_counts = defaultdict(int)
    outputs = dict(call_outputs)
    if outputs.keys() - {call.symbol for call in calls if call.stack_output or call.ram_output}:
        raise ValueError("fixture specifies output bytes for a callee without an output buffer")
    writes = dict(call_writes)
    if writes.keys() - {call.symbol for call in calls}:
        raise ValueError("fixture specifies writes for an unknown callee")
    for effects in writes.values():
        for address, data in effects:
            if not RAM <= address <= RAM + PAGE - len(data):
                raise ValueError("callee write lies outside fixture RAM")
    registers = dict(call_registers)
    if registers.keys() - {call.symbol for call in calls}:
        raise ValueError("fixture specifies register residues for an unknown callee")
    for residues in registers.values():
        if any(not 0 <= index < len(CALLER_SCRATCH) or not 0 <= value <= 0xffffffff
               for index, value in residues):
            raise ValueError("callee register residue is outside caller-scratch registers or uint32")
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.ctl_set_cpu_model(ARM_M33_MODEL)
    code_page = code_base & -PAGE
    return_page = return_address & -PAGE
    uc.mem_map(code_page, return_page + PAGE - code_page, UC_PROT_READ | UC_PROT_EXEC)
    uc.mem_map(RAM, PAGE, UC_PROT_READ | UC_PROT_WRITE)
    uc.mem_write(code_base, code)
    for address, data in readonly_data:
        if not data:
            raise ValueError("empty read-only fixture data")
        start = address & -PAGE
        end = (address + len(data) + PAGE - 1) & -PAGE
        uc.mem_map(start, end - start, UC_PROT_READ)
        uc.mem_write(address, data)
    uc.mem_write(RAM, ram)
    for address, name in callbacks:
        if not RAM <= address <= RAM + PAGE - 4 or address % 4:
            raise ValueError("callback pointer lies outside the aligned fixture RAM")
        uc.mem_write(address, indirect_targets[name].to_bytes(4, "little"))
    mmio_registers = {register.address: register for register in mmio}
    mmio_reads = {register.address: iter(register.reads) for register in mmio if register.reads}
    pending_mmio = {}
    if len(mmio_registers) != len(mmio):
        raise ValueError("duplicate MMIO fixture address")
    mmio_pages = {register.address & -PAGE for register in mmio}
    for page in sorted(mmio_pages):
        uc.mem_map(page, PAGE, UC_PROT_READ | UC_PROT_WRITE)
    for register in mmio:
        if register.width not in (1, 2, 4) or register.address % register.width:
            raise ValueError("unsupported MMIO fixture alignment or width")
        initial = next(mmio_reads[register.address]) if register.reads else register.value
        uc.mem_write(register.address, initial.to_bytes(register.width, "little"))
    stack = RAM + PAGE - 16
    uses_private_frame = bool(stubs or stack_arguments or private_frame)
    if uses_private_frame:
        if stubs:
            uc.mem_write(code_base + stub_offset, bytes.fromhex("7047") * len(stubs))  # bx lr
        uc.mem_map(STACK, PAGE, UC_PROT_READ | UC_PROT_WRITE)
        uc.mem_write(STACK, bytes([fill]) * PAGE)
        stack = STACK + PAGE - 16
    if entry_flags is None:
        entry_flags = default_entry_flags(fill, uses_private_frame)
    uc.reg_write(UC_ARM_REG_APSR, entry_flags)
    for index, value in enumerate(stack_arguments):
        uc.mem_write(stack + index * 4, value.to_bytes(4, "little"))
    stack_limit = stack + len(stack_arguments) * 4
    for register in (*SAVED[:-1], *ARGUMENT_REGISTERS, UC_ARM_REG_R12):
        uc.reg_write(register, fill * 0x01010101 ^ register)
    for index, value in saved_registers:
        if not 4 <= index <= 11:
            raise ValueError("fixture can override only R4–R11 here")
        uc.reg_write(SAVED[index - 4], value)
    uc.reg_write(UC_ARM_REG_SP, stack)
    for register, value in zip(ARGUMENT_REGISTERS, arguments):
        uc.reg_write(register, value)
    uc.reg_write(UC_ARM_REG_LR, return_address | 1)
    accesses, called, visited = [], [], []
    it_end = None
    pause_after_it = False
    resume_at = None

    def memory(core, access, address, size, value, _):
        nonlocal pause_after_it
        # Unicorn restores the accessing instruction's IT state into xPSR before this hook and
        # never clears it.  Left alone, the first instruction of the next translated block runs
        # as a stale IT slot: skipped, or executed without setting flags.  Translated code does
        # not read these bits again within the block.
        core.reg_write(UC_ARM_REG_XPSR, core.reg_read(UC_ARM_REG_XPSR) & ~IT_STATE)
        write = access == UC_MEM_WRITE
        if write and it_end is not None:
            pause_after_it = True
        if (address & -PAGE) in mmio_pages:
            register = mmio_registers.get(address)
            if register is None or size != register.width or not (register.writable if write else register.readable):
                raise ValueError(f"unexpected MMIO access at {address:#x} (width {size})")
            if not write and address in mmio_reads:
                schedule = mmio_reads[address]
                if schedule is None:
                    raise ValueError(f"unexpected additional read at {address:#x}")
                pending_mmio[address] = next(schedule, None)
        if (mmio or stubs or relocated_data or private_frame) and not write and code_base <= address and address + size <= code_base + len(code):
            # Internal literal and jump-table reads can differ between the two bodies.
            return
        if uses_private_frame and address < STACK + PAGE and STACK < address + size:
            if not (stack - STACK_FRAME <= address and address + size <= stack_limit):
                raise ValueError("access outside the fixture's private stack frame")
            return
        if not write:
            value = int.from_bytes(core.mem_read(address, size), "little")
        accesses.append((write, address, size, value & ((1 << (size * 8)) - 1)))

    def instruction(core, address, size, _user):
        nonlocal it_end, pause_after_it, resume_at
        offset = address - code_base
        if size == 4 and 0 <= offset <= len(code) - size:
            validate_thumb32(*struct.unpack_from("<HH", code, offset))
        if it_end is not None and offset >= it_end:
            it_end = None
            if pause_after_it:
                # Unicorn can carry a stale IT condition past a taken store hook.
                # Resume at the first unconditional instruction with the same CPU state.
                pause_after_it = False
                resume_at = address
                core.emu_stop()
                return
        if size == 2 and 0 <= offset <= len(code) - 2:
            halfword, = struct.unpack_from("<H", code, offset)
            if slots := thumb_it_slots(halfword):
                end = thumb_it_end(code, offset, slots)
                if resume_after_it_store:
                    it_end = end

        # Update the device state only after the preceding CPU read has completed.
        for register_address, value in pending_mmio.items():
            if value is None:
                mmio_reads[register_address] = None
            else:
                width = mmio_registers[register_address].width
                core.mem_write(register_address, value.to_bytes(width, "little"))
        pending_mmio.clear()
        visited.append(offset)
        if offset in stubs:
            call = stubs[offset]
            sp = core.reg_read(UC_ARM_REG_SP)
            if sp % 8 or not stack - STACK_FRAME <= sp <= stack:
                raise ValueError("callee reached with an invalid stack pointer")
            values = [core.reg_read(reg) for reg in ARGUMENT_REGISTERS[:len(call.arguments)]]
            stack_words = max(0, len(call.arguments) - len(ARGUMENT_REGISTERS))
            if stack_words:
                if sp + stack_words * 4 > stack_limit:
                    raise ValueError("callee arguments lie outside the private stack")
                values.extend(int.from_bytes(core.mem_read(sp + index * 4, 4), "little")
                              for index in range(stack_words))
            output_buffer = call.stack_output or call.ram_output
            output_pointer = values[output_buffer[0]] if output_buffer is not None else None
            if call.stack_input is not None:
                index, size = call.stack_input
                pointer = values[index]
                if sp + stack_words * 4 <= pointer <= stack - size:
                    values[index] = bytes(core.mem_read(pointer, size))
                elif not (call.stack_input_allows_ram and RAM <= pointer <= RAM + PAGE - size):
                    raise ValueError("callee input lies outside the allowed fixture buffers")
            if output_buffer is not None:
                index, size = output_buffer
                pointer = output_pointer
                if call.stack_output is not None:
                    if not sp + stack_words * 4 <= pointer <= stack - size or pointer % 4:
                        raise ValueError("callee output lies outside its aligned private stack frame")
                    if call.stack_input is None or call.stack_input[0] != index:
                        values[index] = "stack output"
                elif not RAM <= pointer <= RAM + PAGE - size:
                    raise ValueError("callee output lies outside fixture RAM")
                output = outputs.get(call.symbol, bytes(size))
                if len(output) != size:
                    raise ValueError("fixture output has the wrong size")
                core.mem_write(pointer, output)
            for address, data in writes.get(call.symbol, ()):
                core.mem_write(address, data)
            called.append((len(accesses), call.symbol, tuple(value for argument, value in zip(call.arguments, values)
                                                            if argument is not None)))
            for index, reg in enumerate(CALLER_SCRATCH):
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
                for index, register in enumerate(ARGUMENT_REGISTERS[:call.result_words]):
                    core.reg_write(register, (result >> (32 * index)) & 0xffffffff)
            for index, value in registers.get(call.symbol, ()):
                core.reg_write(CALLER_SCRATCH[index], value)
            if not call.preserves_flags:
                core.reg_write(UC_ARM_REG_APSR, (~fill & 0xf) << 28)
        elif stubs and not 0 <= offset < offset + size <= len(code):
            raise ValueError("execution escaped the body and the call stub")

    uc.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, memory)
    uc.hook_add(UC_HOOK_CODE, instruction)
    address = code_base
    while len(visited) < instruction_budget:
        uc.emu_start(address | 1, return_address, count=instruction_budget - len(visited))
        if resume_at is None:
            break
        address, resume_at = resume_at, None
    if uc.reg_read(UC_ARM_REG_PC) != return_address:
        raise ValueError("leaf did not return within its instruction budget")
    result = None
    if result_words:
        result = sum(uc.reg_read(register) << (32 * index)
                     for index, register in enumerate(ARGUMENT_REGISTERS[:result_words]))
    return (Observation(result, tuple(uc.reg_read(r) for r in SAVED),
                        tuple(accesses), bytes(uc.mem_read(RAM, PAGE)), tuple(called)), visited)
