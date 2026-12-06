# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 23 (wl_chm.o, ieee80211_timer.o, test.o, ieee80211_debug.o)."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 64

RET_SLOT_BASE = 0x4008C0
AMPDU_REQ_RET = RET_SLOT_BASE + 0
NODE_SEARCH_RET = RET_SLOT_BASE + 4
LOG_TS_RET = RET_SLOT_BASE + 8

CALLBACKS = (
    "wifi_log",
    "mgd_probe_send_timeout_process",
    "ieee80211_hostap_send_beacon_process",
    "ieee80211_ampdu_request",
    "cnx_node_search",
    "dbg_hmac_rxtx_statis_dump",
    "osi_log_write_cb",
    "osi_log_writev_cb",
    "osi_log_ts_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + INDEX[name] * STUB_STRIDE


def stub_asm(selected):
    lines = [".section .wave23_callbacks, \"ax\"", ".option norelax"]
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".globl {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f".Lcb_{name}:")
        if name == "ieee80211_ampdu_request":
            lines.append(f"  li t0, {AMPDU_REQ_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "cnx_node_search":
            lines.append(f"  li t0, {NODE_SEARCH_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "osi_log_ts_cb":
            lines.append(f"  li t0, {LOG_TS_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        else:
            lines.append("  li a0, 0")
            lines.append("  ret")
    return "\n".join(lines) + "\n"


def _cstr(cpu, addr, maxlen=32):
    if not addr:
        return b""
    return bytes(cpu.mem_read(addr, maxlen)).split(b"\x00", 1)[0]


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
    a7 = cpu.reg_read(rv.UC_RISCV_REG_A7)
    if name == "wifi_log":
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "osi_log_write_cb":
        tag = _cstr(cpu, a1)
        fmt = _cstr(cpu, a2)
        if fmt == b"%c (%d) %s:":
            machine.band_calls.append((name, a0, tag, fmt, a3, a4, _cstr(cpu, a5), _cstr(cpu, a6)))
        else:
            machine.band_calls.append((name, a0, tag, fmt, _cstr(cpu, a3)))
    elif name == "osi_log_writev_cb":
        tag = _cstr(cpu, a1)
        fmt = _cstr(cpu, a2)
        # a3 is va_list pointing to saved varargs on stack; read first 2 words
        va = bytes(cpu.mem_read(a3, 8)) if a3 else b""
        machine.band_calls.append((name, a0, tag, fmt, va))
    elif name in ("ieee80211_ampdu_request",):
        machine.band_calls.append((name, a0, a1))
    elif name in ("ieee80211_hostap_send_beacon_process", "cnx_node_search"):
        machine.band_calls.append((name, a0))
    else:
        machine.band_calls.append((name,))
