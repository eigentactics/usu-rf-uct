# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 10 (ieee80211.o part 1) RV32 fixtures."""

CALLBACK_BASE = 0x29000
STUB_STRIDE = 16

FIND_RET_SLOT = 0x4008B0  # ARENA + 0x8B0: return value for find_elem_match / find_elem / find_ext_elem

CALLBACKS = (
    "ieee80211_get_tx_info_from_eb",
    "freedom_user_cb",
    "ieee80211_freedom_inside_cb",
    "ic_register_tx_cb",
    "pp_unregister_tx_cb",
    "ic_ebuf_recycle_rx",
    "ieee80211_find_elem_match",
    "ieee80211_find_elem",
    "ieee80211_find_ext_elem",
    "ieee80211_recv_action_register",
    "ieee80211_send_action_register",
    "ieee80211_recv_sa_query_req",
    "ieee80211_recv_sa_query_resp",
    "ieee80211_send_sa_query_req",
    "ieee80211_send_sa_query_resp",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave10_callbacks,"ax"']
    for name in CALLBACKS:
        lines.append(".p2align 4")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w10cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name in ("ieee80211_find_elem_match", "ieee80211_find_elem", "ieee80211_find_ext_elem"):
            lines.append(f"    lui a0, %hi({FIND_RET_SLOT:#x})")
            lines.append(f"    lw a0, %lo({FIND_RET_SLOT:#x})(a0)")
            lines.append("    ret")
        elif name == "ieee80211_get_tx_info_from_eb":
            # Write a sentinel byte into info[0] so freedom_user_cb sees a non-zero struct.
            lines.append("    li t0, 0x5a")
            lines.append("    sb t0, 0(a1)")
            lines.append("    ret")
        else:
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    if name == "ieee80211_get_tx_info_from_eb":
        # Observe a0 (eb) and initial 28-byte info buffer content (not stack addr a1).
        machine.band_calls.append((name, a0, bytes(cpu.mem_read(a1, 28))))
    elif name == "freedom_user_cb":
        machine.band_calls.append((name, bytes(cpu.mem_read(a0, 28))))
    elif name == "ieee80211_find_elem_match":
        match_bytes = bytes(cpu.mem_read(a3, a4)) if (a3 and a4 > 0 and a4 <= 32) else b""
        machine.band_calls.append((name, a0, a1, a2, match_bytes, a4, a5))
    elif name in ("ieee80211_find_elem", "ieee80211_find_ext_elem",
                  "ic_register_tx_cb", "ieee80211_recv_action_register", "ieee80211_send_action_register"):
        machine.band_calls.append((name, a0, a1, a2))
    else:
        machine.band_calls.append((name, a0))
