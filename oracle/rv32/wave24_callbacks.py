# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 24 (ieee80211_ftm.o)."""

CALLBACK_BASE = 0x29000
STUB_STRIDE = 64

RET_SLOT_BASE = 0x400900
RET_MAP = {
    "ftm_get_resp_session_for_peer": RET_SLOT_BASE + 0,
    "ftm_get_resp_session_by_cookie": RET_SLOT_BASE + 4,
    "ftm_initiator_negotiate_session": RET_SLOT_BASE + 8,
    "ieee80211_send_action": RET_SLOT_BASE + 12,
    "chm_get_current_channel": RET_SLOT_BASE + 16,
    "chm_get_home_channel": RET_SLOT_BASE + 20,
    "chm_get_band_from_chan": RET_SLOT_BASE + 24,
    "cnx_is_any_node_connected": RET_SLOT_BASE + 28,
    "cnx_is_any_node_connecting": RET_SLOT_BASE + 32,
    "ieee80211_sta_is_connected": RET_SLOT_BASE + 36,
    "ieee80211_regdomain_chan_in_range": RET_SLOT_BASE + 40,
    "ieee80211_getmgtframe": RET_SLOT_BASE + 44,
    "offchan_roc_req": RET_SLOT_BASE + 48,
    "ic_get_random": RET_SLOT_BASE + 52,
    "ic_get_default_sched": RET_SLOT_BASE + 56,
    "wifi_event_post": RET_SLOT_BASE + 60,
    "ftm_resp_get_burst_slot": RET_SLOT_BASE + 64,
    "ftm_resp_get_burst_inst_delay": RET_SLOT_BASE + 68,
    "ftm_add_resp_session": RET_SLOT_BASE + 72,
    "ftm_create_responder_session": RET_SLOT_BASE + 76,
    "ftm_validate_initiator_config": RET_SLOT_BASE + 80,
    "ftm_initiator_start_session": RET_SLOT_BASE + 84,
    "ftm_send_initial_resp": RET_SLOT_BASE + 88,
    "ftm_resp_allocate_para": RET_SLOT_BASE + 92,
    "ftm_parse_data": RET_SLOT_BASE + 96,
    "ftm_get_phy_comp": RET_SLOT_BASE + 100,
    "ftm_burst_dur_to_usec": RET_SLOT_BASE + 104,
    "ftm_is_initiator_supported": RET_SLOT_BASE + 108,
    "ftm_is_responder_supported": RET_SLOT_BASE + 112,
    "ftm_is_supported": RET_SLOT_BASE + 116,
    "ftm_get_estimated_dist": RET_SLOT_BASE + 120,
    "ftm_map_bw_param_to_phybw": RET_SLOT_BASE + 124,
    "osi_malloc_cb": RET_SLOT_BASE + 128,
    "osi_zalloc_cb": RET_SLOT_BASE + 132,
    "hal_get_tsf_time_lo": RET_SLOT_BASE + 136,
    "hal_get_tsf_time_hi": RET_SLOT_BASE + 140,
    "chm_set_snd_chan_val": RET_SLOT_BASE + 144,
    "ieee80211_post_hmac_tx": RET_SLOT_BASE + 148,
    "getmgtframe_frm_ptr": RET_SLOT_BASE + 152,
    "ftm_resp_get_burst_inst_delay_hi": RET_SLOT_BASE + 156,
    "ftm_create_responder_session_st": RET_SLOT_BASE + 160,
    "ftm_initiator_process_resp": RET_SLOT_BASE + 164,
}

CALLBACKS = (
    "wifi_log",
    "ieee80211_timer_process",
    "ftm_get_resp_session_for_peer",
    "ftm_get_resp_session_by_cookie",
    "ftm_free_resp_session",
    "ftm_initiator_session_abort",
    "ftm_initiator_session_end",
    "ftm_initiator_negotiate_session",
    "ieee80211_send_action",
    "chm_get_band_from_chan",
    "chm_get_current_channel",
    "chm_get_home_channel",
    "chm_set_current_channel",
    "chm_set_home_channel",
    "chm_set_snd_chan",
    "cnx_is_any_node_connected",
    "cnx_is_any_node_connecting",
    "hal_get_tsf_time",
    "ic_get_default_sched",
    "ic_get_random",
    "ic_register_ftm_callbacks",
    "ic_register_tx_cb",
    "ic_rx_disable_bssid_check",
    "ic_rx_enable_bssid_check",
    "ieee80211_getmgtframe",
    "ieee80211_post_hmac_tx",
    "ieee80211_recv_action_register",
    "ieee80211_regdomain_chan_in_range",
    "ieee80211_register_ftm_timer",
    "ieee80211_send_action_register",
    "ieee80211_sta_is_connected",
    "offchan_roc_req",
    "pm_wake_done",
    "pm_wake_up",
    "wifi_event_post",
    "wifi_get_macaddr",
    "ftm_resp_get_burst_slot",
    "ftm_resp_get_burst_inst_delay",
    "ftm_add_resp_session",
    "ftm_create_responder_session",
    "ftm_validate_initiator_config",
    "ftm_initiator_start_session",
    "ftm_send_initial_resp",
    "ftm_resp_allocate_para",
    "ftm_parse_data",
    "ftm_get_phy_comp",
    "ftm_burst_dur_to_usec",
    "ftm_is_initiator_supported",
    "ftm_is_responder_supported",
    "ftm_is_supported",
    "ftm_get_estimated_dist",
    "ftm_map_bw_param_to_phybw",
    "ftm_initiator_post_event",
    "ftm_initiator_cleanup",
    "ftm_responder_cleanup",
    "ftm_initiator_process_resp",
    "ftm_initiator_offchan_negotiate_sess",
    "ftm_record_t1t4_cb",
    "ftm_record_t2t3_cb",
    "ftm_set_t1t4_cb",
    "ftm_send_request",
    "ftm_request_timeout",
    "ftm_send_msmt_pkt",
    "ftm_session_timeout",
    "ieee80211_ftm_request_txcb",
    "ieee80211_ftm_measurement_txcb",
    "public_send_action_ftm_req",
    "public_recv_action_ftm_req",
    "public_send_action_ftm_resp",
    "public_recv_action_ftm_resp",
    "osi_malloc_cb",
    "osi_zalloc_cb",
    "osi_free_cb",
    "osi_timer_setfn_cb",
    "osi_timer_arm_cb",
    "osi_timer_disarm_cb",
    "osi_timer_done_cb",
    "osi_mutex_lock_cb",
    "osi_mutex_unlock_cb",
    "__divdi3",
    "__moddi3",
    "__udivdi3",
    "__umoddi3",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + INDEX[name] * STUB_STRIDE


def stub_asm(selected):
    lines = [".section .wave24_callbacks, \"ax\"", ".option norelax"]
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".globl {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f".Lcb_{name}:")
        if name in ("__divdi3", "__moddi3", "__udivdi3", "__umoddi3"):
            lines.append("  ret")
        elif name == "hal_get_tsf_time":
            lines.append(f"  li t0, {RET_MAP['hal_get_tsf_time_lo']:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  lw a1, 4(t0)")
            lines.append("  ret")
        elif name == "ftm_resp_get_burst_inst_delay":
            lines.append(f"  li t0, {RET_MAP['ftm_resp_get_burst_inst_delay']:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append(f"  li t0, {RET_MAP['ftm_resp_get_burst_inst_delay_hi']:#x}")
            lines.append("  lw a1, 0(t0)")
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
    if name in ("__divdi3", "__moddi3", "__udivdi3", "__umoddi3"):
        u = (a1 << 32) | a0
        v = (a3 << 32) | a2
        if v == 0:
            res = 0
        elif name in ("__udivdi3", "__umoddi3"):
            res = (u // v) if name == "__udivdi3" else (u % v)
        else:
            su = u - (1 << 64) if u >= (1 << 63) else u
            sv = v - (1 << 64) if v >= (1 << 63) else v
            q = int(su / sv) if abs(su) < (1 << 52) else ((abs(su) // abs(sv)) * (-1 if (su < 0) ^ (sv < 0) else 1))
            res = (q if name == "__divdi3" else (su - q * sv)) & ((1 << 64) - 1)
        cpu.reg_write(rv.UC_RISCV_REG_A0, res & 0xffffffff)
        cpu.reg_write(rv.UC_RISCV_REG_A1, (res >> 32) & 0xffffffff)
        return
    if name == "wifi_log":
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "ieee80211_send_action":
        extra = bytes(cpu.mem_read(a3, 16)) if a3 >= 0x1000 else a3
        machine.band_calls.append((name, a0, a1, a2, extra))
    elif name == "ieee80211_getmgtframe":
        machine.band_calls.append((name, a1, a2))
        if a0:
            frm = cpu.mem_read(RET_MAP["getmgtframe_frm_ptr"], 4)
            cpu.mem_write(a0, bytes(frm))
    elif name == "wifi_get_macaddr":
        machine.band_calls.append((name, a0))
        if a1:
            cpu.mem_write(a1, b"\xaa\xbb\xcc\xdd\xee\x01")
    elif name == "ftm_create_responder_session":
        mac = bytes(cpu.mem_read(a1, 6)) if a1 else b""
        machine.band_calls.append((name, mac, a2))
        if a0:
            st = int.from_bytes(cpu.mem_read(RET_MAP["ftm_create_responder_session_st"], 4), "little")
            cpu.mem_write(a0, bytes([st & 0xff]))
    elif name == "ftm_resp_get_burst_slot":
        machine.band_calls.append((name,))
        if a0:
            cpu.mem_write(a0, b"\x01")
    elif name in ("ieee80211_timer_process",
                  "osi_timer_setfn_cb", "osi_timer_arm_cb",
                  "ieee80211_send_action_register",
                  "ieee80211_recv_action_register", "ic_register_tx_cb",
                  "ic_register_ftm_callbacks"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("chm_set_current_channel", "chm_set_home_channel"):
        ch = bytes(cpu.mem_read(a0, 2)) if a0 else b""
        machine.band_calls.append((name, ch))
    elif name in ("ftm_initiator_start_session", "ftm_burst_dur_to_usec",
                  "ieee80211_post_hmac_tx", "ic_rx_disable_bssid_check",
                  "ic_rx_enable_bssid_check", "ftm_initiator_post_event",
                  "ftm_get_resp_session_by_cookie", "ftm_free_resp_session",
                  "ftm_initiator_session_abort", "ftm_initiator_negotiate_session",
                  "osi_free_cb", "osi_timer_disarm_cb", "osi_timer_done_cb",
                  "osi_malloc_cb", "osi_zalloc_cb", "chm_get_band_from_chan",
                  "ieee80211_regdomain_chan_in_range"):
        if name == "ftm_get_resp_session_by_cookie":
            slot = RET_MAP["ftm_get_resp_session_by_cookie"]
            val = int.from_bytes(cpu.mem_read(slot, 4), "little")
            if val in (1, 2):
                cpu.mem_write(slot, (val - 1).to_bytes(4, "little"))
        machine.band_calls.append((name, a0))
    elif name == "ftm_initiator_process_resp":
        machine.band_calls.append((name, a0, a1))
    elif name == "ftm_resp_get_burst_inst_delay":
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("ieee80211_sta_is_connected", "cnx_is_any_node_connected",
                  "cnx_is_any_node_connecting", "ftm_is_responder_supported",
                  "ic_get_default_sched"):
        machine.band_calls.append((name,))
    elif name == "wifi_event_post":
        payload = bytes(cpu.mem_read(a1, min(a2, 64))) if a1 and a2 else b""
        machine.band_calls.append((name, a0, a2, payload))
    elif name == "offchan_roc_req":
        req = bytes(cpu.mem_read(a0, 36)) if a0 else b""
        machine.band_calls.append((name, a1, req))
    elif name == "chm_set_snd_chan":
        ch = bytes(cpu.mem_read(a0, 2)) if a0 else b""
        machine.band_calls.append((name, ch))
        if a0:
            val = int.from_bytes(cpu.mem_read(RET_MAP["chm_set_snd_chan_val"], 4), "little")
            cpu.mem_write(a0 + 1, bytes([val & 0xff]))
    elif name == "ftm_get_resp_session_by_cookie":
        machine.band_calls.append((name, a0))
        slot = RET_MAP["ftm_get_resp_session_by_cookie"]
        val = int.from_bytes(cpu.mem_read(slot, 4), "little")
        if val in (1, 2):
            cpu.mem_write(slot, (val - 1).to_bytes(4, "little"))
    elif name == "ftm_get_phy_comp":
        ch = bytes(cpu.mem_read(a1, 2)) if a1 else b""
        machine.band_calls.append((name, a0, ch, a2))
    elif name in ("ftm_get_resp_session_for_peer",):
        mac = bytes(cpu.mem_read(a0, 6)) if a0 else b""
        machine.band_calls.append((name, mac))
    elif name in ("ftm_get_resp_session_by_cookie", "ftm_free_resp_session",
                  "ftm_initiator_session_abort", "ftm_initiator_negotiate_session",
                  "osi_free_cb", "osi_timer_disarm_cb", "osi_timer_done_cb",
                  "osi_malloc_cb", "osi_zalloc_cb", "chm_get_band_from_chan",
                  "ieee80211_regdomain_chan_in_range", "ftm_initiator_post_event"):
        machine.band_calls.append((name, a0))
    elif name in ("ftm_initiator_session_end", "ftm_initiator_cleanup",
                  "ftm_responder_cleanup", "chm_get_current_channel",
                  "chm_get_home_channel",
                  "pm_wake_up", "pm_wake_done", "ic_rx_enable_bssid_check",
                  "ic_rx_disable_bssid_check"):
        machine.band_calls.append((name,))
    elif name == "hal_get_tsf_time":
        machine.band_calls.append((name, a0))  # a0: the TSF timer index
    else:
        machine.band_calls.append((name, a0, a1, a2))
