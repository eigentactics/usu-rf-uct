# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 19 (ieee80211_input.o)."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 56

RET_SLOT_BASE = 0x4008C0
REGDOMAIN_CHAN_RET = RET_SLOT_BASE + 0
STA_11R_RET = RET_SLOT_BASE + 4
STA_ENT_RET = RET_SLOT_BASE + 8
STA_WPA3_RET = RET_SLOT_BASE + 12
RSNE_OVR_RET = RET_SLOT_BASE + 16
WPA_CIPHER_RET = RET_SLOT_BASE + 20
WPA_CIPHER_KEYLEN = RET_SLOT_BASE + 24
RSN_CIPHER_RET = RET_SLOT_BASE + 28
RSN_CIPHER_KEYLEN = RET_SLOT_BASE + 32
CIPHER_PRIO_RET1 = RET_SLOT_BASE + 36
CIPHER_PRIO_RET2 = RET_SLOT_BASE + 40
CIPHER_PRIO_COUNT = RET_SLOT_BASE + 44
BETTER_CIPHER_RET = RET_SLOT_BASE + 48
MALLOC_RET = RET_SLOT_BASE + 52
WAPI_PARSE_RET = RET_SLOT_BASE + 56
WAPI_OUT_WORD = RET_SLOT_BASE + 60

# Opt-in high scratch region (ieee80211_parse_beacon only). The 0x400000 arena gives every
# pointer a zero top byte, so a store that zeroes one byte too low (store32(out + 31, 0)
# instead of out + 32) is invisible there. Frames placed here have pointers 0x3fc95xxx,
# a C3 DRAM-like address; the region is mapped, zero-filled before each case, written
# by the case's CaseMemory overlay and compared with the arena after the run.
HIGH_BASE = 0x3FC95000
HIGH_BYTES = 0x1000
HIGH_TARGETS = ("ieee80211_parse_beacon",)
# poke_cb parameters: up to POKE_PAIRS (address word, byte value word) pairs; a zero
# address ends the list. Read from the high region, so only HIGH_TARGETS can use it.
POKE_SLOTS = HIGH_BASE
POKE_PAIRS = 2

CALLBACKS = (
    "ic_ebuf_recycle_rx",
    "ieee80211_regdomain_chan_in_range",
    "sta_is_11r_enabled",
    "sta_is_wifi_ent_enabled",
    "sta_is_wpa3_enabled",
    # same-member callees
    "is_rsne_override_oui",
    "wpa_cipher",
    "rsn_cipher",
    "ieee80211_rsn_cipher_priority",
    "ieee80211_better_rsn_pairwise_cipher",
    # indirect callbacks
    "osi_malloc_cb",
    "wapi_parse_cb",
    "wapi_post_cb",
    "mesh_cb_8",
    "mesh_cb_76",
    "mesh_cb_84",
    "mesh_cb_88",
    "mesh_cb_92",
    "mesh_cb_96",
    "mesh_cb_100",
    "mesh_cb_80",
    "mesh_cb_104",
    "vendor_ie_cb",
    "user_ie_cb",
    # Memory-writing stub (opt-in, appended so the addresses above are unchanged): a
    # vendor callback that rewrites bytes in place, e.g. an earlier element of the frame.
    "poke_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave19_callbacks,"ax"']
    ret_slots = {
        "ieee80211_regdomain_chan_in_range": REGDOMAIN_CHAN_RET,
        "sta_is_11r_enabled": STA_11R_RET,
        "sta_is_wifi_ent_enabled": STA_ENT_RET,
        "sta_is_wpa3_enabled": STA_WPA3_RET,
        "is_rsne_override_oui": RSNE_OVR_RET,
        "ieee80211_better_rsn_pairwise_cipher": BETTER_CIPHER_RET,
        "osi_malloc_cb": MALLOC_RET,
    }
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w19cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "ieee80211_rsn_cipher_priority":
            lines.append(f"    lui t0, %hi({CIPHER_PRIO_COUNT:#x})")
            lines.append(f"    lw t1, %lo({CIPHER_PRIO_COUNT:#x})(t0)")
            lines.append("    addi t2, t1, 1")
            lines.append(f"    sw t2, %lo({CIPHER_PRIO_COUNT:#x})(t0)")
            lines.append("    bnez t1, 1f")
            lines.append(f"    lw a0, %lo({CIPHER_PRIO_RET1:#x})(t0)")
            lines.append("    ret")
            lines.append("1:")
            lines.append(f"    lw a0, %lo({CIPHER_PRIO_RET2:#x})(t0)")
            lines.append("    ret")
        elif name == "rsn_cipher":
            # Return sel[3] directly so test IEs can specify any cipher code (0,1,2,3,9,11,12,13,14,32)
            lines.append("    sb zero, 0(a1)")
            lines.append("    lbu a0, 3(a0)")
            lines.append("    ret")
        elif name == "ieee80211_better_rsn_pairwise_cipher":
            # Return 1 if a0 != 2 else 0
            lines.append("    li t0, 2")
            lines.append("    sub t0, a0, t0")
            lines.append("    snez a0, t0")
            lines.append("    ret")
        elif name == "wpa_cipher":
            rslot = WPA_CIPHER_RET
            kslot = WPA_CIPHER_KEYLEN
            lines.append(f"    lui t0, %hi({kslot:#x})")
            lines.append(f"    lw t1, %lo({kslot:#x})(t0)")
            lines.append("    sb t1, 0(a1)")
            lines.append(f"    lw a0, %lo({rslot:#x})(t0)")
            lines.append("    ret")
        elif name == "wapi_parse_cb":
            lines.append(f"    lui t0, %hi({WAPI_OUT_WORD:#x})")
            lines.append(f"    lw t1, %lo({WAPI_OUT_WORD:#x})(t0)")
            lines.append("    sw t1, 12(a2)")
            lines.append("    li t2, 0x3000")
            lines.append("    bne t1, t2, 1f")
            lines.append("    lui t2, %hi(g_ic + 628)")
            lines.append("    sw zero, %lo(g_ic + 628)(t2)")
            lines.append("1:")
            lines.append(f"    lw a0, %lo({WAPI_PARSE_RET:#x})(t0)")
            lines.append("    ret")
        elif name == "ieee80211_regdomain_chan_in_range":
            # returns 1 if 1 <= a0 <= 13 else 0
            lines.append("    addi t0, a0, -1")
            lines.append("    sltiu a0, t0, 13")
            lines.append("    ret")
        elif name == "is_rsne_override_oui":
            # returns 1 if ie[1] > 3 && ie[2]==0x50 && ie[3]==0x6f && ie[4]==0x9a && ie[5]==0x29
            lines.append("    lbu t0, 1(a0)")
            lines.append("    li t1, 4")
            lines.append("    bltu t0, t1, 1f")
            lines.append("    lbu t0, 5(a0)")
            lines.append("    li t1, 0x29")
            lines.append("    bne t0, t1, 1f")
            lines.append("    li a0, 1")
            lines.append("    ret")
            lines.append("1:")
            lines.append("    li a0, 0")
            lines.append("    ret")
        elif name == "mesh_cb_8":
            # returns 0 if ie[6] == 0xA0 else 1
            lines.append("    lbu t0, 6(a0)")
            lines.append("    li t1, 0xA0")
            lines.append("    sub t0, t0, t1")
            lines.append("    snez a0, t0")
            lines.append("    ret")
        elif name in ("mesh_cb_76", "mesh_cb_84", "mesh_cb_88", "mesh_cb_92",
                      "mesh_cb_96", "mesh_cb_100", "mesh_cb_80", "mesh_cb_104"):
            tag = {
                "mesh_cb_76": 1, "mesh_cb_84": 2, "mesh_cb_88": 3, "mesh_cb_92": 4,
                "mesh_cb_96": 5, "mesh_cb_100": 6, "mesh_cb_80": 7, "mesh_cb_104": 8,
            }[name]
            lines.append("    lbu t0, 7(a0)")
            lines.append(f"    li t1, {tag}")
            lines.append("    sub t0, t0, t1")
            lines.append("    seqz a0, t0")
            lines.append("    ret")
        elif name == "poke_cb":
            lines.append(f"    lui t0, %hi({POKE_SLOTS:#x})")
            lines.append(f"    addi t0, t0, %lo({POKE_SLOTS:#x})")
            lines.append(f"    li t3, {POKE_PAIRS}")
            lines.append("1:")
            lines.append("    lw t1, 0(t0)")
            lines.append("    beqz t1, 2f")
            lines.append("    lbu t2, 4(t0)")
            lines.append("    sb t2, 0(t1)")
            lines.append("    addi t0, t0, 8")
            lines.append("    addi t3, t3, -1")
            lines.append("    bnez t3, 1b")
            lines.append("2:")
            lines.append("    ret")
        elif name in ret_slots:
            slot = ret_slots[name]
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
            lines.append("    ret")
        else:
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def observe(machine, callback, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    if callback in ("wpa_cipher", "rsn_cipher"):
        # a1 is stack pointer; observe selector bytes at a0 instead
        sel = bytes(cpu.mem_read(a0, 4)) if a0 >= 0x400000 else b""
        machine.band_calls.append((callback, sel))
    elif callback == "wapi_parse_cb":
        # a2 is stack pointer; observe (a0, a1)
        machine.band_calls.append((callback, a0, a1 & 0xFF))
    elif callback == "wapi_post_cb":
        machine.band_calls.append((callback, a0, a1))
    elif callback in ("ic_ebuf_recycle_rx", "ieee80211_regdomain_chan_in_range",
                      "is_rsne_override_oui", "ieee80211_rsn_cipher_priority",
                      "ieee80211_better_rsn_pairwise_cipher", "osi_malloc_cb",
                      "mesh_cb_76", "mesh_cb_84", "mesh_cb_88", "mesh_cb_92",
                      "mesh_cb_96", "mesh_cb_100", "mesh_cb_80", "mesh_cb_104"):
        machine.band_calls.append((callback, a0))
    elif callback == "mesh_cb_8":
        machine.band_calls.append((callback, a0, a1))
    elif callback == "vendor_ie_cb":
        a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
        a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
        a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
        a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
        machine.band_calls.append((callback, a0, a1, a2, a3, a4, a5))
    elif callback in ("user_ie_cb", "poke_cb"):
        a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
        a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
        a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
        machine.band_calls.append((callback, a0, a1, a2, a3, a4))
    else:
        machine.band_calls.append((callback,))
