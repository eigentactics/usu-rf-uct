# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 25 (ieee80211_ht.o)."""

CALLBACK_BASE = 0x2a000
STUB_STRIDE = 64

RET_SLOT_BASE = 0x400980
RET_MAP = {
    "ieee80211_add_htcap_body": RET_SLOT_BASE + 0,
    "ieee80211_add_htinfo_body": RET_SLOT_BASE + 4,
    "ieee80211_mgmt_output": RET_SLOT_BASE + 8,
    "ieee80211_send_action": RET_SLOT_BASE + 12,
    "ieee80211_output": RET_SLOT_BASE + 16,
    "ieee80211_get_robustmgtframe": RET_SLOT_BASE + 20,
    "ic_ebuf_alloc": RET_SLOT_BASE + 24,
    "cnx_node_search": RET_SLOT_BASE + 28,
    "chm_get_current_band": RET_SLOT_BASE + 32,
    "chm_get_home_channel": RET_SLOT_BASE + 36,
    "ieee80211_phy_type_get": RET_SLOT_BASE + 40,
    "ieee80211_is_40mhz_valid_bw": RET_SLOT_BASE + 44,
    "ieee80211_has_ht40_bss": RET_SLOT_BASE + 48,
    "ampdu_alloc_rx_ba_index": RET_SLOT_BASE + 52,
    "ampdu_rx_start": RET_SLOT_BASE + 56,
    "addba_get_rap_from_private": RET_SLOT_BASE + 60,
    "osi_malloc_cb": RET_SLOT_BASE + 64,
    "osi_zalloc_cb": RET_SLOT_BASE + 68,
    "ht_action_output": RET_SLOT_BASE + 72,
    "ieee80211_ampdu_start_age_timer": RET_SLOT_BASE + 76,
    "ieee80211_ampdu_enable": RET_SLOT_BASE + 80,
    "ieee80211_ampdu_reorder": RET_SLOT_BASE + 84,
    "ieee80211_ampdu_age_bss": RET_SLOT_BASE + 88,
    "chm_set_snd_chan_val": RET_SLOT_BASE + 92,
    "addba_get_rap_out": RET_SLOT_BASE + 96,
    "osi_zalloc_cb2": RET_SLOT_BASE + 100,
    "ampdu_rx_start_2": RET_SLOT_BASE + 104,
    "decap1_len": RET_SLOT_BASE + 108,
    "ieee80211_decap1": RET_SLOT_BASE + 112,
}

CALLBACKS = (
    "wifi_log",
    "ieee80211_timer_process",
    "ieee80211_send_action",
    "ieee80211_send_action_register",
    "ieee80211_recv_action_register",
    "ieee80211_set_tx_desc",
    "ieee80211_mgmt_output",
    "ieee80211_output",
    "ieee80211_get_robustmgtframe",
    "ieee80211_phy_init",
    "ieee80211_phy_type_get",
    "ieee80211_set_phy_bw",
    "ieee80211_is_40mhz_valid_bw",
    "ieee80211_max_bandwidth_negotiation_process",
    "chm_get_current_band",
    "chm_get_home_channel",
    "chm_set_current_channel",
    "chm_set_home_channel",
    "chm_set_snd_chan",
    "cnx_node_search",
    "hal_ba_session_restore_by_hw_index",
    "ic_add_rx_ba",
    "ic_ampdu_op",
    "ic_del_rx_ba",
    "ic_ebuf_alloc",
    "ic_ebuf_recycle_rx",
    "ic_register_tx_cb",
    "ic_reset_rx_ba",
    "ic_set_sta",
    "ic_update_trc_params",
    "sta_input",
    "sta_rxcb",
    "ap_rxcb",
    "net80211_hostap_input_cb",
    # Same-member helpers
    "ampdu_tx_stop",
    "ampdu_rx_stop",
    "ampdu_rx_start",
    "ampdu_dispatch",
    "ampdu_dispatch_movement",
    "ampdu_dispatch_as_many_as_possible",
    "ampdu_dispatch_all",
    "ampdu_dispatch_upto",
    "ampdu_free_rx_ba_index",
    "ampdu_alloc_rx_ba_index",
    "ampdu_process_multicast_address_qos_frame",
    "addba_stop_timeout",
    "addba_timeout",
    "addba_get_rap_from_private",
    "addba_response_txcb",
    "ieee80211_ampdu_timeout",
    "ieee80211_ampdu_start_age_timer",
    "ieee80211_ampdu_stop_age_timer",
    "ieee80211_ampdu_age_bss",
    "ieee80211_ampdu_enable",
    "ieee80211_ampdu_reorder",
    "ieee80211_ampdu_request",
    "ieee80211_add_htcap_body",
    "ieee80211_add_htinfo_body",
    "ieee80211_has_ht40_bss",
    "ieee80211_ht_updateparams",
    "ieee80211_ht_updatehtcap",
    "ieee80211_update_channel",
    "ieee80211_decap1",
    "ieee80211_parse_htcap",
    "ieee80211_process_bar_info",
    "ieee80211_ht_node_cleanup",
    "ieee80211_ht_attach",
    "ieee80211_ht_deattach",
    "ht_action_output",
    "ht_send_action_ba_addba",
    "ht_send_action_ba_delba",
    "ht_recv_action_ba_addba_request",
    "ht_recv_action_ba_addba_response",
    "ht_recv_action_ba_delba",
    "public_recv_action_ht2040_coex",
    "hostap_ht_operation_update",
    # OSI callbacks
    "osi_malloc_cb",
    "osi_zalloc_cb",
    "osi_free_cb",
    "osi_timer_setfn_cb",
    "osi_timer_arm_cb",
    "osi_timer_disarm_cb",
    "osi_timer_done_cb",
    "osi_enter_critical_cb",
    "osi_exit_critical_cb",
    "osi_cb416",
    "sta_rxcb_fn",
    "ap_rxcb_fn",
    "__ctzsi2",
)

CLONE_ALIASES = {
    "ieee80211_ampdu_stop_age_timer": "ieee80211_ampdu_stop_age_timer.isra.0",
    "ampdu_rx_stop": "ampdu_rx_stop.constprop.0",
    "ampdu_rx_start": "ampdu_rx_start.constprop.0",
    "ieee80211_ampdu_age_bss": "ieee80211_ampdu_age_bss.isra.0",
}

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + INDEX[name] * STUB_STRIDE


def stub_asm(selected):
    lines = [".section .wave25_callbacks, \"ax\"", ".option norelax"]
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".globl {name}")
            lines.append(f"{name}:")
            if name in CLONE_ALIASES:
                alias = CLONE_ALIASES[name]
                lines.append(f".globl {alias}")
                lines.append(f"{alias}:")
        else:
            lines.append(f".Lcb_{name}:")
        if name == "__ctzsi2":
            lines.append("  ret")
        elif name in RET_MAP:
            lines.append(f"  li t0, {RET_MAP[name]:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        else:
            lines.append("  li a0, 0")
            lines.append("  ret")
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)
    a4 = cpu.reg_read(rv.UC_RISCV_REG_A4)
    a5 = cpu.reg_read(rv.UC_RISCV_REG_A5)
    if name == "__ctzsi2":
        v = a0 & 0xffffffff
        c = 32 if v == 0 else (v & -v).bit_length() - 1
        cpu.reg_write(rv.UC_RISCV_REG_A0, c)
        return
    if name == "wifi_log":
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "ieee80211_send_action":
        sz = 6 if a2 == 2 else 10
        extra = bytes(cpu.mem_read(a3, sz)) if a3 >= 0x1000 else a3
        machine.band_calls.append((name, a0, a1, a2, extra))
    elif name == "addba_get_rap_from_private":
        if a2 >= 0x1000:
            val = bytes(cpu.mem_read(RET_MAP["addba_get_rap_out"], 4))
            cpu.mem_write(a2, val)
        machine.band_calls.append((name, a0, a1))
    elif name == "osi_zalloc_cb":
        machine.band_calls.append((name, a0))
        if a0 != 40 and a0 != 120:
            val2 = bytes(cpu.mem_read(RET_MAP["osi_zalloc_cb2"], 4))
            cpu.mem_write(RET_MAP["osi_zalloc_cb"], val2)
    elif name == "ampdu_rx_start":
        machine.band_calls.append((name, a0, a1, a2, a3))
        if sum(1 for c in machine.band_calls if c[0] == "ampdu_rx_start") >= 2:
            val2 = bytes(cpu.mem_read(RET_MAP["ampdu_rx_start_2"], 4))
            cpu.mem_write(RET_MAP["ampdu_rx_start"], val2)
    elif name == "ieee80211_decap1":
        if a1 >= 0x1000:
            val = bytes(cpu.mem_read(RET_MAP["decap1_len"], 4))
            cpu.mem_write(a1, val)
        machine.band_calls.append((name, a0))
    elif name in ("chm_set_home_channel", "chm_set_current_channel"):
        ch = bytes(cpu.mem_read(a0, 2)) if a0 >= 0x1000 else a0
        machine.band_calls.append((name, ch))
    elif name == "ieee80211_ampdu_age_bss":
        val = int.from_bytes(cpu.mem_read(a0, 4), "little") if a0 >= 0x1000 else 0x927c0
        if a1 >= 0x1000:
            cpu.mem_write(a1, val.to_bytes(4, "little"))
        machine.band_calls.append((name, a0))
    elif name == "hal_ba_session_restore_by_hw_index":
        v1 = int.from_bytes(cpu.mem_read(a1, 4), "little") if a1 >= 0x1000 else a1
        v2 = int.from_bytes(cpu.mem_read(a2, 4), "little") if a2 >= 0x1000 else a2
        v3 = int.from_bytes(cpu.mem_read(a3, 4), "little") if a3 >= 0x1000 else a3
        machine.band_calls.append((name, a0, v1, v2, v3))
    elif name == "ieee80211_get_robustmgtframe":
        if a0 >= 0x1000:
            cpu.mem_write(a0, (arena + 0x2000).to_bytes(4, "little"))
        machine.band_calls.append((name, a1, a2, a3))
    elif name == "ic_add_rx_ba":
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5))
    elif name in ("ieee80211_set_tx_desc", "ic_ampdu_op"):
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name == "net80211_hostap_input_cb":
        # net80211_funcs+132 is hostap_input(vap, eb, rssi, rxarg, node): retail
        # ampdu_dispatch passes the node in a4 (arity sweep, verifier-audit-02/arity).
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name in ("sta_input", "ic_reset_rx_ba", "ic_update_trc_params"):
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name == "ampdu_dispatch_upto":
        machine.band_calls.append((name, a0, a1, a2))
        if a1 >= 0x1000:
            cpu.mem_write(a1 + 12, (a2 & 0xfff).to_bytes(2, "little"))
    elif name in ("ieee80211_timer_process", "ieee80211_mgmt_output",
                  "osi_timer_setfn_cb", "osi_timer_arm_cb",
                  "ieee80211_send_action_register", "ieee80211_recv_action_register",
                  "ic_register_tx_cb", "ieee80211_process_bar_info",
                  "ieee80211_set_phy_bw", "ieee80211_phy_init",
                  "ic_ebuf_alloc", "ieee80211_output",
                  "sta_rxcb_fn", "ap_rxcb_fn"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("ampdu_tx_stop", "ampdu_rx_stop", "ampdu_dispatch",
                  "ampdu_dispatch_movement", "ampdu_dispatch_as_many_as_possible",
                  "ampdu_dispatch_all", "ampdu_process_multicast_address_qos_frame",
                  "ieee80211_add_htcap_body", "ieee80211_add_htinfo_body",
                  "ht_action_output", "ieee80211_ampdu_request",
                  "ieee80211_parse_htcap", "osi_cb416", "ic_set_sta"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("osi_timer_disarm_cb", "osi_timer_done_cb", "osi_free_cb",
                  "osi_malloc_cb", "ic_ebuf_recycle_rx",
                  "ieee80211_ampdu_start_age_timer", "addba_stop_timeout",
                  "ampdu_free_rx_ba_index", "ic_del_rx_ba", "ampdu_alloc_rx_ba_index",
                  "ieee80211_ht_node_cleanup", "ieee80211_update_channel",
                  "cnx_node_search", "ieee80211_is_40mhz_valid_bw",
                  "ieee80211_ht_attach", "ieee80211_ht_deattach",
                  "ieee80211_phy_type_get", "chm_set_snd_chan",
                  "ieee80211_max_bandwidth_negotiation_process"):
        machine.band_calls.append((name, a0))
    elif name in ("ieee80211_ampdu_stop_age_timer", "chm_get_current_band",
                  "chm_get_home_channel", "ieee80211_has_ht40_bss"):
        machine.band_calls.append((name,))
    else:
        machine.band_calls.append((name, a0, a1, a2))
