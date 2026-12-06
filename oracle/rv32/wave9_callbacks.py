# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 9 (ieee80211_timer.o) RV32 fixtures."""

CALLBACK_BASE = 0x2A000
STUB_STRIDE = 16

MALLOC_RET_SLOT = 0x4008A0      # ARENA + 0x8A0: g_osi_funcs_p+360 malloc return
LOCK_RET_SLOT = 0x4008A4        # ARENA + 0x8A4: wifi_api_lock return
INIT_STATE_RET_SLOT = 0x4008A8  # ARENA + 0x8A8: wifi_get_init_state return
PP_POST_RET_SLOT = 0x4008AC     # ARENA + 0x8AC: pp_post return

CALLBACKS = (
    # External process callees from the 26 timer wrappers
    "ieee80211_ampdu_age_all",
    "addba_timeout_process",
    "chm_end_op_timeout_process",
    "cnx_csa_fn_process",
    "ieee80211_ftm_sess_timeout_process",
    "ieee80211_ftm_req_timeout_process",
    "ieee80211_tx_ftm_msmt_process",
    "ieee80211_send_ftmr_process",
    "ap_try_sa_query_process",
    "ap_sa_query_timeout_process",
    "esp_sta_reset_rmac_process",
    "send_wake_null_timeout_process",
    "cnx_connect_next_ap_timeout_process",
    "sta_retry_assoc",
    "sta_sa_query_process_timeout",
    "sta_try_sa_query_process",
    "cnx_assoc_timeout_process",
    "cnx_auth_timeout_process",
    "cnx_handshake_timeout_process",
    "cnx_beacon_timeout_process",
    "mgd_probe_send_timeout_process",
    "scan_enter_oper_channel_process",
    "scan_inter_channel_timeout_process",
    "hostap_handle_timer_process",
    "ieee80211_hostap_send_beacon_process",
    # Same-member handlers referenced by register_ftm_timer / register_hostap_timer
    "ieee80211_send_ftmr",
    "ieee80211_tx_ftm_msmt",
    "ieee80211_ftm_req_timeout",
    "ieee80211_ftm_sess_timeout",
    "ieee80211_send_beacon",
    "ieee80211_hostap_handle",
    # Core timer process / dispatch dependencies
    "wifi_api_lock",
    "wifi_get_init_state",
    "wifi_api_unlock",
    "pp_post",
    "osi_malloc_cb",
    "osi_free_cb",
    "timer_handler_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave9_callbacks,"ax"']
    ret_slots = {
        "osi_malloc_cb": MALLOC_RET_SLOT,
        "wifi_api_lock": LOCK_RET_SLOT,
        "wifi_get_init_state": INIT_STATE_RET_SLOT,
        "pp_post": PP_POST_RET_SLOT,
    }
    for name in CALLBACKS:
        lines.append(".p2align 4")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w9cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name in ret_slots:
            slot = ret_slots[name]
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
            lines.append("    ret")
        elif name == "timer_handler_cb":
            lines.append("    li a0, 1")
            lines.append("    ret")
        else:
            lines.append("    ret")
    return "\n".join(lines) + "\n"


def observe(machine, name, arena, cpu, rv):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    if name in ("wifi_api_lock", "wifi_get_init_state", "wifi_api_unlock"):
        machine.band_calls.append((name,))
    elif name == "pp_post":
        machine.band_calls.append((name, a0, a1))
    else:
        machine.band_calls.append((name, a0))
