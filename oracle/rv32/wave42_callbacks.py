# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import struct
from unicorn import riscv_const as rv

CALLBACK_BASE = 0x2C000
STUB_STRIDE = 4
RET_SLOT_BASE = 0x400980

CALLBACKS = [
    '__divsf3',
    '__extendsfdf2',
    '__floatundisf',
    '__udivdi3',
    '__umoddi3',
    'dbg_lmac_ps_statis_reset',
    'esp_mesh_get_running_active_duty_cycle',
    'esp_wifi_get_mode',
    'hal_clear_rx_beacon_pti',
    'hal_clear_sta_tsf_active_state',
    'hal_disable_sta_beacon_filter',
    'hal_disable_sta_tbtt',
    'hal_enable_sta_beacon_filter',
    'hal_enable_sta_tbtt',
    'hal_get_sta_tsf',
    'hal_get_time_to_sta_next_tbtt',
    'hal_pm_unblock_txq',
    'hal_set_rx_beacon_time',
    'hal_set_sta_beacon_filter',
    'hal_set_sta_light_sleep_wake_ahead_time',
    'hal_set_sta_tbtt',
    'hal_set_sta_tbtt_ahead_time',
    'hal_set_sta_tbtt_interval',
    'hal_set_sta_tsf_wakeup',
    'hal_timer_update_by_rtc',
    'hal_tsf_get_tbttstart',
    'ieee80211_hostapd_beacon_txcb',
    'noise_check_loop',
    'pm_active_timeout_process',
    'pm_beacon_add_loss_counter',
    'pm_beacon_add_total_counter',
    'pm_beacon_miss_exceeded_wakeup_disabled',
    'pm_beacon_monitor_init',
    'pm_beacon_monitor_tbtt_allowed',
    'pm_beacon_monitor_tbtt_start',
    'pm_beacon_monitor_tbtt_stop',
    'pm_beacon_timestamp_statistic',
    'pm_check_state',
    'pm_coex_go_to_sleep',
    'pm_coex_pwr_update',
    'pm_coex_schm_overall_period_get',
    'pm_coex_schm_process_restart',
    'pm_coex_separate_connectionless_window',
    'pm_coex_tbtt_process',
    'pm_coex_update_rx_beacon_pti',
    'pm_disable_active_timer',
    'pm_disable_beacon_monitor_timer',
    'pm_disable_disconnected_sleep_delay_timer',
    'pm_disable_dream_timer',
    'pm_disable_sleep_delay_timer',
    'pm_disconnected_sleep',
    'pm_disconnected_wake',
    'pm_dream',
    'pm_enable_active_timer',
    'pm_enable_beacon_monitor_timer',
    'pm_enable_disconnected_sleep_delay_timer',
    'pm_enable_dream_timer',
    'pm_enable_keep_alive_timer',
    'pm_enable_sleep_delay_timer',
    'pm_get_connectionless_status',
    'pm_get_tbtt_count',
    'pm_go_to_sleep',
    'pm_go_to_wake',
    'pm_handle_tbtt_interval',
    'pm_illegal_beacon_logger',
    'pm_incr_coex_active_cnt',
    'pm_is_in_wifi_slice_threshold',
    'pm_is_sleeping',
    'pm_local_tsf_process',
    'pm_mesh_set_next_tbtt',
    'pm_noise_check',
    'pm_off_channel',
    'pm_offchan_execute_ready_cb',
    'pm_on_channel',
    'pm_on_coex_schm_status_config',
    'pm_on_sample_beacon',
    'pm_parse_beacon',
    'pm_process_tim',
    'pm_rx_beacon_process',
    'pm_rx_data_process',
    'pm_save_tbtt_info',
    'pm_scale_listen_interval',
    'pm_send_nullfunc',
    'pm_set_beacon_filter',
    'pm_set_next_tbtt',
    'pm_set_state',
    'pm_sleep',
    'pm_sleep_for',
    'pm_tbtt_process',
    'pm_tx_data_done_process',
    'pm_tx_data_process',
    'pm_tx_null_data_done_process',
    'pm_tx_null_data_done_quick_wake_process',
    'pm_update_at_next_beacon',
    'pm_update_by_connectionless_status',
    'pm_update_next_tbtt',
    'pm_update_params',
    'pm_wake_done',
    'pm_wake_up',
    'ppCheckTxConnTrafficIdle',
    'ppCheckTxIdle',
    'ppCheckTxQIdle',
    'ppProcessWaitingQueue',
    'ppRegisterTxCallback',
    'pp_timer_process',
    'rom_read_hw_noisefloor',
    'sta_reset_beacon_timeout',
    'tsf_hal_get_tbtt_interval',
    'tsf_hal_get_time',
    'wdev_mac_sleep',
    'wdev_mac_sleep_deinit',
    'wdev_mac_sleep_init',
    'wdev_mac_wakeup',
    'wifi_event_post',
    'wifi_gpio_debug',
    'wifi_log',
    'wifi_nvs_get_sta_listen_interval',
    'wifi_rf_phy_disable',
    'wifi_rf_phy_enable',
    'osi_slot_0',
    'osi_slot_4',
    'osi_slot_8',
    'osi_slot_12',
    'osi_slot_16',
    'osi_slot_20',
    'osi_slot_24',
    'osi_slot_28',
    'osi_slot_36',
    'osi_slot_40',
    'osi_slot_44',
    'osi_slot_48',
    'osi_slot_52',
    'osi_slot_56',
    'osi_slot_60',
    'osi_slot_64',
    'osi_slot_68',
    'osi_slot_120',
    'osi_slot_152',
    'osi_slot_156',
    'osi_slot_176',
    'osi_slot_228',
    'osi_slot_232',
    'osi_slot_236',
    'osi_slot_240',
    'osi_slot_248',
    'osi_slot_252',
    'osi_slot_264',
    'osi_slot_328',
    'osi_slot_360',
    'osi_slot_392',
    'osi_slot_400',
    'osi_slot_404',
    'osi_slot_408',
    'osi_slot_412',
    'osi_slot_428',
    'osi_slot_432',
    'osi_slot_436',
    'osi_slot_440',
    'osi_slot_444',
    'osi_slot_448',
    'osi_slot_452',
    'bof_slot_0',
    'bof_slot_4',
    'bof_slot_8',
    'bof_slot_12',
    'bof_slot_16',
    'bof_slot_20',
    'bof_slot_24',
    'bof_slot_28',
    'bof_slot_32',
    'bof_slot_36',
    'bof_slot_40',
    'bof_slot_44',
    'bof_slot_48',
    'bof_slot_52',
    'mqf_slot_0',
    'mqf_slot_4',
    'mqf_slot_8',
    'mqf_slot_12',
    'mqf_slot_16',
    'mqf_slot_20',
    'mqf_slot_24',
    'mqf_slot_28',
    'mqf_slot_32',
    'mqf_slot_36',
    'mqf_slot_40',
    'mqf_slot_44',
    'mqf_slot_52',
    'mqf_slot_120',
    'mqf_slot_128',
    'mqf_slot_132',
    'mqf_slot_136',
    'mqf_slot_140',
    'mqf_slot_148',
    'cb_tx_null',
    'cb_offchan_ready',
    'cb_pm_timer',
    'pm_active_timeout',
    'pm_beacon_monitor_tbtt_timeout',
    'pm_beacon_monitor_timeout',
    'pm_coex_restart_timeout',
    'pm_coex_slice_wifi_timeout',
    'pm_connectionless_wake_interval_timeout',
    'pm_connectionless_wake_window_timeout',
    'pm_disconnected_sleep_delay_timeout',
    'pm_dream_timeout',
    'pm_keep_alive_timeout',
    'pm_send_sleep_null_cb',
    'pm_send_wake_null_cb',
    'pm_sleep_delay_timeout',
]
ADDR_MAP = {name: CALLBACK_BASE + i * STUB_STRIDE for i, name in enumerate(CALLBACKS)}
RET_MAP = {name: RET_SLOT_BASE + i * 4 for i, name in enumerate(CALLBACKS)}
BY_ADDR = {v: k for k, v in ADDR_MAP.items()}

ARITY = {
    '__divsf3': 2,
    '__extendsfdf2': 2,
    '__floatundisf': 2,
    '__udivdi3': 2,
    '__umoddi3': 2,
    'dbg_lmac_ps_statis_reset': 0,
    'esp_mesh_get_running_active_duty_cycle': 0,
    'esp_wifi_get_mode': 0,
    'hal_clear_rx_beacon_pti': 0,
    'hal_clear_sta_tsf_active_state': 0,
    'hal_disable_sta_beacon_filter': 0,
    'hal_disable_sta_tbtt': 0,
    'hal_enable_sta_beacon_filter': 0,
    'hal_enable_sta_tbtt': 0,
    'hal_get_sta_tsf': 0,
    'hal_get_time_to_sta_next_tbtt': 0,
    'hal_pm_unblock_txq': 0,
    'hal_set_rx_beacon_time': 2,
    'hal_set_sta_beacon_filter': 1,
    'hal_set_sta_light_sleep_wake_ahead_time': 1,
    'hal_set_sta_tbtt': 5,  # (tbtt_lo, tbtt_hi, interval, ahead, wake_ahead)
    'hal_set_sta_tbtt_ahead_time': 1,
    'hal_set_sta_tbtt_interval': 1,
    'hal_set_sta_tsf_wakeup': 1,
    'hal_timer_update_by_rtc': 2,
    'hal_tsf_get_tbttstart': 0,
    'ieee80211_hostapd_beacon_txcb': 1,
    'noise_check_loop': 2,
    'pm_active_timeout_process': 0,
    'pm_beacon_add_loss_counter': 0,
    'pm_beacon_add_total_counter': 0,
    'pm_beacon_miss_exceeded_wakeup_disabled': 0,
    'pm_beacon_monitor_init': 0,
    'pm_beacon_monitor_tbtt_allowed': 1,
    'pm_beacon_monitor_tbtt_start': 1,
    'pm_beacon_monitor_tbtt_stop': 1,
    'pm_beacon_timestamp_statistic': 1,
    'pm_check_state': 0,
    'pm_coex_go_to_sleep': 1,
    'pm_coex_pwr_update': 0,
    'pm_coex_schm_overall_period_get': 0,
    'pm_coex_schm_process_restart': 0,
    'pm_coex_separate_connectionless_window': 0,
    'pm_coex_tbtt_process': 2,
    'pm_coex_update_rx_beacon_pti': 1,
    'pm_disable_active_timer': 0,
    'pm_disable_beacon_monitor_timer': 1,
    'pm_disable_disconnected_sleep_delay_timer': 0,
    'pm_disable_dream_timer': 0,
    'pm_disable_sleep_delay_timer': 0,
    'pm_disconnected_sleep': 0,
    'pm_disconnected_wake': 0,
    'pm_dream': 0,
    'pm_enable_active_timer': 0,
    'pm_enable_beacon_monitor_timer': 1,
    'pm_enable_disconnected_sleep_delay_timer': 0,
    'pm_enable_dream_timer': 0,
    'pm_enable_keep_alive_timer': 0,
    'pm_enable_sleep_delay_timer': 0,
    'pm_get_connectionless_status': 0,
    'pm_get_tbtt_count': 2,
    'pm_go_to_sleep': 0,
    'pm_go_to_wake': 2,
    'pm_handle_tbtt_interval': 2,
    'pm_illegal_beacon_logger': 0,
    'pm_incr_coex_active_cnt': 0,
    'pm_is_in_wifi_slice_threshold': 3,
    'pm_is_sleeping': 0,
    'pm_local_tsf_process': 1,
    'pm_mesh_set_next_tbtt': 0,
    'pm_noise_check': 0,
    'pm_off_channel': 0,
    'pm_offchan_execute_ready_cb': 1,
    'pm_on_channel': 0,
    'pm_on_coex_schm_status_config': 1,
    'pm_on_sample_beacon': 0,
    'pm_parse_beacon': 4,
    'pm_process_tim': 1,
    'pm_rx_beacon_process': 0,
    'pm_rx_data_process': 2,
    'pm_save_tbtt_info': 1,
    'pm_scale_listen_interval': 0,
    'pm_send_nullfunc': 1,
    'pm_set_beacon_filter': 1,
    'pm_set_next_tbtt': 0,
    'pm_set_state': 1,
    'pm_sleep': 0,
    'pm_sleep_for': 1,
    'pm_tbtt_process': 0,
    'pm_tx_data_done_process': 3,
    'pm_tx_data_process': 2,
    'pm_tx_null_data_done_process': 3,
    'pm_tx_null_data_done_quick_wake_process': 0,
    'pm_update_at_next_beacon': 0,
    'pm_update_by_connectionless_status': 0,
    'pm_update_next_tbtt': 3,
    'pm_update_params': 0,
    'pm_wake_done': 0,
    'pm_wake_up': 0,
    'ppCheckTxConnTrafficIdle': 1,
    'ppCheckTxIdle': 1,
    'ppCheckTxQIdle': 1,
    'ppProcessWaitingQueue': 0,
    'ppRegisterTxCallback': 3,
    'pp_timer_process': 2,
    'rom_read_hw_noisefloor': 0,
    'sta_reset_beacon_timeout': 0,
    'tsf_hal_get_tbtt_interval': 0,
    'tsf_hal_get_time': 0,
    'wdev_mac_sleep': 1,
    'wdev_mac_sleep_deinit': 0,
    'wdev_mac_sleep_init': 0,
    'wdev_mac_wakeup': 1,
    'wifi_event_post': 3,
    'wifi_gpio_debug': 2,
    'wifi_log': 3,
    'wifi_nvs_get_sta_listen_interval': 0,
    'wifi_rf_phy_disable': 1,
    'wifi_rf_phy_enable': 1,
    'osi_slot_0': 0,
    'osi_slot_4': 0,
    'osi_slot_8': 0,
    'osi_slot_12': 0,
    'osi_slot_16': 2,
    'osi_slot_36': 1,
    'osi_slot_40': 1,
    'osi_slot_44': 2,
    'osi_slot_48': 1,
    'osi_slot_52': 2,
    'osi_slot_56': 1,
    'osi_slot_60': 2,
    'osi_slot_64': 1,
    'osi_slot_120': 1,
    'osi_slot_152': 1,
    'osi_slot_176': 0,
    'osi_slot_228': 1,
    'osi_slot_232': 3,
    'osi_slot_236': 1,
    'osi_slot_240': 3,
    'osi_slot_248': 1,
    'osi_slot_264': 1,
    'osi_slot_328': 0,
    'osi_slot_360': 1,
    'osi_slot_392': 1,
    'osi_slot_400': 0,
    'osi_slot_408': 3,
    'osi_slot_412': 1,
    'osi_slot_428': 2,
    'osi_slot_432': 1,
    'osi_slot_436': 1,
    'osi_slot_444': 1,
    'bof_slot_0': 2,
    'bof_slot_4': 0,
    'bof_slot_8': 2,
    'bof_slot_12': 0,
    'bof_slot_16': 0,
    'bof_slot_20': 2,
    'bof_slot_24': 2,
    'bof_slot_28': 2,
    'bof_slot_32': 2,
    'bof_slot_36': 2,
    'bof_slot_40': 2,
    'bof_slot_44': 2,
    'bof_slot_48': 0,
    'bof_slot_52': 0,
    'mqf_slot_0': 2,
    'mqf_slot_4': 2,
    'mqf_slot_8': 2,
    'mqf_slot_12': 2,
    'mqf_slot_16': 2,
    'mqf_slot_20': 2,
    'mqf_slot_24': 2,
    'mqf_slot_28': 2,
    'mqf_slot_32': 2,
    'mqf_slot_36': 2,
    'mqf_slot_40': 2,
    'mqf_slot_44': 2,
    'cb_tx_null': 2,
    'cb_offchan_ready': 1,
    'cb_pm_timer': 1,
    'pm_active_timeout': 0,
    'pm_beacon_monitor_tbtt_timeout': 1,
    'pm_beacon_monitor_timeout': 1,
    'pm_coex_restart_timeout': 0,
    'pm_coex_slice_wifi_timeout': 0,
    'pm_connectionless_wake_interval_timeout': 0,
    'pm_connectionless_wake_window_timeout': 0,
    'pm_disconnected_sleep_delay_timeout': 0,
    'pm_dream_timeout': 0,
    'pm_keep_alive_timeout': 0,
    'pm_send_sleep_null_cb': 1,
    'pm_send_wake_null_cb': 1,
    'pm_sleep_delay_timeout': 0,
}


# Per-target overrides of ARITY, so one target records more argument registers of a
# callee without changing any other target's trace (additive; only these pairs differ).
#  pm_rx_beacon_process -> pm_process_tim: a1 is the TIM multicast bit, which
#    pm_process_tim consumes (its entry captures a1).
#  pm_process_tim -> pm_active_timeout_process: a0 is consumed (and may be returned).
TARGET_ARITY = {
    ("pm_rx_beacon_process", "pm_process_tim"): 2,
    ("pm_process_tim", "pm_active_timeout_process"): 1,
    # pm_tx_null_data_done_process passes `status == 1` in a0.
    ("pm_tx_null_data_done_process", "pm_tx_null_data_done_quick_wake_process"): 1,
}


def stub_asm(selected):
    lines = ['.section .wave42_callbacks, "ax", @progbits']
    for i, name in enumerate(CALLBACKS):
        if name in selected:
            lines.append(f".globl {name}")
            lines.append(f"{name}:")
        else:
            lines.append(f"w42_skip_{i}:")
        lines.append("    nop")
        lines.append("    ret")
    return "\n".join(lines) + "\n"


def _u32(cpu, addr):
    return int.from_bytes(cpu.mem_read(addr, 4), "little")


TBTT_PROBE_A0 = 0x7B7B0001


def handle(machine, callback, cpu, arena):
    a0 = cpu.reg_read(rv.UC_RISCV_REG_A0)
    a1 = cpu.reg_read(rv.UC_RISCV_REG_A1)
    a2 = cpu.reg_read(rv.UC_RISCV_REG_A2)
    a3 = cpu.reg_read(rv.UC_RISCV_REG_A3)

    # pm_start's TSF-tagged cases pass TBTT_PROBE_A0 through as the first
    # argument; only for that value is the 64-bit tbtt behind a1 recorded
    # (other calls and their observations are unchanged).
    if callback == "pm_update_next_tbtt" and a0 == TBTT_PROBE_A0:
        machine.band_calls.append(("pm_update_next_tbtt*a1", _u32(cpu, a1), _u32(cpu, a1 + 4)))

    if callback == "__udivdi3":
        num = (a1 << 32) | a0
        den = (a3 << 32) | a2
        if den == 0:
            # n / 0 and n % 0: what the real rev3 ROM __udivdi3 returns (rom-real-01 finding 1).
            import rom_image
            lo, hi, _ = rom_image.call("__udivdi3", (a0, a1, a2, a3))
            cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
            cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
            return
        q = num // den
        cpu.reg_write(rv.UC_RISCV_REG_A0, q & 0xFFFFFFFF)
        cpu.reg_write(rv.UC_RISCV_REG_A1, (q >> 32) & 0xFFFFFFFF)
        return
    if callback == "__umoddi3":
        num = (a1 << 32) | a0
        den = (a3 << 32) | a2
        if den == 0:
            # n / 0 and n % 0: what the real rev3 ROM __umoddi3 returns (rom-real-01 finding 1).
            import rom_image
            lo, hi, _ = rom_image.call("__umoddi3", (a0, a1, a2, a3))
            cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
            cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
            return
        r = num % den
        cpu.reg_write(rv.UC_RISCV_REG_A0, r & 0xFFFFFFFF)
        cpu.reg_write(rv.UC_RISCV_REG_A1, (r >> 32) & 0xFFFFFFFF)
        return
    if callback == "__floatundisf":
        val = float((a1 << 32) | a0)
        bits = struct.unpack("<I", struct.pack("<f", val))[0]
        cpu.reg_write(rv.UC_RISCV_REG_A0, bits)
        return
    if callback == "__divsf3":
        f0 = struct.unpack("<f", struct.pack("<I", a0 & 0xFFFFFFFF))[0]
        f1 = struct.unpack("<f", struct.pack("<I", a1 & 0xFFFFFFFF))[0]
        if f1 == 0.0:
            # x / +-0: the real rev3 ROM __divsf3 (rom-real-01 finding 1).
            import rom_image
            cpu.reg_write(rv.UC_RISCV_REG_A0, rom_image.call("__divsf3", (a0, a1))[0])
            return
        res = f0 / f1
        bits = struct.unpack("<I", struct.pack("<f", res))[0]
        cpu.reg_write(rv.UC_RISCV_REG_A0, bits)
        return
    if callback == "__extendsfdf2":
        f0 = struct.unpack("<f", struct.pack("<I", a0 & 0xFFFFFFFF))[0]
        bits = struct.unpack("<Q", struct.pack("<d", float(f0)))[0]
        cpu.reg_write(rv.UC_RISCV_REG_A0, bits & 0xFFFFFFFF)
        cpu.reg_write(rv.UC_RISCV_REG_A1, (bits >> 32) & 0xFFFFFFFF)
        return
    if callback == "wifi_log":
        machine.band_calls.append(("wifi_log", a0, a1, a2))
        return
    if callback == "pm_get_tbtt_count":
        v = _u32(cpu, RET_MAP[callback])
        if a0:
            cpu.mem_write(a0, struct.pack("<I", v))
        if a1:
            # A second value distinct from the first, so the two outputs
            # cannot be confused.
            cpu.mem_write(a1, struct.pack("<I", v ^ 0x5a))
        machine.band_calls.append(("pm_get_tbtt_count", "SP" if 0x700000 <= a0 <= 0x900000 else a0, "SP" if 0x700000 <= a1 <= 0x900000 else a1))
        cpu.reg_write(rv.UC_RISCV_REG_A0, v)
        return
    if callback == "tsf_hal_get_tbtt_interval" and getattr(machine, "name", None) == "pm_get_tbtt_count":
        # pm_get_tbtt_count only (pp-round4): the callee stores the TBTT interval through
        # a1, so the `interval < step` / `interval / step` period is reached; the index
        # in a0 is recorded. Every other target keeps the generic stub below.
        v = _u32(cpu, RET_MAP[callback])
        if 0x700000 <= a1 <= 0x900000:
            cpu.mem_write(a1, struct.pack("<I", v))
        machine.band_calls.append((callback, a0, "SP" if 0x700000 <= a1 <= 0x900000 else a1))
        return
    if callback == "esp_wifi_get_mode":
        v = _u32(cpu, RET_MAP[callback])
        if a0:
            cpu.mem_write(a0, struct.pack("<I", v & 3))
        machine.band_calls.append(("esp_wifi_get_mode", "SP" if 0x700000 <= a0 <= 0x900000 else a0))
        cpu.reg_write(rv.UC_RISCV_REG_A0, (v >> 2) & 1)
        return
    if callback in ("hal_get_sta_tsf", "tsf_hal_get_time", "hal_tsf_get_tbttstart", "hal_get_time_to_sta_next_tbtt", "osi_slot_264"):
        lo = _u32(cpu, RET_MAP[callback])
        hi = 1 if lo in (0xffffffff, 0xfffffffe, 55) else 0
        if callback == "hal_get_sta_tsf" and 0x700000 <= a0 <= 0x900000 and 0x700000 <= a1 <= 0x900000:
            cpu.mem_write(a0, struct.pack("<I", lo))
            cpu.mem_write(a1, struct.pack("<I", hi))
            machine.band_calls.append(("hal_get_sta_tsf", "SP", "SP"))
            return
        machine.band_calls.append((callback,))
        cpu.reg_write(rv.UC_RISCV_REG_A0, lo)
        cpu.reg_write(rv.UC_RISCV_REG_A1, hi)
        return

    n = TARGET_ARITY.get((getattr(machine, "name", None), callback), ARITY.get(callback, 2))
    regs = [a0, a1, a2, a3, cpu.reg_read(rv.UC_RISCV_REG_A4), cpu.reg_read(rv.UC_RISCV_REG_A5)][:n]
    regs = ["SP" if 0x700000 <= r <= 0x900000 else r for r in regs]
    machine.band_calls.append((callback, *regs))
    if callback in RET_MAP:
        cpu.reg_write(rv.UC_RISCV_REG_A0, _u32(cpu, RET_MAP[callback]))


def observe(machine, callback, arena, cpu, rv_mod):
    handle(machine, callback, cpu, arena)

