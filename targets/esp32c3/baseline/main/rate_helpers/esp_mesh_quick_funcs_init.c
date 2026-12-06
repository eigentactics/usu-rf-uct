/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The disassembly accesses this symbol through byte 175, despite the
 * supplied 64-byte declaration. Leave the bound unspecified. */
extern uint32_t esp_mesh_quick_funcs[];
extern uint32_t is_esp_mesh_assoc;

/* Only the addresses of these functions are used. */
#define DECLARE_CALLBACK(name) extern void name(void)
DECLARE_CALLBACK(esp_mesh_parse_beacon);
DECLARE_CALLBACK(esp_mesh_monitor_parent_ie);
DECLARE_CALLBACK(esp_mesh_check_vnd_ie);
DECLARE_CALLBACK(esp_mesh_map_change_beacon_interval);
DECLARE_CALLBACK(esp_mesh_map_stop_beacon);
DECLARE_CALLBACK(esp_mesh_parse_ext_assoc_ie);
DECLARE_CALLBACK(esp_mesh_parse_ps_ie);
DECLARE_CALLBACK(esp_mesh_map_probe_response);
DECLARE_CALLBACK(esp_mesh_sta_monitor_rssi);
DECLARE_CALLBACK(esp_mesh_map_reject_connection);
DECLARE_CALLBACK(esp_mesh_get_ap_assoc_expire);
DECLARE_CALLBACK(esp_mesh_get_vnd_ssid_len);
DECLARE_CALLBACK(esp_mesh_get_vnd_roots_len);
DECLARE_CALLBACK(esp_mesh_get_vnd_ext_assoc_len);
DECLARE_CALLBACK(ieee80211_add_mesh_roots_ie);
DECLARE_CALLBACK(ieee80211_add_mesh_assoc_ie);
DECLARE_CALLBACK(ieee80211_add_mesh_ext_assoc_ie);
DECLARE_CALLBACK(ieee80211_add_mesh_ssid_ie);
DECLARE_CALLBACK(ieee80211_add_mesh_ps_ie);
DECLARE_CALLBACK(ieee80211_add_mesh_duty_signaling);
DECLARE_CALLBACK(ieee80211_recv_mesh_duty_signaling);
DECLARE_CALLBACK(is_esp_mesh_ext_assoc);
DECLARE_CALLBACK(is_esp_mesh_ssid);
DECLARE_CALLBACK(is_esp_mesh_roots_announce);
DECLARE_CALLBACK(is_esp_mesh_roots_yield);
DECLARE_CALLBACK(is_esp_mesh_roots_fixed);
DECLARE_CALLBACK(is_esp_mesh_roots_gone);
DECLARE_CALLBACK(is_esp_mesh_ps);
DECLARE_CALLBACK(esp_mesh_channel_enable_jp);
DECLARE_CALLBACK(esp_mesh_is_scan_allowed);
DECLARE_CALLBACK(esp_mesh_sync_interface_tsf);
DECLARE_CALLBACK(esp_mesh_pm_tbtt_timeout_process);
DECLARE_CALLBACK(esp_mesh_pm_rx_beacon_process);
DECLARE_CALLBACK(esp_mesh_pm_tx_data_process);
DECLARE_CALLBACK(esp_mesh_pm_tx_null_process);
DECLARE_CALLBACK(esp_mesh_pm_go_to_sleep);
DECLARE_CALLBACK(esp_mesh_pm_go_to_wake);
DECLARE_CALLBACK(esp_mesh_is_start_pm_now);
DECLARE_CALLBACK(esp_mesh_root_process_duty_duration_expire);
DECLARE_CALLBACK(esp_mesh_ps_duty_cycle_get_process);
DECLARE_CALLBACK(esp_mesh_ps_duty_cycle_set_process);
DECLARE_CALLBACK(esp_mesh_ps_duty_ext_get_process);
#undef DECLARE_CALLBACK

static uint32_t quick_funcs_init_body(uint32_t incoming_a0)
    __asm__("quick_funcs_init_body") __attribute__((used, noinline));

static uint32_t quick_funcs_init_body(uint32_t incoming_a0)
{
    volatile uint32_t *const table = esp_mesh_quick_funcs;

#define STORE(offset, symbol) \
    (table[(offset) / 4u] = (uint32_t)(uintptr_t)&(symbol))

    STORE(0, esp_mesh_parse_beacon);
    STORE(4, esp_mesh_monitor_parent_ie);
    STORE(8, esp_mesh_check_vnd_ie);
    STORE(12, esp_mesh_map_change_beacon_interval);
    STORE(16, esp_mesh_map_stop_beacon);
    STORE(20, esp_mesh_parse_ext_assoc_ie);
    STORE(24, esp_mesh_parse_ps_ie);
    STORE(36, esp_mesh_map_probe_response);
    STORE(28, esp_mesh_sta_monitor_rssi);
    STORE(32, esp_mesh_map_reject_connection);
    STORE(40, esp_mesh_get_ap_assoc_expire);
    STORE(44, esp_mesh_get_vnd_ssid_len);
    STORE(48, esp_mesh_get_vnd_roots_len);
    STORE(52, esp_mesh_get_vnd_ext_assoc_len);
    STORE(56, ieee80211_add_mesh_roots_ie);
    STORE(60, ieee80211_add_mesh_assoc_ie);
    STORE(64, ieee80211_add_mesh_ext_assoc_ie);
    STORE(68, ieee80211_add_mesh_ssid_ie);
    STORE(72, ieee80211_add_mesh_ps_ie);
    STORE(168, ieee80211_add_mesh_duty_signaling);
    STORE(172, ieee80211_recv_mesh_duty_signaling);
    STORE(76, is_esp_mesh_assoc);
    STORE(80, is_esp_mesh_ext_assoc);
    STORE(84, is_esp_mesh_ssid);
    STORE(88, is_esp_mesh_roots_announce);
    STORE(92, is_esp_mesh_roots_yield);
    STORE(96, is_esp_mesh_roots_fixed);
    STORE(100, is_esp_mesh_roots_gone);
    STORE(104, is_esp_mesh_ps);
    STORE(108, esp_mesh_channel_enable_jp);
    STORE(112, esp_mesh_is_scan_allowed);
    STORE(116, esp_mesh_sync_interface_tsf);
    STORE(120, esp_mesh_pm_tbtt_timeout_process);
    STORE(124, esp_mesh_pm_rx_beacon_process);
    STORE(128, esp_mesh_pm_tx_data_process);
    STORE(132, esp_mesh_pm_tx_null_process);
    STORE(136, esp_mesh_pm_go_to_sleep);
    STORE(140, esp_mesh_pm_go_to_wake);
    STORE(144, esp_mesh_is_start_pm_now);
    STORE(148, esp_mesh_root_process_duty_duration_expire);
    STORE(152, esp_mesh_ps_duty_cycle_get_process);
    STORE(156, esp_mesh_ps_duty_cycle_set_process);
    /* Offset 160 is left untouched. */
    STORE(164, esp_mesh_ps_duty_ext_get_process);

#undef STORE

    return incoming_a0;
}

/* The original returns with a0 unchanged. The tail jump passes the
 * entry value of a0 as the C helper's first argument. */
__attribute__((naked))
uint32_t esp_mesh_quick_funcs_init(void)
{
    __asm__("tail quick_funcs_init_body");
}
