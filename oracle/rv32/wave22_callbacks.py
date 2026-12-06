# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 22 (ieee80211_scan.o)."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 64

RET_SLOT_BASE = 0x4008C0
TX_IDLE_RET = RET_SLOT_BASE + 0
PM_OFFCHAN_RET = RET_SLOT_BASE + 4
OWE_DATA_RET = RET_SLOT_BASE + 8
NVS_SET_RET = RET_SLOT_BASE + 12
NVS_COMMIT_RET = RET_SLOT_BASE + 16
CHM_IDX_RET0 = RET_SLOT_BASE + 20
CHM_IDX_RET1 = RET_SLOT_BASE + 24
CHM_IDX_CNT = RET_SLOT_BASE + 28
SET_DEF_RET = RET_SLOT_BASE + 32
CUR_CH_RET = RET_SLOT_BASE + 36
CHM_INFO_RET = RET_SLOT_BASE + 40
REG_ACTIVE_RET = RET_SLOT_BASE + 44
REG_INRANGE_RET = RET_SLOT_BASE + 48
CHM_LOCK_RET = RET_SLOT_BASE + 52
HOME_CH_RET = RET_SLOT_BASE + 56
PM_OPEN_RET = RET_SLOT_BASE + 60
PM_WAIT_RET = RET_SLOT_BASE + 64
PM_FORCE_RET = RET_SLOT_BASE + 68
PM_COEX_RET = RET_SLOT_BASE + 72
CHECK_BSS_RET = RET_SLOT_BASE + 76
CNX_RC_RET = RET_SLOT_BASE + 80
CNX_BL_RET = RET_SLOT_BASE + 84
PARSE_RSN_RET = RET_SLOT_BASE + 88
PARSE_WPA_RET = RET_SLOT_BASE + 92
PARSE_WAPI_RET = RET_SLOT_BASE + 96
CHECK_HID_RET = RET_SLOT_BASE + 100
OWE_OPCL_RET = RET_SLOT_BASE + 104
STA_PWD_RET = RET_SLOT_BASE + 108
AUTH_STR_RET = RET_SLOT_BASE + 112
CIPHER_NAME_RET = RET_SLOT_BASE + 116
OWE_PREF_RET = RET_SLOT_BASE + 120
AUTH_STR_RET1 = RET_SLOT_BASE + 124
AUTH_STR_CNT = RET_SLOT_BASE + 128
WEP_KEY_RET = RET_SLOT_BASE + 132
WEP_LEN_OUT = RET_SLOT_BASE + 136
RSN_EXT_RET = RET_SLOT_BASE + 140
RSN_EXT_B32 = RET_SLOT_BASE + 144
PARSE_RSN_B124 = RET_SLOT_BASE + 148
SCAN_PROBE_RET_TAG = RET_SLOT_BASE + 152
WIFI_MAC_RET = RET_SLOT_BASE + 156
PROBE_RET0 = RET_SLOT_BASE + 160
PROBE_RET1 = RET_SLOT_BASE + 164
PROBE_RET_CNT = RET_SLOT_BASE + 168
SCAN_PROBE_RET_MAGIC = 0x51A0BEE5
# Optional per-call results for pm_is_force_return_home_chan, used only when
# PM_FORCE_SEQ_TAG holds PM_FORCE_SEQ_MAGIC (the arena is otherwise random):
# byte k of PM_FORCE_SEQ holds (result of call k) + 1, and a zero byte falls
# back to PM_FORCE_RET. Kept clear of the NVS image at ARENA + 0x900.
PM_FORCE_SEQ_TAG = 0x403E00
PM_FORCE_SEQ = PM_FORCE_SEQ_TAG + 4
PM_FORCE_SEQ_MAGIC = 0x5E0F0BCE

CALLBACKS = (
    # Direct external / same-member callees for Wave 22a
    "ieee80211_timer_process",
    "wifi_log",
    "scan_next_channel",
    "scan_enter_oper_channel_handler",
    "scan_pm_offchan",
    "ppCheckTxIdle",
    "scan_start",
    "pm_offchan_ready_or_defer",
    "scan_set_global_scan_times",
    "sta_get_owe_data",
    "wifi_nvs_set",
    "wifi_nvs_commit",
    "chm_get_channel_index",
    "scan_set_default_params",
    "ic_tx_pkt",
    "ic_ebuf_recycle_tx",
    "scan_set_max_offchan_duration",
    # Wave 22b callees
    "chm_get_current_channel",
    "chm_cancel_op",
    "scan_reset_offchan_duration",
    "scan_reset_default_app_params",
    "scan_enter_oper_channel",
    "scan_inter_channel_timeout",
    "chm_get_chan_info",
    "ieee80211_regdomain_is_active_scan",
    "scan_send_probe",
    "chm_acquire_lock",
    "wifi_gpio_debug",
    "scan_done",
    "scan_start_handler",
    "wifi_set_rx_policy",
    "clear_bss_queue",
    "free_bss_info",
    "scan_inter_channel_timeout_process",
    "wifi_get_macaddr",
    "ieee80211_send_probereq",
    # Wave 22c callees (first 4)
    "pm_offchan_is_waiting",
    "pm_offchan_execute_ready_cb",
    "chm_return_home_channel",
    "chm_release_lock",
    "pm_on_channel",
    "wifi_scan_restore_random_mac",
    "wifi_event_post",
    "scan_build_chan_list",
    "scan_flush_all_tx_buf",
    "ieee80211_regdomain_chan_in_range",
    "chm_get_home_channel",
    "pm_on_coex_schm_status_config",
    "pm_on_coex_schm_process_restart",
    "chm_start_op",
    "scan_op_start",
    "scan_op_end",
    "scan_owe_pref_chan",
    "pm_is_open",
    "check_bss_queue",
    "cnx_rc_search",
    "pm_is_force_return_home_chan",
    "sta_reset_beacon_timeout",
    "pm_coex_customized_wifi_time_slice",
    "pm_coex_update_wifi_time_slice_state",
    # Wave 22c scan_profile_check callees
    "scan_parse_owe_opclass_chan",
    "scan_add_owe_channel",
    "scan_check_hidden",
    "scan_reset_cipher_and_akm",
    "ieee80211_parse_rsn",
    "ieee80211_parse_wpa",
    "ieee80211_parse_wapi",
    "ieee80211_cipher_name",
    "wifi_sta_get_prof_password",
    "cnx_get_authtype_strength",
    "cnx_check_bssid_in_blacklist",
    # Function pointer stubs (indirect calls)
    "osi_timer_done_cb",
    "osi_timer_disarm_cb",
    "osi_timer_arm_cb",
    "osi_timer_setfn_cb",
    "osi_lock_cb",
    "osi_unlock_cb",
    "osi_gettime_cb",
    "osi_zalloc_cb",
    "osi_free_cb",
    "offchan_user_cb",
    "scan_done_cb",
    "osi_coex_en_cb",
    "osi_coex_slice_cb",
    "osi_get_time_us_cb",
    "wpa_wep_cb",
    "wpa_rsn_ext_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + INDEX[name] * STUB_STRIDE


def stub_asm(selected):
    lines = [".section .wave22_callbacks, \"ax\"", ".option norelax"]
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".globl {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f".Lcb_{name}:")
        if name == "ppCheckTxIdle":
            lines.append(f"  li t0, {TX_IDLE_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "pm_offchan_ready_or_defer":
            lines.append(f"  li t0, {PM_OFFCHAN_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "sta_get_owe_data":
            lines.append(f"  li t0, {OWE_DATA_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "wifi_nvs_set":
            lines.append(f"  li t0, {NVS_SET_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "wifi_nvs_commit":
            lines.append(f"  li t0, {NVS_COMMIT_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "chm_get_channel_index":
            # Returns CHM_IDX_RET0 on 1st call, CHM_IDX_RET1 on subsequent calls
            lines.append(f"  li t0, {CHM_IDX_CNT:#x}")
            lines.append("  lw t1, 0(t0)")
            lines.append("  addi t2, t1, 1")
            lines.append("  sw t2, 0(t0)")
            lines.append("  bnez t1, 1f")
            lines.append(f"  li t0, {CHM_IDX_RET0:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
            lines.append("1:")
            lines.append(f"  li t0, {CHM_IDX_RET1:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "scan_set_default_params":
            lines.append(f"  li t0, {SET_DEF_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "chm_get_current_channel":
            lines.append(f"  li t0, {CUR_CH_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "chm_get_chan_info":
            lines.append(f"  li t0, {CHM_INFO_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "ieee80211_regdomain_is_active_scan":
            lines.append(f"  li t0, {REG_ACTIVE_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "chm_acquire_lock":
            lines.append(f"  li t0, {CHM_LOCK_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "scan_pm_offchan":
            lines.append(f"  li t0, {PM_OFFCHAN_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "pm_offchan_is_waiting":
            lines.append(f"  li t0, {PM_WAIT_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "ieee80211_regdomain_chan_in_range":
            lines.append(f"  li t0, {REG_INRANGE_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "chm_get_home_channel":
            lines.append(f"  li t0, {HOME_CH_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "osi_coex_en_cb":
            lines.append(f"  li t0, {PM_COEX_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "osi_coex_slice_cb":
            lines.append("  li a0, 15")
            lines.append("  ret")
        elif name == "osi_get_time_us_cb":
            lines.append("  li a0, 0x12345")
            lines.append("  li a1, 0x67")
            lines.append("  ret")
        elif name == "scan_owe_pref_chan":
            lines.append(f"  li t0, {OWE_PREF_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "pm_is_open":
            lines.append(f"  li t0, {PM_OPEN_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "check_bss_queue":
            lines.append(f"  li t0, {CHECK_BSS_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "cnx_rc_search":
            lines.append(f"  li t0, {CNX_RC_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "pm_is_force_return_home_chan":
            lines.append(f"  li t0, {PM_FORCE_SEQ_TAG:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append(f"  li t2, {PM_FORCE_SEQ_MAGIC:#x}")
            lines.append("  bne a0, t2, 1f")
            lines.append("  lw a1, 4(t0)")
            lines.append("  beqz a1, 1f")
            lines.append("  andi a0, a1, 0xff")
            lines.append("  addi a0, a0, -1")
            lines.append("  srli a1, a1, 8")
            lines.append("  sw a1, 4(t0)")
            lines.append("  ret")
            lines.append("1:")
            lines.append(f"  li t0, {PM_FORCE_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "scan_parse_owe_opclass_chan":
            lines.append(f"  li t0, {OWE_OPCL_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  beqz a0, 1f")
            lines.append("  li t1, 6")
            lines.append("  sb t1, 0(a2)")
            lines.append("1:")
            lines.append("  ret")
        elif name == "scan_check_hidden":
            lines.append(f"  li t0, {CHECK_HID_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "ieee80211_parse_rsn":
            lines.append(f"  li t0, {PARSE_RSN_B124:#x}")
            lines.append("  lw t1, 0(t0)")
            lines.append("  beqz t1, 1f")
            lines.append("  sb t1, 124(a0)")
            lines.append("1:")
            lines.append(f"  li t0, {PARSE_RSN_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "ieee80211_parse_wpa":
            lines.append(f"  li t0, {PARSE_WPA_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "ieee80211_parse_wapi":
            lines.append(f"  li t0, {PARSE_WAPI_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "ieee80211_cipher_name":
            lines.append(f"  li t0, {CIPHER_NAME_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "wifi_sta_get_prof_password":
            lines.append(f"  li t0, {STA_PWD_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "cnx_get_authtype_strength":
            lines.append(f"  li t0, {AUTH_STR_CNT:#x}")
            lines.append("  lw t1, 0(t0)")
            lines.append("  addi t2, t1, 1")
            lines.append("  sw t2, 0(t0)")
            lines.append("  bnez t1, 1f")
            lines.append(f"  li t0, {AUTH_STR_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
            lines.append("1:")
            lines.append(f"  li t0, {AUTH_STR_RET1:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "cnx_check_bssid_in_blacklist":
            lines.append(f"  li t0, {CNX_BL_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "wifi_get_macaddr":
            lines.append(f"  li t0, {SCAN_PROBE_RET_TAG:#x}")
            lines.append("  lw t1, 0(t0)")
            lines.append(f"  li t2, {SCAN_PROBE_RET_MAGIC:#x}")
            lines.append("  bne t1, t2, 1f")
            lines.append("  lw a0, 4(t0)")
            lines.append("  ret")
            lines.append("1:")
            lines.append("  li a0, 0")
            lines.append("  ret")
        elif name == "ieee80211_send_probereq":
            lines.append(f"  li t0, {SCAN_PROBE_RET_TAG:#x}")
            lines.append("  lw t1, 0(t0)")
            lines.append(f"  li t2, {SCAN_PROBE_RET_MAGIC:#x}")
            lines.append("  bne t1, t2, 2f")
            lines.append("  lw t1, 16(t0)")
            lines.append("  addi t2, t1, 1")
            lines.append("  sw t2, 16(t0)")
            lines.append("  bnez t1, 1f")
            lines.append("  lw a0, 8(t0)")
            lines.append("  ret")
            lines.append("1:")
            lines.append("  lw a0, 12(t0)")
            lines.append("  ret")
            lines.append("2:")
            lines.append("  li a0, 0")
            lines.append("  ret")
        elif name == "wpa_wep_cb":
            lines.append(f"  li t0, {WEP_LEN_OUT:#x}")
            lines.append("  lw t1, 0(t0)")
            lines.append("  sw t1, 0(a1)")
            lines.append(f"  li t0, {WEP_KEY_RET:#x}")
            lines.append("  lw a0, 0(t0)")
            lines.append("  ret")
        elif name == "wpa_rsn_ext_cb":
            lines.append(f"  li t0, {RSN_EXT_B32:#x}")
            lines.append("  lw t1, 0(t0)")
            lines.append("  sb t1, 32(a2)")
            lines.append(f"  li t0, {RSN_EXT_RET:#x}")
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
    a6 = cpu.reg_read(rv.UC_RISCV_REG_A6)
    a7 = cpu.reg_read(rv.UC_RISCV_REG_A7)
    if name == "wifi_log":
        # Record severity/module/type (ignore format pointer address differences)
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "ieee80211_send_probereq":
        dst = bytes(cpu.mem_read(a2, 6)) if a2 else b""
        bssid = bytes(cpu.mem_read(a3, 6)) if a3 else b""
        ssid = bytes(cpu.mem_read(a4, a5)) if (a4 and a5) else b""
        machine.band_calls.append((name, a0, dst, bssid, ssid, a5, a6, a7))
    elif name == "wifi_get_macaddr":
        machine.band_calls.append((name, a0))
    elif name == "wifi_event_post":
        payload = bytes(cpu.mem_read(a1, a2)) if (a1 and a2) else b""
        machine.band_calls.append((name, a0, payload, a2))
    elif name == "chm_start_op":
        ch = bytes(cpu.mem_read(a0, 2)) if a0 else b""
        machine.band_calls.append((name, ch, a1, a2, a3, a4, a5))
    elif name in ("pm_coex_customized_wifi_time_slice",):
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("ieee80211_timer_process", "osi_timer_arm_cb", "osi_timer_setfn_cb",
                  "wifi_nvs_set", "chm_acquire_lock", "pm_coex_update_wifi_time_slice_state"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name in ("scan_parse_owe_opclass_chan",):
        machine.band_calls.append((name, a0))
    elif name in ("wpa_rsn_ext_cb",):
        machine.band_calls.append((name, a0, a1))
    elif name in ("wpa_wep_cb",):
        machine.band_calls.append((name, a0))
    elif name in ("ieee80211_parse_rsn",):
        machine.band_calls.append((name, a0, a1))
    elif name in ("scan_start",):
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("pm_offchan_ready_or_defer", "offchan_user_cb", "wifi_gpio_debug",
                  "scan_done", "scan_build_chan_list", "scan_done_cb"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("scan_pm_offchan", "ppCheckTxIdle", "chm_get_channel_index",
                  "scan_set_default_params", "ic_tx_pkt", "ic_ebuf_recycle_tx",
                  "scan_set_max_offchan_duration", "osi_timer_done_cb", "osi_timer_disarm_cb",
                  "osi_free_cb", "chm_get_chan_info", "ieee80211_regdomain_is_active_scan",
                  "wifi_set_rx_policy", "scan_inter_channel_timeout_process",
                  "pm_offchan_execute_ready_cb", "scan_flush_all_tx_buf",
                  "ieee80211_regdomain_chan_in_range", "pm_on_coex_schm_status_config",
                  "check_bss_queue", "cnx_rc_search", "free_bss_info", "osi_lock_cb", "osi_unlock_cb",
                  "scan_add_owe_channel", "scan_check_hidden", "ieee80211_parse_wpa",
                  "ieee80211_parse_wapi", "ieee80211_cipher_name", "cnx_get_authtype_strength",
                  "cnx_check_bssid_in_blacklist"):
        machine.band_calls.append((name, a0))
    else:
        machine.band_calls.append((name,))
