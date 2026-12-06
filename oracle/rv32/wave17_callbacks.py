# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 17 (ieee80211_crypto.o)."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 80

RET_SLOT_BASE = 0x4008C0
ZALLOC_RET = RET_SLOT_BASE + 0
ENCAP_RET = RET_SLOT_BASE + 4
DECAP_RET = RET_SLOT_BASE + 8
ACTIVE_KID_RET = RET_SLOT_BASE + 12
IGTK_PTR_RET = RET_SLOT_BASE + 16
CMAC_RET = RET_SLOT_BASE + 20
GMAC_RET = RET_SLOT_BASE + 24

CALLBACKS = (
    "cipher_encap_cb",
    "cipher_decap_cb",
    "ieee80211w_get_active_igtk_key_id",
    "ieee80211w_get_igtk_from_keyidx",
    "wpa_cmac_cb",
    "wpa_gmac_cb",
    "osi_zalloc_cb",
    "osi_free_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave17_callbacks,"ax"']
    ret_slots = {
        "cipher_encap_cb": ENCAP_RET,
        "cipher_decap_cb": DECAP_RET,
        "ieee80211w_get_active_igtk_key_id": ACTIVE_KID_RET,
        "ieee80211w_get_igtk_from_keyidx": IGTK_PTR_RET,
    }
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w17cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "osi_zalloc_cb":
            # Zero a0 bytes of returned buffer if non-NULL (matches real zalloc!)
            lines.append(f"    lui t0, %hi({ZALLOC_RET:#x})")
            lines.append(f"    lw t0, %lo({ZALLOC_RET:#x})(t0)")
            lines.append("    beqz t0, 2f")
            lines.append("    mv t1, t0")
            lines.append("    add t2, t0, a0")
            lines.append("1:")
            lines.append("    bgeu t1, t2, 2f")
            lines.append("    sb zero, 0(t1)")
            lines.append("    addi t1, t1, 1")
            lines.append("    j 1b")
            lines.append("2:")
            lines.append("    mv a0, t0")
            lines.append("    ret")
        elif name == "wpa_cmac_cb":
            # Write deterministic 16-byte MIC into a3, return CMAC_RET
            lines.append("    li t0, 0x44332211")
            lines.append("    sw t0, 0(a3)")
            lines.append("    li t0, 0x88776655")
            lines.append("    sw t0, 4(a3)")
            lines.append("    li t0, 0xccbb0099")
            lines.append("    sw t0, 8(a3)")
            lines.append("    li t0, 0xffeedd00")
            lines.append("    sw t0, 12(a3)")
            lines.append(f"    lui a0, %hi({CMAC_RET:#x})")
            lines.append(f"    lw a0, %lo({CMAC_RET:#x})(a0)")
            lines.append("    ret")
        elif name == "wpa_gmac_cb":
            # Write deterministic 16-byte MIC into a6, return GMAC_RET
            lines.append("    li t0, 0x10203040")
            lines.append("    sw t0, 0(a6)")
            lines.append("    li t0, 0x50607080")
            lines.append("    sw t0, 4(a6)")
            lines.append("    li t0, 0x90a0b0c0")
            lines.append("    sw t0, 8(a6)")
            lines.append("    li t0, 0xd0e0f001")
            lines.append("    sw t0, 12(a6)")
            lines.append(f"    lui a0, %hi({GMAC_RET:#x})")
            lines.append(f"    lw a0, %lo({GMAC_RET:#x})(a0)")
            lines.append("    ret")
        elif name in ret_slots:
            slot = ret_slots[name]
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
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
    if name in ("cipher_encap_cb", "cipher_decap_cb"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "ieee80211w_get_active_igtk_key_id":
        machine.band_calls.append((name, a0))
    elif name == "ieee80211w_get_igtk_from_keyidx":
        machine.band_calls.append((name, a0, a1))
    elif name == "wpa_cmac_cb":
        aad = bytes(cpu.mem_read(a1, min(a2, 256))) if a1 else None
        machine.band_calls.append((name, a0, aad, a2))
    elif name == "wpa_gmac_cb":
        nonce = bytes(cpu.mem_read(a2, a3)) if a2 and a3 <= 32 else None
        aad = bytes(cpu.mem_read(a4, min(a5, 256))) if a4 else None
        machine.band_calls.append((name, a0, a1, nonce, a3, aad, a5))
    else:
        machine.band_calls.append((name, a0))
