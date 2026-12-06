# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Callback stubs and observers for Wave 18 (wl_offchan.o)."""

CALLBACK_BASE = 0x28000
STUB_STRIDE = 44

RET_SLOT_BASE = 0x4008C0
PM_WAITING_RET = RET_SLOT_BASE + 0
CHM_HOME_RET = RET_SLOT_BASE + 4
CHM_START_RET = RET_SLOT_BASE + 8
STA_CONN_RET = RET_SLOT_BASE + 12
CHM_CURR_RET = RET_SLOT_BASE + 16
FTM_NEG_RET = RET_SLOT_BASE + 20
MT_PEER_RET = RET_SLOT_BASE + 24
CONSTRUCT_RET = RET_SLOT_BASE + 28
CONSTRUCT_EB_VAL = RET_SLOT_BASE + 32
NODE_SEARCH_RET = RET_SLOT_BASE + 36
ROBUST_MGT_RET = RET_SLOT_BASE + 40
MGT_FRM_VAL = RET_SLOT_BASE + 44
MGT_EB_RET = RET_SLOT_BASE + 48
OFFCHAN_INPROG_RET = RET_SLOT_BASE + 52
CHECK_CHAN_RET = RET_SLOT_BASE + 56
CHM_ACQ_RET = RET_SLOT_BASE + 60
ZALLOC_RET = RET_SLOT_BASE + 64
ZALLOC_RET2 = RET_SLOT_BASE + 68
ZALLOC_COUNT = RET_SLOT_BASE + 72
PM_DEFER_RET = RET_SLOT_BASE + 76
RECV_ACTION_CB_RET = RET_SLOT_BASE + 80

CALLBACKS = (
    "pm_offchan_is_waiting",
    "pm_offchan_execute_ready_cb",
    "chm_get_home_channel",
    "chm_return_home_channel",
    "chm_release_lock",
    "pm_on_channel",
    "pm_wake_done",
    "sta_reset_beacon_timeout",
    "wifi_set_rx_policy",
    "wifi_event_post",
    "chm_start_op",
    "chm_cancel_op",
    "ieee80211_sta_is_connected",
    "chm_get_current_channel",
    "ftm_initiator_offchan_negotiate_sess",
    "mt_get_peer_info",
    "ieee80211_construct_action_vendor_spec",
    "wifi_get_macaddr",
    "cnx_node_search",
    "ieee80211_get_robustmgtframe",
    "ieee80211_getmgtframe",
    "ieee80211_set_tx_desc",
    "ieee80211_setup_robust_mgmtframe",
    "ieee80211_post_hmac_tx",
    "ic_ebuf_recycle_tx",
    "wifi_check_chan_param",
    "chm_acquire_lock",
    "pm_wake_up",
    "pm_offchan_ready_or_defer",
    # same-member callees
    "roc_op_end",
    "roc_op_start",
    "roc_sess_handler",
    "offchan_txop_start",
    "offchan_txop_end",
    "offchan_action_tx_sess_handler",
    "offchan_in_progress",
    "offchan_send_action_tx_status",
    # indirect callbacks
    "roc_done_cb",
    "recv_action_cb",
    "osi_lock_cb",
    "osi_unlock_cb",
    "osi_free_cb",
    "osi_gettime_cb",
    "osi_timer_disarm_cb",
    "osi_zalloc_cb",
)

INDEX = {name: i for i, name in enumerate(CALLBACKS)}


def cb_addr(name):
    return CALLBACK_BASE + STUB_STRIDE * INDEX[name]


def stub_asm(selected):
    lines = ['.section .wave18_callbacks,"ax"']
    ret_slots = {
        "pm_offchan_is_waiting": PM_WAITING_RET,
        "chm_get_home_channel": CHM_HOME_RET,
        "chm_start_op": CHM_START_RET,
        "ieee80211_sta_is_connected": STA_CONN_RET,
        "chm_get_current_channel": CHM_CURR_RET,
        "ftm_initiator_offchan_negotiate_sess": FTM_NEG_RET,
        "mt_get_peer_info": MT_PEER_RET,
        "cnx_node_search": NODE_SEARCH_RET,
        "offchan_in_progress": OFFCHAN_INPROG_RET,
        "wifi_check_chan_param": CHECK_CHAN_RET,
        "chm_acquire_lock": CHM_ACQ_RET,
        "pm_offchan_ready_or_defer": PM_DEFER_RET,
        "recv_action_cb": RECV_ACTION_CB_RET,
    }
    for i, name in enumerate(CALLBACKS):
        lines.append(f".org {i * STUB_STRIDE}")
        if name in selected:
            lines.append(f".global {name}")
            lines.append(f".type {name}, @function")
        lines.append(f"w18cb_{name}:")
        if name in selected:
            lines.append(f"{name}:")
        if name == "osi_zalloc_cb":
            # Returns ZALLOC_RET on first call, ZALLOC_RET2 on second call
            lines.append(f"    lui t0, %hi({ZALLOC_COUNT:#x})")
            lines.append(f"    lw t1, %lo({ZALLOC_COUNT:#x})(t0)")
            lines.append("    addi t2, t1, 1")
            lines.append(f"    sw t2, %lo({ZALLOC_COUNT:#x})(t0)")
            lines.append("    bnez t1, 1f")
            lines.append(f"    lw a0, %lo({ZALLOC_RET:#x})(t0)")
            lines.append("    ret")
            lines.append("1:")
            lines.append(f"    lw a0, %lo({ZALLOC_RET2:#x})(t0)")
            lines.append("    ret")
        elif name == "osi_gettime_cb":
            lines.append("    li t0, 100")
            lines.append("    sw t0, 0(a0)")
            lines.append("    sw zero, 4(a0)")
            lines.append("    li t0, 200")
            lines.append("    sw t0, 8(a0)")
            lines.append("    ret")
        elif name == "wifi_get_macaddr":
            lines.append("    li t0, 0x33221100")
            lines.append("    sw t0, 0(a1)")
            lines.append("    li t0, 0x5544")
            lines.append("    sh t0, 4(a1)")
            lines.append("    li a0, 1")
            lines.append("    ret")
        elif name == "ieee80211_construct_action_vendor_spec":
            lines.append(f"    lui t0, %hi({CONSTRUCT_EB_VAL:#x})")
            lines.append(f"    lw t0, %lo({CONSTRUCT_EB_VAL:#x})(t0)")
            lines.append("    sw t0, 0(a6)")
            lines.append(f"    lui a0, %hi({CONSTRUCT_RET:#x})")
            lines.append(f"    lw a0, %lo({CONSTRUCT_RET:#x})(a0)")
            lines.append("    ret")
        elif name in ("ieee80211_getmgtframe", "ieee80211_get_robustmgtframe"):
            slot = MGT_EB_RET if name == "ieee80211_getmgtframe" else ROBUST_MGT_RET
            lines.append(f"    lui t0, %hi({MGT_FRM_VAL:#x})")
            lines.append(f"    lw t0, %lo({MGT_FRM_VAL:#x})(t0)")
            lines.append("    sw t0, 0(a0)")
            lines.append(f"    lui a0, %hi({slot:#x})")
            lines.append(f"    lw a0, %lo({slot:#x})(a0)")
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
    if name == "wifi_event_post":
        payload = bytes(cpu.mem_read(a1, min(a2, 32))) if a1 else None
        machine.band_calls.append((name, a0, payload, a2))
    elif name == "chm_start_op":
        ch = bytes(cpu.mem_read(a0, 2)) if a0 else None
        machine.band_calls.append((name, ch, a1, a2, a3, a4, a5))
    elif name == "ieee80211_construct_action_vendor_spec":
        machine.band_calls.append((name, a0, a1, a2, a3, a4, a5))
    elif name == "ieee80211_set_tx_desc":
        machine.band_calls.append((name, a0, a1, a2, a3, a4))
    elif name == "ieee80211_get_robustmgtframe":
        machine.band_calls.append((name, a1, a2, a3))
    elif name == "ieee80211_getmgtframe":
        machine.band_calls.append((name, a1, a2))
    elif name in ("roc_done_cb", "chm_acquire_lock"):
        machine.band_calls.append((name, a0, a1, a2))
    elif name == "recv_action_cb":
        machine.band_calls.append((name, a0, a1, a2, a3))
    elif name in ("offchan_send_action_tx_status", "offchan_txop_end",
                  "ieee80211_setup_robust_mgmtframe", "wifi_check_chan_param",
                  "pm_offchan_ready_or_defer", "roc_sess_handler",
                  "offchan_action_tx_sess_handler"):
        machine.band_calls.append((name, a0, a1))
    elif name in ("wifi_get_macaddr",):
        machine.band_calls.append((name, a0))
    elif name in ("pm_offchan_is_waiting", "chm_get_home_channel", "chm_return_home_channel",
                  "chm_release_lock", "pm_on_channel", "pm_wake_done",
                  "sta_reset_beacon_timeout", "chm_cancel_op", "ieee80211_sta_is_connected",
                  "chm_get_current_channel", "ftm_initiator_offchan_negotiate_sess",
                  "offchan_in_progress", "pm_wake_up", "osi_gettime_cb"):
        machine.band_calls.append((name,))
    else:
        machine.band_calls.append((name, a0))
