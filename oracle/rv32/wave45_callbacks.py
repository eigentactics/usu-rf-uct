# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Wave 45 callback stubs for libcoexist.a (96 functions across 8 members)."""
import re
import struct
from unicorn import riscv_const as rv

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = ['coex_bt_release', 'coex_bt_request', 'coex_core_ble_conn_dyn_prio_get', 'coex_core_deinit', 'coex_core_disable', 'coex_core_enable', 'coex_core_event_duration_get', 'coex_core_init', 'coex_core_lock', 'coex_core_pre_init', 'coex_core_pti_get', 'coex_core_pti_set', 'coex_core_register_start_cb', 'coex_core_release', 'coex_core_request', 'coex_core_status_get', 'coex_core_timer_idx_get', 'coex_core_unlock.isra.0', 'coex_dbg_output', 'coex_dbg_set_log_level', 'coex_deinit', 'coex_disable', 'coex_enable', 'coex_event_duration_get', 'coex_gpio_debug_matrix_config', 'coex_gpio_debug_matrix_init', 'coex_gpio_debug_max_event_get', 'coex_hw_debug_matrix_config', 'coex_hw_debug_matrix_init', 'coex_hw_timer_disable', 'coex_hw_timer_enable', 'coex_hw_timer_force', 'coex_hw_timer_set', 'coex_hw_timer_unforce', 'coex_init', 'coex_is_running', 'coex_pre_init', 'coex_preference_set', 'coex_pti_get', 'coex_pti_set', 'coex_register_start_cb', 'coex_register_wifi_channel_change_callback', 'coex_rom_data_init', 'coex_rom_osi_funcs_deinit', 'coex_rom_osi_funcs_init', 'coex_schm_change_phase', 'coex_schm_curr_period_get', 'coex_schm_curr_phase_get', 'coex_schm_curr_phase_idx_get', 'coex_schm_curr_phase_idx_set', 'coex_schm_deinit', 'coex_schm_flexible_period_get', 'coex_schm_flexible_period_set', 'coex_schm_get_phase_by_idx', 'coex_schm_init', 'coex_schm_interval_get', 'coex_schm_interval_set', 'coex_schm_is_loop_allowed', 'coex_schm_lock', 'coex_schm_process_restart', 'coex_schm_register_callback', 'coex_schm_status_bit_clear', 'coex_schm_status_bit_set', 'coex_schm_status_bitmap_get', 'coex_schm_status_change', 'coex_schm_status_get', 'coex_schm_timeout_process', 'coex_schm_unlock', 'coex_set_gpio_debug_cb', 'coex_status_get', 'coex_update_lpclk_interval', 'coex_version_get', 'coex_version_get_value', 'coex_wifi_channel_get', 'coex_wifi_channel_set', 'coex_wifi_register_update_lpclk_callback', 'coex_wifi_release', 'coex_wifi_request', 'coexist_printf', 'esp_coex_adapter_funcs_md5_check', 'esp_coex_adapter_register', 'esp_coex_external_get_wire_type', 'esp_coex_external_set', 'esp_coex_external_set_wire_type', 'esp_coex_external_stop', 'esp_coex_i154_funcs_md5_check', 'esp_coex_rom_version_get', 'esp_coex_status_bit_clear', 'esp_coex_status_bit_set', 'hal_clr_extern_pti', 'hal_coex_set_wait_time', 'hal_disable_extern_coex', 'hal_enable_extern_coex', 'hal_set_extern_coex_gpio', 'hal_set_extern_pti', 'ic_set_extern_coex', 'ic_stop_extern_coex', 'phy_acquire_grant_protect', 'phy_release_grant_protect', 'puts', 'coa_slot_0', 'coa_slot_4', 'coa_slot_8', 'coa_slot_12', 'coa_slot_16', 'coa_slot_20', 'coa_slot_24', 'coa_slot_28', 'coa_slot_32', 'coa_slot_36', 'coa_slot_40', 'coa_slot_44', 'coa_slot_48', 'coa_slot_52', 'coa_slot_56', 'coa_slot_60', 'coa_slot_64', 'coa_slot_68', 'coa_slot_72', 'coa_slot_76', 'coa_slot_80', 'coa_slot_84', 'coa_slot_88', 'coa_slot_92', 'coa_slot_96', 'coa_slot_100', 'coa_slot_104', 'coa_slot_108', 'coa_slot_112', 'coa_slot_116', 'coa_slot_120', 'coa_slot_124', 'coa_slot_128', 'coa_slot_132', 'coa_slot_136', 'coa_slot_140', 'coa_slot_144', 'coa_slot_148', 'coa_slot_152', 'coa_slot_156', 'coa_slot_160', 'coa_slot_164', 'coa_slot_168', 'coa_slot_172', 'coa_slot_176', 'coa_slot_180', 'coa_slot_184', 'coa_slot_188', 'coa_slot_192', 'coa_slot_196', 'coa_slot_200', 'coa_slot_204', 'coa_slot_208', 'coa_slot_212', 'coa_slot_216', 'coa_slot_220', 'coa_slot_224', 'coa_slot_228', 'coa_slot_232', 'coa_slot_236', 'coa_slot_240', 'coa_slot_244', 'coa_slot_248', 'coa_slot_252', 'coex_slot_0', 'coex_slot_4', 'coex_slot_8', 'coex_slot_12', 'coex_slot_16', 'coex_slot_20', 'coex_slot_24', 'coex_slot_28', 'coex_slot_32', 'coex_slot_36', 'coex_slot_40', 'coex_slot_44', 'coex_slot_48', 'coex_slot_52', 'coex_slot_56', 'coex_slot_60', 'coex_slot_64', 'coex_slot_68', 'coex_slot_72', 'coex_slot_76', 'coex_slot_80', 'coex_slot_84', 'coex_slot_88', 'coex_slot_92', 'coex_slot_96', 'coex_slot_100', 'coex_slot_104', 'coex_slot_108', 'coex_slot_112', 'coex_slot_116', 'coex_slot_120', 'coex_slot_124', 'coex_slot_128', 'coex_slot_132', 'coex_slot_136', 'coex_slot_140', 'coex_slot_144', 'coex_slot_148', 'coex_slot_152', 'coex_slot_156', 'coex_slot_160', 'coex_slot_164', 'coex_slot_168', 'coex_slot_172', 'coex_slot_176', 'coex_slot_180', 'coex_slot_184', 'coex_slot_188', 'coex_slot_192', 'coex_slot_196', 'coex_slot_200', 'coex_slot_204', 'coex_slot_208', 'coex_slot_212', 'coex_slot_216', 'coex_slot_220', 'coex_slot_224', 'coex_slot_228', 'coex_slot_232', 'coex_slot_236', 'coex_slot_240', 'coex_slot_244', 'coex_slot_248', 'coex_slot_252']
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

ARITY = {
    # Argument registers recorded per callback: the callee's real arity
    # (ESP-IDF prototypes / coexist/coexist.h), so a trace never depends on
    # registers the callee does not read.
    'esp_coex_rom_version_get': 0,
    'coex_core_pre_init': 0,
    'coex_core_lock': 0,
    'coex_core_unlock.isra.0': 0,
    'coex_core_init': 0,
    'coex_core_deinit': 0,
    'coex_core_enable': 0,
    'coex_core_disable': 0,
    'coex_core_status_get': 0,
    'coex_core_timer_idx_get': 1,
    'coex_core_register_start_cb': 1,
    'coex_core_request': 4,
    'coex_core_release': 2,
    'coex_schm_lock': 0,
    'coex_schm_unlock': 0,
    'coex_schm_init': 0,
    'coex_schm_deinit': 0,
    'coex_schm_is_loop_allowed': 0,
    'coex_schm_status_change': 0,
    'coex_schm_status_bitmap_get': 0,
    'coex_schm_change_phase': 1,
    'coex_rom_data_init': 0,
    'coex_rom_osi_funcs_init': 0,
    'coex_hw_timer_enable': 1,
    'coex_hw_timer_disable': 1,
    'coex_hw_timer_set': 5,
    'coex_hw_debug_matrix_config': 1,
    'coex_hw_debug_matrix_init': 0,
    'ic_set_extern_coex': 3,
    'ic_stop_extern_coex': 0,
    'hal_set_extern_coex_gpio': 1,
    'hal_set_extern_pti': 6,
    'hal_clr_extern_pti': 0,
    'hal_coex_set_wait_time': 2,
    'hal_enable_extern_coex': 0,
    'hal_disable_extern_coex': 0,
    # *g_coa_funcs_p slots (struct coex_adapter_funcs)
    'coa_slot_4': 0,   # _task_yield_from_isr
    'coa_slot_8': 2,   # _semphr_create
    'coa_slot_12': 1,  # _semphr_delete
    'coa_slot_16': 2,  # _semphr_take_from_isr
    'coa_slot_20': 2,  # _semphr_give_from_isr
    'coa_slot_24': 2,  # _semphr_take
    'coa_slot_28': 1,  # _semphr_give
    'coa_slot_32': 0,  # _is_in_isr
    'coa_slot_36': 1,  # _malloc_internal
    'coa_slot_40': 1,  # _free
    'coa_slot_44': 0,  # _esp_timer_get_time
    'coa_slot_48': 0,  # _env_is_chip
    'coa_slot_52': 1,  # _timer_disarm
    'coa_slot_56': 1,  # _timer_done
    'coa_slot_60': 3,  # _timer_setfn
    'coa_slot_64': 3,  # _timer_arm_us
    'coa_slot_68': 3,  # _debug_matrix_init
    'coa_slot_72': 0,  # _xtal_freq_get
    'puts': 1,
    'strlen': 1,
    'strncmp': 3,
}

# coa_slot_0 doubles as every user callback stored in coexist state; its
# arity depends on which callback the graded function invokes.
TARGET_ARITY = {
    'coex_core_enable': {'coa_slot_0': 0},              # start_cb(void)
    'coex_update_lpclk_interval': {'coa_slot_0': 0},    # lpclk source cb(void)
    'coex_schm_change_phase': {'coa_slot_0': 1},        # phase cb(arg)
    'coex_schm_curr_phase_idx_set': {'coa_slot_0': 1},  # phase cb(arg)
}


def stub_asm(selected):
    lines = ['.section .wave45_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f'.globl "{name}"')
            lines.append(f'"{name}":')
        else:
            lines.append(f"w45_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


def _cstr(cpu, addr, limit=128):
    if addr == 0 or addr < 0x10000:
        return b""
    try:
        return bytes(cpu.mem_read(addr, limit)).split(b"\x00", 1)[0]
    except Exception:
        return b""


_CONVERSION = re.compile(rb"%[-+ #0]*\d*(?:\.\d+)?(?:hh|h|ll|l|z|j|t)?([diouxXcsp%])")


def _log_call(callback, cpu):
    """A coexist_printf/puts call as its format text and decoded arguments.

    Literal and %s addresses differ between the retail and candidate
    images, so strings are compared by content, other arguments by value.
    """
    text = _cstr(cpu, cpu.reg_read(rv.UC_RISCV_REG_A0), 256)
    if callback == "puts":
        return (callback, text)
    regs = [cpu.reg_read(rv.UC_RISCV_REG_A1 + i) for i in range(7)]
    values = []
    for conversion in _CONVERSION.findall(text):
        if conversion == b"%" or not regs:
            continue
        value = regs.pop(0)
        values.append(_cstr(cpu, value) if conversion == b"s" else value)
    return (callback, text, *values)


def observe(machine, callback, arena, cpu, rv_mod):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    if callback in ("coexist_printf", "puts"):
        machine.band_calls.append(_log_call(callback, cpu))
        cpu.reg_write(rv.UC_RISCV_REG_A0, 0)
        return
    if callback == "strlen":
        cpu.reg_write(rv.UC_RISCV_REG_A0, len(_cstr(cpu, a0)))
        return
    if callback == "strncmp":
        s0, s1 = _cstr(cpu, a0, a2), _cstr(cpu, a1, a2)
        res = 0 if s0 == s1 else (-1 if s0 < s1 else 1)
        cpu.reg_write(rv.UC_RISCV_REG_A0, res & 0xffffffff)
        return
    if callback == "memcpy":
        if a2 and 0x10000 <= a0 and 0x10000 <= a1:
            cpu.mem_write(a0, bytes(cpu.mem_read(a1, a2)))
        cpu.reg_write(rv.UC_RISCV_REG_A0, a0)
        return
    if callback == "memset":
        if a2 and 0x10000 <= a0:
            cpu.mem_write(a0, bytes([a1 & 0xff]) * a2)
        cpu.reg_write(rv.UC_RISCV_REG_A0, a0)
        return
    n = TARGET_ARITY.get(machine.name, {}).get(callback, ARITY.get(callback, 2))
    regs = [a0, a1, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4), cpu.reg_read(rv.UC_RISCV_REG_A5)][:n]
    regs = ["SP" if 0x700000 <= r <= 0x900000 else r for r in regs]
    machine.band_calls.append((callback, *regs))
    _out_write(cpu, arena, callback)
    if callback in RET_MAP:
        value = _seq_return(cpu, arena, callback)
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]) if value is None else value)


# Opt-in per-call return sequences. A case that writes SEQ_MAGIC at
# arena + SEQ_OFFSET gets, for each listed callback, successive return values
# instead of its fixed RET_MAP slot (the last value repeats). Cases that do
# not write the magic word are unaffected. Layout: magic, then SEQ_SLOTS
# entries of {callback index, next position, count, values[SEQ_VALUES]}.
SEQ_OFFSET = 0x2f00
SEQ_MAGIC = 0x51455357  # "WSEQ"
SEQ_SLOTS = 3
SEQ_VALUES = 5
SEQ_ENTRY = 12 + 4 * SEQ_VALUES


def seq_writes(arena, sequences):
    """Arena writes that make each callback in {name: [values]} return those values in turn."""
    assert len(sequences) <= SEQ_SLOTS
    blob = bytearray(struct.pack("<I", SEQ_MAGIC))
    for slot in range(SEQ_SLOTS):
        if slot < len(sequences):
            name, values = list(sequences.items())[slot]
            assert 1 <= len(values) <= SEQ_VALUES
            vals = list(values) + [0] * (SEQ_VALUES - len(values))
            blob += struct.pack(f"<III{SEQ_VALUES}I", CALLBACKS.index(name), 0, len(values),
                                *[v & 0xffffffff for v in vals])
        else:
            blob += struct.pack(f"<III{SEQ_VALUES}I", 0xffffffff, 0, 0, *([0] * SEQ_VALUES))
    return [(arena + SEQ_OFFSET, bytes(blob))]


def _seq_return(cpu, arena, callback):
    base = arena + SEQ_OFFSET
    if _u32(cpu, base) != SEQ_MAGIC:
        return None
    index = CALLBACKS.index(callback)
    for slot in range(SEQ_SLOTS):
        entry = base + 4 + slot * SEQ_ENTRY
        if _u32(cpu, entry) != index:
            continue
        pos, count = _u32(cpu, entry + 4), _u32(cpu, entry + 8)
        if count == 0:
            return None
        cpu.mem_write(entry + 4, struct.pack("<I", pos + 1))
        return _u32(cpu, entry + 12 + 4 * min(pos, count - 1, SEQ_VALUES - 1))
    return None


# Opt-in per-callback out-parameter writes. g_coa_funcs_p->_semphr_take_from_isr
# (+16, coa_slot_16) and _semphr_give_from_isr (+20, coa_slot_20) take
# (semphr, hptw) and FreeRTOS's xSemaphoreTakeFromISR / xSemaphoreGiveFromISR
# store pdTRUE through hptw when the operation woke a higher-priority task
# (esp_coex_adapter.c). By default the stub leaves *hptw alone, which models
# "no task woken". A case that writes OUT_MAGIC at arena + OUT_OFFSET makes
# each listed callback store its chosen BaseType_t (pdFALSE 0 or pdTRUE 1 only)
# through its out-parameter register. The block lies inside the SEQ_OFFSET
# + 0x100 range case_search.py protects as a fixture mode word.
# Layout: magic, then OUT_SLOTS entries of {callback index, value}.
OUT_OFFSET = SEQ_OFFSET + 0x80
OUT_MAGIC = 0x5054554F  # "OUTP"
OUT_SLOTS = 2
OUT_PARAM = {"coa_slot_16": rv.UC_RISCV_REG_A1, "coa_slot_20": rv.UC_RISCV_REG_A1}
OUT_VALUES = (0, 1)


def out_writes(arena, values):
    """Arena writes that make each callback in {name: value} store value through its out-parameter."""
    assert len(values) <= OUT_SLOTS
    blob = bytearray(struct.pack("<I", OUT_MAGIC))
    items = list(values.items())
    for slot in range(OUT_SLOTS):
        if slot < len(items):
            name, value = items[slot]
            assert name in OUT_PARAM and value in OUT_VALUES, (name, value)
            blob += struct.pack("<II", CALLBACKS.index(name), value)
        else:
            blob += struct.pack("<II", 0xffffffff, 0)
    return [(arena + OUT_OFFSET, bytes(blob))]


def _out_write(cpu, arena, callback):
    reg = OUT_PARAM.get(callback)
    if reg is None or _u32(cpu, arena + OUT_OFFSET) != OUT_MAGIC:
        return
    index = CALLBACKS.index(callback)
    for slot in range(OUT_SLOTS):
        entry = arena + OUT_OFFSET + 4 + slot * 8
        if _u32(cpu, entry) == index:
            value = _u32(cpu, entry + 4)
            if value in OUT_VALUES:
                cpu.mem_write(cpu.reg_read(reg), struct.pack("<I", value))
            return

# Results the real callees return (libcoexist stub audit, evidence/c3-snowball-08/libcoexist-stubs):
# STUB_RETURNS from tools/stub_retsets.py over the pinned retail archives (exact sets of callees whose
# result some caller reads); ADAPTER_RETURNS from ESP-IDF's esp_coex_adapter.c, whose semaphore
# wrappers return xSemaphoreTake/Give[FromISR] (pdTRUE or pdFALSE). targets._w45_stub_domain labels
# a case beyond domain when its body gets a result outside these sets (from the slot, or from its
# SEQ sequence), or an OUTP woken = pdTRUE with a semaphore result other than pdTRUE (FreeRTOS sets
# *pxHigherPriorityTaskWoken only when the operation succeeds and unblocks a task).
STUB_RETURNS = {
    "coex_core_deinit": frozenset({0x0}),
    "coex_core_disable": frozenset({0x0, 0x103, 0xffffffff}),
    "coex_core_enable": frozenset({0x0, 0x103, 0xffffffff}),
    "coex_core_event_duration_get": frozenset({0x0, 0xffffffff}),
    "coex_core_init": frozenset({0x0}),
    "coex_core_lock": frozenset({0x0, 0x103, 0xffffffff}),
    "coex_core_pre_init": frozenset({0x0, 0x101, 0xffffffff}),
    "coex_core_pti_get": frozenset({0x0, 0x102}),
    "coex_core_pti_set": frozenset({0x0, 0x102}),
    "coex_core_release": frozenset({0x0, 0x102}),
    "coex_core_request": frozenset({0x0, 0x102}),
    "coex_hw_debug_matrix_init": frozenset({0x0}),
    "coex_rom_osi_funcs_init": frozenset({0x0, 0x101}),
    "coex_schm_change_phase": frozenset({0x0, 0x103, 0xffffffff}),
    "coex_schm_init": frozenset({0x0, 0x101}),
    "coex_schm_lock": frozenset({0x0, 0x103, 0xffffffff}),
    "coex_schm_unlock": frozenset({0x0, 0x103, 0xffffffff}),
    "ic_set_extern_coex": frozenset({0x0}),
}
ADAPTER_RETURNS = {
    "coa_slot_16": frozenset({0, 1}),
    "coa_slot_20": frozenset({0, 1}),
    "coa_slot_24": frozenset({0, 1}),
    "coa_slot_28": frozenset({0, 1}),
}
