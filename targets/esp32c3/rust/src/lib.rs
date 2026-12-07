// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

#![no_std]
#![deny(unsafe_op_in_unsafe_fn)]

#[cfg(rust_trace)]
use core::arch::asm;
#[allow(unused_imports)]
use core::{
    ffi::{c_int, c_void},
    mem, ptr,
};

/// Size of retail `g_ic` (`struct ieee80211com`, 0x2f8 bytes in the pinned libnet80211). Every
/// module declares it at its full size, so pointers into it keep provenance over the whole object.
pub(crate) const G_IC_BYTES: usize = 0x2f8;

#[cfg(rust_trace)]
unsafe extern "C" {
    fn __cyg_profile_func_enter(function: *const (), caller: *const ());
}

#[allow(dead_code)]
unsafe extern "C" {
    static mut g_wifi_nvs: *mut u8;
    static mut g_wifi_nvs_cfg: *mut u8;
    static g_wifi_menuconfig: u8;
    static mut g_chm: *mut u8;
    static mut g_scan: *mut u8;
    static mut gScanStruct: u8;
    static mut g_scan_chan_list: u8;
    static mut scannum: u16;
    static regdomain_table: u8;
    static regulatory_data: u8;
    static mut g_misc_nvs: *mut u8;
    static mut g_osi_funcs_p: *mut u8;
    static mut g_ic: [u8; G_IC_BYTES];
    static mut g_wifi_global_lock: *mut c_void;
    static mut g_log_level: u32;
    static mut g_wifi_event_mask: u32;
    static mut net80211_funcs: *mut c_void;
    static mut s_wifi_api_lock: *mut c_void;
    static mut s_wifi_init_state: c_int;
    static s_wifi_stop_in_progress: u8;
    static WIFI_EVENT: *const u8;
    static g_sta_connected_flag: u8;
    static mut s_sta_igtk_active_idx: u16;
    static mut s_ap_igtk_active_idx: u16;
    static mut s_sta_igtk: u8;
    static mut s_ap_igtk: u8;
    static mut mac_list_lock: *mut c_void;
    static mut g_deauth_mac_list: u8;
    static mut g_sa_query_mac_list: u8;
    static mut g_auth_mac_list: u8;
    static mut g_assoc_mac_list: u8;
    static mut ap_rxcb: *mut c_void;
    static mut g_beacon_eb_allocated: u8;
    static mut g_beacon_eb: [*mut u8; 2];
    static esp_mesh_quick_funcs: u8;
    static g_mesh_init_ps_type: u32;
    static g_mesh_is_root: u8;
    static mut g_beacon_idx: u8;
    static mut tim_offset: u8;
    static mut g_beacon_dtim_send_mc: u8;
    static mut beacon_send_start_flag: u8;
    static mut BcnIntvl: u32;
    static mut beacon_timer: u8;
    static wep: u8;
    static tkip: u8;
    static ccmp: u8;
    static gcmp: u8;
    static sms4: u8;
    static mut g_offchan_ctx: u8;
    static mut g_offchan_current_op_id: u8;
    static mut g_wifi_improve_contention_ability: u8;
    static mut connect_scan_flag: u8;
    static mut passive_scan_send_probereq: [u8; 8];
    static ieee80211_ethbroadcast: [u8; 6];
    static mut ba_recv_action: [*const (); 3];
    static mut ht_recv_action: [*const (); 1];
    static mut vendor_recv_action: [*const (); 1];
    static mut sa_query_recv_action: [*const (); 2];
    static mut public_recv_action: [*const (); 34];
    static mut ba_send_action: [*const (); 3];
    static mut ht_send_action: [*const (); 1];
    static mut vendor_send_action: [*const (); 1];
    static mut sa_query_send_action: [*const (); 2];
    static mut public_send_action: [*const (); 34];
    static mut app_scan_params: u8;
    static mut s_current_max_scan_duration: u32;
    static mut s_current_channel_duration: u32;
    static mut s_current_scan_duration: u32;
    static mut s_max_scan_duration: u32;
    static mut s_ch: [u8; 2];
    static mut g_authmode_threshold_failure: u8;
    static mut g_authmode_incompatible: u8;
    static mut g_rssi_threshold_failure: u8;
    static mut g_in_blacklist_flag: u8;
    static mut g_in_blacklist_scanned_again: u8;
    static wpa_crypto_funcs: u8;
    static g_mesh_topology: u32;
    static mut s_wifi_task_hdl: *mut c_void;
    static s_rmac_was_enabled: u8;
    static mut g_wdev_last_desc_reset_ptr: *mut u8;
    static mut g_rmac_scan_saved: u8;
    static mut g_rmac_scan_saved_mac: [u8; 6];
    static mut g_rmac_original_scan_cb: *const ();
    static g_mac_sleep_en: u8;
    static mut g_cnxMgr: u8;
    static mut ap_no_lr: u8;
    static mut s_csa_timer_bss: *mut c_void;
    static g_wifi_supplicant_funcs_md5: *const u8;

    #[link_name = "cipher_type_map_public_to_internal"]
    fn cipher_type_map_public_to_internal_external(cipher: u32) -> u32;
    fn cnx_auth_done();
    fn cnx_do_handoff_internal(arg: *mut c_void) -> c_int;
    fn cnx_node_search(address: *const u8) -> *mut u8;
    #[link_name = "esp_wifi_get_sta_hw_key_idx_internal"]
    fn esp_wifi_get_sta_hw_key_idx_external(index: u32, flags: u32) -> c_int;
    #[link_name = "esp_wifi_set_appie_internal"]
    fn esp_wifi_set_appie_internal_external(
        kind: u8,
        data: *mut u8,
        length: u16,
        flag: u8,
    ) -> c_int;
    #[link_name = "esp_wifi_unregister_wpa_cb_internal"]
    fn esp_wifi_unregister_wpa_cb_external() -> c_int;
    #[link_name = "esp_wifi_unregister_wpa2_cb_internal"]
    fn esp_wifi_unregister_wpa2_cb_external() -> c_int;
    fn wifi_get_macaddr(interface: u8, address: *mut u8) -> c_int;
    #[link_name = "wifi_init_completed"]
    fn wifi_init_completed_external() -> c_int;
    #[link_name = "wifi_nvs_commit"]
    fn wifi_nvs_commit_external() -> c_int;
    #[link_name = "wifi_nvs_get"]
    fn wifi_nvs_get_external() -> *mut u8;
    #[link_name = "wifi_nvs_set"]
    fn wifi_nvs_set_external(item: u32, value: *mut c_void, to_flash: u32) -> c_int;
    fn wifi_set_wps_start_flag(flag: u8) -> c_int;
    fn wifi_sta_reg_eapol_txdone_cb(callback: *mut c_void);
    #[cfg(not(port_name = "ieee80211_ioctl"))]
    fn ieee80211_ioctl(request: *mut c_void) -> c_int;
    fn ic_get_key(
        key: *mut u8,
        key_len: *mut c_int,
        key_idx: *mut c_int,
        sequence: *mut u8,
        hw_index: u8,
        address: *mut u8,
        address_len: u8,
    );
    fn wifi_ap_sta_sae_auth_done_process(request: *mut c_void) -> c_int;
    #[link_name = "wifi_set_rssi_threshold"]
    fn wifi_set_rssi_threshold_process(request: *mut c_void) -> c_int;
    fn wifi_set_wps_cb_process(request: *mut c_void) -> c_int;
    fn wifi_set_wps_status_process(request: *mut c_void) -> c_int;
    fn wifi_set_wps_type_process(request: *mut c_void) -> c_int;
    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
    fn memset(destination: *mut c_void, value: c_int, count: usize) -> *mut c_void;
    fn strncpy(destination: *mut u8, source: *const u8, count: usize) -> *mut u8;
    fn sprintf(destination: *mut u8, format: *const u8, ...) -> c_int;
    fn wifi_log(level: u32, module: u32, severity: u32, format: *const u8, ...);
    fn sta_is_11r_enabled() -> c_int;
    fn sta_is_wifi_ent_enabled() -> c_int;
    fn sta_is_wpa3_enabled() -> c_int;
    fn is_rsne_override_oui(ie: *const u8) -> c_int;
    #[link_name = "rsn_cipher"]
    fn rsn_cipher_external(selector: *const u8, output: *mut u8) -> u32;
    fn ieee80211_better_rsn_pairwise_cipher(cipher: u32) -> c_int;
    #[link_name = "chm_get_snd_chan_mode"]
    fn chm_get_snd_chan_mode_external(channel: u8) -> u32;
    #[link_name = "ieee80211_get_regdomain"]
    fn ieee80211_get_regdomain_external(country: *const u8) -> *const u8;
    fn phy_change_channel(frequency: u16, fixed: c_int, zero: c_int, mode: c_int);
    #[link_name = "current_task_is_wifi_task"]
    fn current_task_is_wifi_task_external() -> c_int;
    fn ic_disable_rx();
    fn ic_enable_rx();
    #[link_name = "wifi_set_rx_policy"]
    fn wifi_set_rx_policy_external(policy: u32);
    fn ic_register_config_cb(callback: *const ());
    fn ic_register_timer_post_cb(callback: *const ());
    fn ic_get_pp_hdl() -> *mut c_void;
    #[link_name = "ieee80211_ioctl_process"]
    fn ieee80211_ioctl_process_external(argument: *mut c_void) -> c_int;
    #[link_name = "ieee80211_timer_process"]
    fn ieee80211_timer_process_external(one: u32, two: u32, three: u32);
    #[link_name = "cnx_sta_scan_cmd"]
    fn cnx_sta_scan_cmd_external(argument: *mut c_void, flags: u32, list: *mut c_void) -> c_int;
    #[link_name = "wpa_crypto_funcs_init"]
    fn wpa_crypto_funcs_init_external(functions: *const c_void) -> c_int;
    #[link_name = "ieee80211_ifdetach"]
    fn ieee80211_ifdetach_external();
    fn ic_deinit();
    fn _do_wifi_disconnect() -> c_int;
    #[link_name = "esp_wifi_get_mode"]
    fn esp_wifi_get_mode_external(mode: *mut u32) -> c_int;
    #[link_name = "ieee80211_ifattach"]
    fn ieee80211_ifattach_external() -> c_int;
    fn ieee80211_output_init();
    fn ieee80211_pm_tx_null_process();
    fn ieee80211_timer_do_process();
    fn ic_register_pm_tx_null_cb(callback: *const ());
    fn ic_register_timer_cb(callback: *const ());
    #[link_name = "ieee80211_cnx_attach"]
    fn ieee80211_cnx_attach_external();
    fn ieee80211_empty_txq(interface: c_int);
    #[link_name = "scan_flush_all_tx_buf"]
    fn scan_flush_all_tx_buf_external(interface: c_int);
    fn ic_stop_sw_txq();
    fn ic_txq_empty() -> c_int;
    fn wifi_pmk_is_valid(pmk: *const u8) -> c_int;
    fn wifi_station_start(mac: *const u8) -> c_int;
    fn wifi_station_stop() -> c_int;
    fn wifi_sta_change_mac_internal(mac: *const u8, save: c_int);
    #[link_name = "ieee80211_action_vendor_reset_seq_state"]
    fn ieee80211_action_vendor_reset_seq_state_external();
    #[link_name = "wifi_is_stop_in_progress"]
    fn wifi_is_stop_in_progress_external() -> u8;
    #[link_name = "chm_get_current_band"]
    fn chm_get_current_band_ioctl() -> c_int;
    fn ieee80211_protocol_attach(vap: *mut u8, band: u8, mode: u32);
    #[link_name = "chm_set_snd_chan"]
    fn chm_set_snd_chan_external(channel: *mut u8);
    fn cnx_sta_connect_cmd(channel: u8) -> c_int;
    fn wifi_check_and_handle_rmac_timer_pending();
    #[link_name = "offchan_in_progress"]
    fn offchan_in_progress_external() -> c_int;
    #[link_name = "scan_cancel"]
    fn scan_cancel_external() -> c_int;
    #[cfg(not(port_name = "cnx_csa_cancel_pending_connect"))]
    fn cnx_csa_cancel_pending_connect();
    #[link_name = "cnx_remove_all_rc"]
    fn cnx_remove_all_rc_external();
    fn ieee80211_set_hmac_stop(value: c_int);
    fn pm_noise_check_enable();
    fn pm_noise_check_disable();
    fn pm_mac_wakeup();
    fn pm_mac_sleep();
    fn pm_disconnected_start();
    fn pm_disconnected_stop();
    fn ic_mac_init();
    fn ic_mac_deinit();
    #[link_name = "chm_init"]
    fn chm_init_external(argument: *mut c_void);
    #[link_name = "chm_deinit"]
    fn chm_deinit_external();
    fn ic_set_interrupt_handler();
    fn ic_clear_interrupt_handler();
    fn ic_stop_hw_txq();
    fn ic_set_beacon_int(interval: u32);
    fn ic_init(rx_buffers: u32, option: u32, enabled: u32) -> c_int;
    #[link_name = "wifi_reset_mac"]
    fn wifi_reset_mac_external();
    #[link_name = "chip_enable"]
    fn chip_enable_external();
    #[link_name = "chip_disable"]
    fn chip_disable_external();
    #[link_name = "wifi_stop_sw_txq"]
    fn wifi_stop_sw_txq_external() -> c_int;
    #[link_name = "cnx_remove_rc"]
    fn cnx_remove_rc_external(candidate: *mut u8);
    #[link_name = "ieee80211_setup_rateset"]
    fn ieee80211_setup_rateset_external(
        rates: *mut u8,
        basic: *mut c_void,
        extended: *mut c_void,
        flags: u32,
    );
    fn cnx_probe_rc_tx_cb(argument: *mut c_void);
    #[link_name = "wifi_log"]
    fn wifi_log_a0(level: u32, module: u32, severity: u32, format: *const u8, ...) -> usize;
    #[link_name = "chm_cancel_op"]
    fn chm_cancel_op_a0(argument: usize);
    fn esp_wifi_ap_get_sta_aid_local(argument: *mut c_void) -> c_int;
    fn esp_wifi_ipc_internal(config: *mut c_void, wait: c_int) -> c_int;
    fn esp_wifi_stop() -> c_int;
    fn ic_register_promis_rx_cb(callback: *mut c_void);
    fn ic_set_keep_alive_time(time: u32) -> c_int;
    fn ic_set_sleep_min_active_time(time: u32) -> c_int;
    fn ic_set_sleep_wait_broadcast_data_time(time: u32) -> c_int;
    #[link_name = "ieee80211_regdomain_check_channel"]
    fn ieee80211_regdomain_check_channel_external(channel: u8) -> c_int;
    fn pm_get_sleep_type() -> u32;
    #[link_name = "wifi_api_lock"]
    fn wifi_api_lock_external() -> c_int;
    #[link_name = "wifi_api_unlock"]
    fn wifi_api_unlock_external() -> c_int;
    #[link_name = "wifi_get_init_state"]
    fn wifi_get_init_state_external() -> c_int;
    fn wifi_clear_ap_list_process(request: *mut c_void) -> c_int;
    #[link_name = "wifi_disconnect_process"]
    fn wifi_disconnect_process_external(request: *mut c_void) -> c_int;
    fn wifi_restore_process(request: *mut c_void) -> c_int;
    fn wifi_set_mode_process(request: *mut c_void) -> c_int;
    fn wifi_start_process(request: *mut c_void) -> c_int;
    fn esp_wifi_sta_get_aid_local(aid: *mut u16) -> c_int;
    fn esp_wifi_sta_get_negotiated_phymode_local(phymode: *mut c_void) -> c_int;
    fn esp_wifi_get_inactive_time_local(arguments: *mut c_void) -> c_int;
    fn phy_get_most_tpw() -> i8;
    fn wifi_connect_process(request: *mut c_void) -> c_int;
    fn wifi_scan_stop_process(request: *mut c_void) -> c_int;
    fn wifi_set_promis_process(request: *mut c_void) -> c_int;
    fn wifi_set_event_mask(request: *mut c_void) -> c_int;
    fn wifi_set_channel_process(request: *mut c_void) -> c_int;
    fn wifi_set_dynamic_cs_process(request: *mut c_void) -> c_int;
    fn wifi_set_vnd_ie_cb_process(request: *mut c_void) -> c_int;
    fn wifi_deauth_sta_process(request: *mut c_void) -> c_int;
    fn wifi_force_wakeup_process(request: *mut c_void) -> c_int;
    fn wifi_get_channel_process(request: *mut c_void) -> c_int;
    fn wifi_offchan_cancel_process(request: *mut c_void) -> c_int;
    fn wifi_set_max_tpw(request: *mut c_void) -> c_int;
    fn wifi_set_ps_process(request: *mut c_void) -> c_int;
    fn wifi_get_sta_list_process(request: *mut c_void) -> c_int;
    fn wifi_station_get_config_local(config: *mut c_void) -> c_int;
    fn wifi_get_country(request: *mut c_void) -> c_int;
    fn wifi_get_scan_params_process(request: *mut c_void) -> c_int;
    #[link_name = "ieee80211_regdomain_update"]
    fn ieee80211_regdomain_update_external(state: *mut u8, country: *const u8) -> c_int;
    #[link_name = "ieee80211_regdomain_get_country"]
    fn regdomain_country_external() -> *mut WifiCountry;
    #[link_name = "ieee80211_get_regdomain"]
    fn get_regdomain_external(country: *const u8) -> *const u8;
    #[link_name = "get_channel_max_bandwidth"]
    fn get_channel_max_bandwidth_external(channel: u8, rd: *const u8) -> u32;
    #[link_name = "ieee80211_regdomain_min_chan"]
    fn regdomain_min_external(band: u32) -> u8;
    #[link_name = "ieee80211_regdomain_max_chan"]
    fn regdomain_max_external(band: u32) -> u8;
    #[link_name = "ieee80211_regdomain_ap_min_chan"]
    fn regdomain_ap_min_external(band: u32) -> u8;
    #[link_name = "ieee80211_regdomain_ap_max_chan"]
    fn regdomain_ap_max_external(band: u32) -> u8;
    #[link_name = "chm_check_channel_is_valid"]
    fn chm_check_channel_external(channel: u8) -> c_int;
    #[link_name = "chm_get_band_from_chan"]
    fn chm_get_band_external(channel: u8) -> u32;
    #[link_name = "ieee80211_regdomain_chan_in_range"]
    fn ieee80211_regdomain_chan_in_range_external(channel: u32) -> u32;
    fn memcmp(left: *const c_void, right: *const c_void, count: usize) -> c_int;
    #[link_name = "chm_cancel_op"]
    fn chm_cancel_op_external();
    #[link_name = "chm_end_op"]
    fn chm_end_op_external(status: u32);
    #[link_name = "chm_end_op_timeout"]
    fn chm_end_op_timeout_external(argument: *mut c_void);
    #[link_name = "chm_change_channel"]
    fn chm_change_channel_external();
    #[link_name = "chm_get_chan_info"]
    fn chm_get_chan_info_external(channel: u8) -> *mut u8;
    #[link_name = "chm_set_current_channel"]
    fn chm_set_current_channel_external(channel: *const u8);
    #[link_name = "chm_set_home_channel"]
    fn chm_set_home_channel_external(channel: *const u8);
    #[link_name = "chm_mhz2num"]
    fn chm_mhz2num_external(mhz: u16, flags: u32) -> u8;
    #[link_name = "ieee80211_regdomain_update"]
    fn regdomain_update_external(dst: *mut u8, ie: *const u8) -> c_int;
    #[link_name = "ieee80211_update_phy_country"]
    fn ieee80211_update_phy_country_external() -> c_int;
    #[link_name = "chm_get_current_band"]
    fn chm_get_current_band_external() -> c_int;
    fn ic_set_current_channel(channel: *const u8);
    fn chm_phy_change_channel(frequency: u16, bandwidth: c_int);
    #[link_name = "wifi_event_post"]
    fn wifi_event_post_external(event: c_int, data: *const c_void, size: u32);
    fn ieee80211_freedom_inside_cb(buffer: *mut u8);
    fn ic_register_tx_cb(callback: *const (), kind: u32, argument: u32);
    fn pp_unregister_tx_cb(kind: u32);
    #[link_name = "ieee80211_recv_action_register"]
    fn ieee80211_recv_action_register_external(
        category: c_int,
        action: c_int,
        callback: *const (),
    ) -> c_int;
    #[link_name = "ieee80211_send_action_register"]
    fn ieee80211_send_action_register_external(
        category: c_int,
        action: c_int,
        callback: *const (),
    ) -> c_int;
    fn ieee80211_recv_sa_query_req();
    fn ieee80211_recv_sa_query_resp();
    fn ieee80211_send_sa_query_req();
    fn ieee80211_send_sa_query_resp();
    #[link_name = "ieee80211_find_elem_match"]
    fn ieee80211_find_elem_match_external(
        id: u8,
        elements: *const u8,
        length: c_int,
        pattern: *const u8,
        pattern_length: c_int,
        pattern_offset: c_int,
    ) -> *const u8;
    #[link_name = "ieee80211_find_elem"]
    fn ieee80211_find_elem_external(id: u8, elements: *const u8, length: c_int) -> *const u8;
    #[link_name = "ieee80211_phy_init"]
    fn ieee80211_phy_init_external(vap: *mut u8, band: u32, mode: u32) -> c_int;
    #[link_name = "ieee80211_crypto_attach"]
    fn ieee80211_crypto_attach_external(ic: *mut u8);
    #[link_name = "ieee80211_proto_attach"]
    fn ieee80211_proto_attach_external(ic: *mut u8);
    fn ieee80211_ht_attach(vap: *mut u8);
    fn ieee80211_ht_deattach(vap: *mut u8);
    #[link_name = "ieee80211_scan_attach"]
    fn ieee80211_scan_attach_external(ic: *mut u8);
    #[link_name = "ieee80211_scan_deattach"]
    fn ieee80211_scan_deattach_external();
    #[link_name = "ieee80211_action_vendor_spec_attach"]
    fn ieee80211_action_vendor_spec_attach_external();
    fn ieee80211_ftm_attach();
    fn ieee80211_ftm_detach();
    #[link_name = "ieee80211_rfid_locp_recv_reset"]
    fn ieee80211_rfid_locp_recv_reset_external();
    #[link_name = "ieee80211_phy_deinit"]
    fn ieee80211_phy_deinit_external() -> c_int;
    fn sta_rx_cb();
    fn sta_michael_mic_failure();
    fn ic_register_rx_cb(callback: *const (), interface: c_int);
    fn ic_register_michael_mic_failure_cb(callback: *const ());
    fn ic_set_interface(interface: c_int, vap: *mut u8);
    fn cnx_clear_blacklist();
    fn cnx_remove_all_rc();
    #[link_name = "ieee80211_rate_ref_init"]
    fn ieee80211_rate_ref_init_external();
    #[link_name = "ieee80211_user_ie_init"]
    fn ieee80211_user_ie_init_external();
    #[link_name = "ieee80211_freedom_init"]
    fn ieee80211_freedom_init_external();
    #[link_name = "ieee80211_freedom_deinit"]
    fn ieee80211_freedom_deinit_external();
    #[link_name = "ieee80211_setup_pmf"]
    fn ieee80211_setup_pmf_external();
    #[link_name = "wifi_create_sta"]
    fn wifi_create_sta_external() -> c_int;
    #[link_name = "wifi_destroy_sta"]
    fn wifi_destroy_sta_external();
    #[link_name = "scan_reset_default_app_params"]
    fn scan_reset_default_app_params_external();
    fn scan_inter_channel_timeout(argument: *mut c_void);
    fn scan_enter_oper_channel(argument: *mut c_void);
    fn sta_get_owe_data() -> *mut u8;
    #[link_name = "ieee80211w_get_igtk_from_keyidx"]
    fn ieee80211w_get_igtk_from_keyidx_external(interface: u32, key_index: u32) -> *mut u8;
    #[link_name = "ieee80211w_get_active_igtk_key_id"]
    fn ieee80211w_get_active_igtk_key_id_external(interface: u32) -> u16;
    fn recv_inval(argument: *mut u8, first: *const u8, body: *const u8, last: *const u8) -> c_int;
    fn ieee80211_is_action_category_robust(category: c_int) -> c_int;
    #[link_name = "ieee80211_crypto_bip_encrypt"]
    fn ieee80211_crypto_bip_encrypt_external(interface: u32, packet: *mut u8, cipher: u32)
    -> c_int;
    fn scan_parse_owe_opclass_chan(ie: *const u8, opclass: *mut u8, channel: *mut u8) -> c_int;
    #[cfg(not(port_name = "scan_add_owe_channel"))]
    fn scan_add_owe_channel(channel: u8);
    #[cfg(not(port_name = "scan_check_hidden"))]
    fn scan_check_hidden(ssid: *const u8) -> c_int;
    #[link_name = "scan_send_probe"]
    fn scan_send_probe_external() -> c_int;
    fn sta_support_auto_mode_connect_passive_channel_hidden_ap() -> c_int;
    #[link_name = "ieee80211_regdomain_is_active_scan"]
    fn ieee80211_regdomain_is_active_scan_external(channel: u32) -> c_int;
    #[cfg(not(port_name = "scan_owe_trans_bssid_valid"))]
    fn scan_owe_trans_bssid_valid(transition_bssid: *const u8, bssid: *const u8) -> c_int;
    #[cfg(not(port_name = "check_bss_queue"))]
    fn check_bss_queue(bssid: *const u8) -> c_int;
    fn scan_add_ssid(
        frame: *const u8,
        parsed: *const u8,
        rssi: c_int,
        rx_info: c_int,
        rx_flag: u32,
        ftm: u32,
    );
    fn scan_add_ssid_do(
        entry: *mut u8,
        frame: *const u8,
        parsed: *const u8,
        rssi: c_int,
        rx_info: c_int,
        rx_flag: u32,
    );
    fn scan_parse_ht2040_coex(parsed: *const u8) -> c_int;
    #[cfg(not(port_name = "scan_fill_wps_scan_ie"))]
    fn scan_fill_wps_scan_ie(parsed: *const u8, output: *mut u8) -> c_int;
    #[link_name = "scan_profile_check"]
    fn scan_profile_check_external(
        frame: *const u8,
        profile: *mut u8,
        flag: u32,
        transition: u32,
    ) -> c_int;
    #[link_name = "scan_update_scan_history"]
    fn scan_update_scan_history_external(
        ssid: *const u8,
        channel: u8,
        length: u32,
        ftm: u8,
    ) -> c_int;
    #[cfg(not(port_name = "owe_trans_data_del"))]
    fn owe_trans_data_del() -> c_int;
    fn cnx_bss_alloc(bssid: *const u8, rssi: c_int, phy: u8) -> *mut u8;
    fn cnx_bss_init(node: *mut u8, vif: *mut u8, retained_phy: u32);
    #[cfg(not(port_name = "cnx_rc_update_rssi"))]
    fn cnx_rc_update_rssi(node: *mut u8, rssi: c_int, weight: c_int);
    #[cfg(not(port_name = "cnx_rc_update_state_metric"))]
    fn cnx_rc_update_state_metric(node: *mut u8, metric: c_int, update: c_int);
    #[cfg(not(port_name = "cnx_rc_update_age"))]
    fn cnx_rc_update_age(node: *mut u8, age: c_int, update: c_int);
    #[cfg(not(port_name = "cnx_update_bss"))]
    fn cnx_update_bss(node: *mut u8, parsed: *const u8, frame: *const u8);
    #[link_name = "ieee80211_amsdu_negotiate"]
    fn ieee80211_amsdu_negotiate_external(node: *mut u8, capable: u8, required: u8);
    fn cnx_update_bss_more(node: *mut u8, parsed: *const u8, flag: u32);
    fn cnx_add_rc(node: *mut u8) -> c_int;
    #[link_name = "scan_reset_cipher_and_akm"]
    fn scan_reset_cipher_and_akm_external();
    #[link_name = "ieee80211_parse_rsn"]
    fn ieee80211_parse_rsn_external(profile: *mut u8, ie: *const u8) -> c_int;
    fn ieee80211_parse_wpa(profile: *mut u8) -> c_int;
    fn ieee80211_parse_wapi(profile: *mut u8) -> c_int;
    #[link_name = "ieee80211_cipher_name"]
    fn ieee80211_cipher_name_external(cipher: u32) -> *const u8;
    #[link_name = "wifi_sta_get_prof_password"]
    fn wifi_sta_get_prof_password_external() -> *mut u8;
    #[link_name = "cnx_get_authtype_strength"]
    fn cnx_get_authtype_strength_external(authentication: u32) -> i8;
    #[cfg(not(port_name = "cnx_check_bssid_in_blacklist"))]
    fn cnx_check_bssid_in_blacklist(address: *const u8) -> c_int;
    #[link_name = "chm_get_channel_index"]
    fn chm_get_channel_index_external(channel: u8) -> u32;
    fn scan_set_global_scan_times();
    #[link_name = "scan_reset_offchan_duration"]
    fn scan_reset_offchan_duration_external();
    fn scan_enter_oper_channel_handler(argument: u32, status: u32);
    #[link_name = "scan_pm_offchan"]
    fn scan_pm_offchan_external(callback: *const ()) -> c_int;
    fn ic_tx_pkt(packet: *mut u8) -> c_int;
    fn ic_ebuf_recycle_tx(packet: *mut u8);
    #[link_name = "ieee80211_sta_is_connected"]
    fn ieee80211_sta_is_connected_external() -> c_int;
    fn scan_next_channel();
    #[link_name = "scan_start"]
    fn scan_start_external(scan_type: u32, priority: u32, callback: u32, argument: u32) -> c_int;
    #[link_name = "scan_set_max_offchan_duration"]
    fn scan_set_max_offchan_duration_external(duration: u32);
    #[link_name = "scan_set_default_params"]
    fn scan_set_default_params_external(params: *mut u8) -> c_int;
    #[link_name = "scan_inter_channel_timeout_process"]
    fn scan_inter_channel_timeout_process_external(argument: u32);
    #[link_name = "clear_bss_queue"]
    fn clear_bss_queue_external();
    #[link_name = "free_bss_info"]
    fn free_bss_info_external(entry: *mut c_void);
    fn ppCheckTxIdle(queue: u32) -> c_int;
    fn pm_offchan_is_waiting() -> c_int;
    fn pm_offchan_execute_ready_cb(status: u32);
    #[link_name = "chm_return_home_channel"]
    fn chm_return_home_channel_external();
    fn pm_on_channel();
    fn wifi_scan_restore_random_mac();
    fn pm_on_coex_schm_status_config(status: u32);
    fn pm_on_coex_schm_process_restart();
    #[link_name = "chm_start_op"]
    fn chm_start_op_external(
        operation: *const u8,
        minimum: u32,
        maximum: u32,
        start: *const (),
        end: *const (),
        argument: *mut c_void,
    ) -> c_int;
    fn scan_op_start(operation: *const u8, argument: u32);
    fn scan_op_end(operation: u32, status: u32);
    fn pm_is_open() -> c_int;
    fn pm_is_force_return_home_chan() -> c_int;
    fn sta_reset_beacon_timeout();
    fn pm_coex_customized_wifi_time_slice(low: u32, high: u32, duration: u32, flags: u32);
    fn pm_coex_update_wifi_time_slice_state(low: u32, high: u32, state: u32);
    #[link_name = "scan_build_chan_list"]
    fn scan_build_chan_list_external(flags: u32, channel: u8) -> c_int;
    #[link_name = "chm_get_home_channel"]
    fn chm_get_home_channel_external() -> *mut u8;
    #[link_name = "ieee80211_regdomain_update_in_scan"]
    fn ieee80211_regdomain_update_in_scan_external(entry: *mut u8, country: *const u8);
    fn wifi_nvs_cfg_init() -> c_int;
    fn wifi_nvs_load(restore: c_int) -> c_int;
    #[link_name = "wifi_nvs_deinit"]
    fn wifi_nvs_deinit_external();
    fn cnx_node_is_existing(node: *mut u8) -> c_int;
    fn ieee80211_send_mgmt(node: *mut u8, subtype: u32, reason: u32) -> c_int;
    #[link_name = "pwrsave_flushq"]
    fn pwrsave_flushq_external(node: *mut u8, argument: u32);
    fn cnx_node_leave(node: *mut u8);
    fn create_new_bss_for_sa_query_failed_sta(mac: *const u8);
    fn free_mac_info(entry: *mut u8);
    #[link_name = "hostap_query_mac_in_list"]
    fn hostap_query_mac_in_list_external(mac: *const u8, kind: u32) -> c_int;
    #[link_name = "hostap_del_mac_info_from_list"]
    fn hostap_del_mac_info_from_list_external(mac: *const u8, kind: u32) -> c_int;
    fn ic_interface_enabled(interface: u32) -> c_int;
    fn esp_mesh_get_running_active_duty_cycle() -> u8;
    fn wifi_mesh_event_post(event: u32, data: *mut c_void, size: u32);
    fn ieee80211_beacon_alloc(bss: *mut c_void, scratch: *mut c_void) -> *mut u8;
    #[link_name = "chm_get_home_channel"]
    fn chm_get_home_channel_beacon() -> *mut u8;
    fn hal_get_tsf_time(interface: u32) -> i64;
    #[link_name = "chm_is_at_home_channel"]
    fn chm_is_at_home_channel_external() -> c_int;
    fn wifi_gpio_debug(kind: u32, value: u32);
    fn ic_get_next_tbtt() -> u32;
    fn __divdi3(left: i64, right: i64) -> i64;
    fn __moddi3(left: i64, right: i64) -> i64;
    fn ieee80211_psq_find_max_bss() -> *mut u8;
    fn ieee80211_psq_drop_one_pkt(node: *mut u8);
    fn ieee80211_psq_send_one_pkt(node: *mut u8);
    #[link_name = "ieee80211_psq_is_buff_pkt"]
    fn ieee80211_psq_is_buff_pkt_external(queue: *mut u8) -> c_int;
    #[link_name = "ieee80211_set_tim"]
    fn ieee80211_set_tim_external(node: *mut u8, set: c_int) -> c_int;
    fn wifi_register_mgmt_frame(request: *mut c_void) -> c_int;
    fn wifi_send_mgmt_frame(request: *mut c_void) -> c_int;
    fn wifi_set_appie_process(request: *mut c_void) -> c_int;
    #[link_name = "wifi_sta_connect_internal_process"]
    fn wifi_sta_connect_internal_process_external(request: *mut c_void) -> c_int;
    #[cfg(not(port_name = "cnx_rc_search"))]
    fn cnx_rc_search(address: *mut u8) -> *mut u8;
    #[link_name = "ieee80211_set_gtk"]
    fn ieee80211_set_gtk_external(address: *const u8, gtk: u8) -> c_int;
    #[link_name = "ieee80211_get_ptk"]
    fn ieee80211_get_ptk_external(address: *const u8) -> u8;
    fn ic_del_key(index: c_int);
    fn ic_del_ptk_and_gtk_alg(interface: u32);
    #[link_name = "ieee80211_get_spp"]
    fn ieee80211_get_spp_external(selector: u32, address: *const u8) -> u8;
    fn ic_set_key(
        interface: u32,
        algorithm: u8,
        key_index: u8,
        address: *const u8,
        hardware_index: u8,
        material: *mut u8,
        material_length: u8,
        no_pmf: u32,
        spp: u32,
    );
    fn ppClearRxFragment();
    #[link_name = "wifi_init_key"]
    fn wifi_init_key_external(key: *mut u8);
    #[link_name = "ieee80211_set_key"]
    fn ieee80211_set_key_external(index: u32, key: *mut c_void) -> c_int;
    #[link_name = "ieee80211_set_sta_gtk_index"]
    fn ieee80211_set_sta_gtk_index_external(key_index: u8, hardware_index: u8);
    #[link_name = "ppInstallKey"]
    fn pp_install_key_external(
        algorithm: c_int,
        address: *mut u8,
        key_index: c_int,
        mode: c_int,
        sequence: *mut u8,
        sequence_length: usize,
        material: *mut u8,
        material_length: usize,
        hardware_index: c_int,
    ) -> c_int;
    fn ic_set_mac(interface: u32, address: *const u8);
    fn ic_set_sta(interface: u32, node: *mut u8);
    fn ic_set_bssid(interface: u32, address: *const u8);
    fn ic_set_rx_policy(interface: u32, policy: u32, bssid: u32, data: u32);
    fn ic_set_rx_policy_ubssid_check(interface: u32, enabled: u32);
    #[link_name = "ieee80211_is_lr_only"]
    fn ieee80211_is_lr_only_external(node: *const u8) -> c_int;
    #[link_name = "ieee80211_is_support_rate"]
    fn ieee80211_is_support_rate_external(
        rates: *const u8,
        extended_rates: *const u8,
        rate: u8,
    ) -> c_int;
    fn pm_offchan_ready_or_defer(callback: *const (), argument: u32) -> c_int;
    fn strncmp(left: *const u8, right: *const u8, count: usize) -> c_int;
    fn strlen(string: *const u8) -> usize;
    fn strcpy(destination: *mut u8, source: *const u8) -> *mut u8;
    fn roundup2(value: u32, alignment: u32) -> u32;
    fn ic_ebuf_alloc(interface: u32, class: u32, size: u32) -> *mut u8;
    fn ic_ebuf_recycle_rx(packet: *mut u8);
    fn ieee80211_gettid(frame: *const u8) -> u8;
    fn send_inval(node: *mut u8, category: c_int, action: c_int, argument: *mut c_void) -> c_int;
    fn ieee80211_recv_action_vendor_spec(
        argument: *mut c_void,
        first: *mut u8,
        second: *mut u8,
        third: *mut u8,
    ) -> c_int;
    fn esp_wifi_vnd_lora_enable(interface: c_int);
    fn esp_wifi_vnd_lora_disable(interface: c_int);
    #[cfg(not(port_name = "ieee80211_setup_ratetable"))]
    fn ieee80211_setup_ratetable(interface: *mut u8, selector: u32, mode: u32) -> c_int;
    fn ic_trc_update_ifx_phy_mode(interface: c_int, mode: c_int);
    fn wDev_enable_low_rate();
    fn wDev_disable_low_rate();
    fn ieee80211_sta_new_state(ic: *mut u8, state: u32, argument: u32);
    #[link_name = "ieee80211_unregister_wapi_cb"]
    fn ieee80211_unregister_wapi_cb_external() -> c_int;
    #[link_name = "ic_del_key"]
    fn ic_del_key_three(index: u32, address: *mut u8, flags: u32) -> c_int;
    #[link_name = "ic_get_key"]
    fn ic_get_key_seven(
        out0: *mut u8,
        out1: *mut u32,
        out2: *mut u32,
        bytes: *mut u8,
        key_type: u32,
        key_index: u32,
        key_flags: u32,
    ) -> c_int;
    #[link_name = "ic_set_key"]
    fn ic_set_key_nine(
        arg0: u32,
        arg1: u32,
        arg2: u32,
        arg3: *mut u8,
        arg4: u32,
        arg5: u32,
        arg6: u32,
        no_pmf: u32,
        spp: u32,
    ) -> c_int;
    fn net80211_printf(format: *const u8, ...) -> c_int;
    #[link_name = "wifi_sta_get_bss_channel_process"]
    fn wifi_sta_get_bss_channel_process_external(argument: *mut c_void) -> c_int;
    fn wifi_ap_remove_sta_node_process(argument: *mut c_void) -> c_int;
    fn wifi_wpa2_ent_enable_process(argument: *mut c_void) -> c_int;
    fn wifi_wpa2_ent_disable_process(argument: *mut c_void) -> c_int;
    fn wifi_roc_process(argument: *mut c_void) -> c_int;
    fn wifi_action_tx_process(argument: *mut c_void) -> c_int;
    fn esp_mesh_map_deauth(address: *mut u8, reason: u32) -> c_int;
    fn esp_wifi_get_country_code(country: *mut u8) -> c_int;
    fn esp_wifi_get_band_mode(mode: *mut u32) -> c_int;
    fn ieee80211_tx_mgt_cb();
    fn ic_set_ac_param(ac: u8, aifs: u8, cw_min: u8, cw_max: u8, txop: u16);
    fn pp_post(event: u32, message: *mut c_void) -> c_int;
    #[cfg(not(port_name = "chm_acquire_lock"))]
    fn chm_acquire_lock(priority: u32, callback: *const (), argument: *mut c_void) -> c_int;
    fn pm_wake_up();
    fn pm_wake_done();
    fn roc_op_end(argument: *mut c_void, status: u32);
    fn roc_sess_handler(session: *mut u8, status: u32);
    fn scan_done(argument: u32, status: u32);
    fn scan_start_handler(argument: u32, status: u32);
    fn scan_owe_pref_chan() -> c_int;
    #[link_name = "wifi_check_chan_param"]
    fn wifi_check_chan_param_external(channel: u8, secondary: u32) -> c_int;
    #[link_name = "chm_get_current_channel"]
    fn chm_get_current_channel_external() -> *mut u8;
    #[link_name = "chm_release_lock"]
    fn chm_release_lock_external();
    fn ieee80211_send_probereq(
        node: *mut u8,
        source: *const u8,
        destination: *const u8,
        bssid: *const u8,
        ssid: *const u8,
        ssid_len: u8,
        scan: u32,
        lr: u32,
    ) -> c_int;
}

#[repr(C)]
struct WifiCountry {
    cc: [u8; 3],
    schan: u8,
    nchan: u8,
    max_tx_power: i8,
    reserved: [u8; 2],
    policy: u32,
}

#[cfg(rust_trace)]
#[inline(always)]
unsafe fn trace_entry(function: *const ()) {
    let caller: usize;
    unsafe {
        asm!("mv {caller}, ra", caller = out(reg) caller, options(nomem, nostack));
        __cyg_profile_func_enter(function, caller as *const ());
    }
}

macro_rules! trace_entry {
    ($function:ident) => {
        #[cfg(rust_trace)]
        unsafe {
            crate::trace_entry($function as *const ());
        }
    };
}

#[cfg(any(
    port_name = "ieee80211_add_ie_vendor_esp_head",
    port_name = "ieee80211_add_ie_vendor_esp_now_head",
    port_name = "ieee80211_add_ie_vendor_esp_mesh_group",
    port_name = "ieee80211_add_ie_vendor_esp_simple_pair",
    port_name = "ieee80211_add_ie_vendor_esp_freq_annon",
    port_name = "ieee80211_add_ie_vendor_esp_now",
    port_name = "ieee80211_add_ie_vendor_esp_ssid",
    port_name = "ieee80211_add_ie_vendor_esp_manufacturer",
))]
mod ieee80211_ie_vendor;

#[cfg(any(
    port_name = "send_inval",
    port_name = "recv_inval",
    port_name = "ieee80211_send_action_unregister",
    port_name = "ieee80211_recv_action_unregister",
))]
mod ieee80211_action;

#[cfg(any(port_name = "ieee80211_gettid", port_name = "ieee80211_wme_initparams"))]
mod ieee80211_proto;

#[cfg(any(
    port_name = "dbg_hmac_statis_dump",
    port_name = "dbg_hmac_rxtx_statis_dump",
    port_name = "wifi_log"
))]
mod ieee80211_debug;

#[cfg(any(
    port_name = "ieee80211_ampdu_age_handle",
    port_name = "ieee80211_ap_sa_query_timeout",
    port_name = "ieee80211_ap_try_sa_query",
    port_name = "ieee80211_chm_dwell",
    port_name = "ieee80211_csa",
    port_name = "ieee80211_hostap_handle",
    port_name = "ieee80211_register_hostap_timer",
    port_name = "ieee80211_scan_enter_op_chan",
    port_name = "ieee80211_send_beacon",
    port_name = "ieee80211_timer_do_process"
))]
mod ieee80211_timer;

#[cfg(any(
    port_name = "addba_stop_timeout",
    port_name = "ampdu_alloc_rx_ba_index",
    port_name = "ampdu_free_rx_ba_index",
    port_name = "ampdu_tx_stop",
    port_name = "ht_action_output",
    port_name = "ieee80211_add_htcap",
    port_name = "ieee80211_add_htcap_body",
    port_name = "ieee80211_add_htinfo",
    port_name = "ieee80211_add_htinfo_body",
    port_name = "ieee80211_ampdu_age_all",
    port_name = "ieee80211_ampdu_enable",
    port_name = "ieee80211_ampdu_timeout",
    port_name = "ieee80211_ht_node_cleanup",
    port_name = "ieee80211_ht_node_init",
    port_name = "ieee80211_ht_deattach",
    port_name = "ieee80211_ht_updatehtcap",
    port_name = "ieee80211_has_ht40_bss",
    port_name = "hostap_ht_operation_update",
    port_name = "addba_get_rap_from_private",
    port_name = "addba_response_txcb",
    port_name = "ampdu_dispatch",
    port_name = "ieee80211_ampdu_reorder",
    port_name = "ht_recv_action_ba_addba_request",
    port_name = "ht_recv_action_ba_addba_response",
    port_name = "ht_recv_action_ba_delba",
    port_name = "ht_send_action_ba_addba",
    port_name = "ieee80211_ampdu_request",
    port_name = "ieee80211_ht_attach",
    port_name = "ieee80211_ht_updateparams",
    port_name = "ieee80211_parse_htcap",
    port_name = "ieee80211_update_channel",
))]
mod ieee80211_ht_member;

#[cfg(any(
    port_name = "ieee80211_parse_wmeparams",
    port_name = "ieee80211_sta_tx_disconnect_cb",
    port_name = "ieee80211_wme_standard_ac_to_esp_ac",
    port_name = "reset_cs_thres",
    port_name = "sta_auth_open",
    port_name = "sta_auth_sae",
    port_name = "sta_bip_check",
    port_name = "sta_eapol_txdone_cb",
    port_name = "sta_get_owe_data",
    port_name = "sta_is_bss_max_idle_enabled",
    port_name = "sta_is_wifi_ent_enabled",
    port_name = "sta_is_wpa3_enabled",
    port_name = "sta_rx_cb",
    port_name = "sta_rx_csa",
    port_name = "sta_support_auto_mode_connect_passive_channel_hidden_ap",
    port_name = "sta_update_power_off_reset_flag",
    port_name = "wifi_sta_reg_eapol_txdone_cb",
    port_name = "wifi_sta_reg_rxcb",
    port_name = "wifi_station_start",
    port_name = "wifi_station_stop",
))]
mod ieee80211_sta_member;

#[cfg(any(
    port_name = "send_wake_null_timeout",
    port_name = "sta_sa_query_timeout",
    port_name = "sta_try_sa_query",
    port_name = "sta_assoc_comeback",
    port_name = "send_wake_null_timeout_process",
    port_name = "sta_is_11r_enabled",
    port_name = "sta_recv_ctl",
    port_name = "ieee80211_parse_obss_scan_param",
    port_name = "ieee80211_set_bss_max_idle_period",
    port_name = "sta_michael_mic_failure",
    port_name = "sta_auth_ft",
    port_name = "sta_retry_assoc",
    port_name = "sta_sa_query_process_timeout",
    port_name = "sta_try_sa_query_process",
    port_name = "update_cs_thres",
    port_name = "sta_auth_shared",
    port_name = "sta_rx_eapol",
    port_name = "sta_input",
    port_name = "sta_recv_assoc",
))]
mod ieee80211_sta_rx;

#[cfg(any(
    port_name = "ftm_get_resp_session_for_peer",
    port_name = "ftm_initiator_cleanup",
    port_name = "ftm_initiator_negotiate_session",
    port_name = "ftm_initiator_on_disconnect",
    port_name = "ftm_initiator_post_event",
    port_name = "ftm_initiator_session_abort",
    port_name = "ftm_initiator_session_end",
    port_name = "ftm_is_initiator_supported",
    port_name = "ftm_is_responder_supported",
    port_name = "ftm_parse_data",
    port_name = "ftm_responder_cleanup",
    port_name = "ftm_responder_on_peer_leave",
    port_name = "ieee80211_ftm_attach",
    port_name = "ieee80211_ftm_detach"
))]
mod ieee80211_ftm;

#[cfg(any(
    port_name = "ieee80211_freedom_inside_cb",
    port_name = "ieee80211_get_tx_info_from_eb",
    port_name = "ieee80211_recv_sa_query_req",
    port_name = "ieee80211_send_sa_query",
    port_name = "ieee80211_send_sa_query_req",
    port_name = "ieee80211_send_sa_query_resp",
    port_name = "wifi_create_softap",
    port_name = "wifi_destroy_softap"
))]
mod ieee80211_core;

#[cfg(any(
    port_name = "wifi_nvs_cfg_init",
    port_name = "wifi_nvs_cfg_item_init",
    port_name = "wifi_nvs_load",
    port_name = "wifi_nvs_restore",
    port_name = "wifi_nvs_validate_ap_chan",
    port_name = "wifi_nvs_validate_ap_password",
    port_name = "wifi_nvs_validate_ap_ssid",
    port_name = "wifi_nvs_validate_country",
    port_name = "wifi_nvs_validate_sta_password",
    port_name = "wifi_nvs_validate_sta_sae_identifier",
))]
mod ieee80211_nvs_member;

#[cfg(any(
    port_name = "offchan_action_tx_req",
    port_name = "offchan_action_tx_sess_handler",
    port_name = "offchan_trigger_in_progress",
    port_name = "offchan_txop_end",
    port_name = "offchan_txop_start",
    port_name = "roc_op_end",
    port_name = "roc_op_start",
    port_name = "roc_sess_handler",
))]
mod wl_offchan;

#[cfg(any(
    port_name = "wep_encap",
    port_name = "wep_decap",
    port_name = "tkip_encap",
    port_name = "tkip_decap",
))]
mod ieee80211_crypto_legacy;

#[cfg(any(port_name = "gcmp_decap", port_name = "gcmp_encap"))]
mod ieee80211_crypto_gcmp;

#[cfg(any(
    port_name = "ccmp_decap",
    port_name = "ccmp_encap",
    port_name = "ieee80211_ccmp_encrypt",
    port_name = "ieee80211_decrypt_espnow_pkt"
))]
mod ieee80211_crypto_ccmp;

#[cfg(any(port_name = "sms4_decap", port_name = "sms4_encap"))]
mod ieee80211_crypto_sms4;

#[cfg(any(
    port_name = "is_rsne_override_oui",
    port_name = "ieee80211_rsn_cipher_priority",
    port_name = "ieee80211_better_rsn_pairwise_cipher",
    port_name = "wpa_cipher",
    port_name = "ieee80211_deliver_data",
    port_name = "ieee80211_is_11b_rate",
    port_name = "ieee80211_alloc_challenge",
    port_name = "ieee80211_parse_wpa",
    port_name = "ieee80211_parse_wapi"
))]
mod ieee80211_input;

#[cfg(any(
    port_name = "ieee80211_psq_cleanup",
    port_name = "ieee80211_psq_find_max_bss",
    port_name = "ieee80211_psq_take_head",
    port_name = "ieee80211_psq_take_tail",
    port_name = "ieee80211_psq_drop_one_pkt",
    port_name = "ieee80211_psq_send_one_pkt"
))]
mod ieee80211_power;

#[cfg(any(
    port_name = "ieee80211_rfid_locp_recv_open",
    port_name = "ieee80211_rfid_locp_recv_close",
    port_name = "ieee80211_rfid_locp_recv",
    port_name = "register_ieee80211_rfid_locp_recv_cb",
    port_name = "unregister_ieee80211_rfid_locp_recv_cb"
))]
mod ieee80211_rfid;

#[cfg(any(
    port_name = "ieee80211_crypto_available",
    port_name = "ieee80211_crypto_bip_encrypt_with_key",
    port_name = "ieee80211_crypto_bip_verify_with_key",
    port_name = "ieee80211_crypto_encap",
    port_name = "ieee80211_crypto_gmac_decrypt",
    port_name = "ieee80211_crypto_setkey"
))]
mod ieee80211_crypto;

#[cfg(any(
    port_name = "get_iav_key",
    port_name = "ieee80211_action_vendor_reset_seq_state",
    port_name = "ieee80211_add_action_vendor_spec_esp",
    port_name = "ieee80211_alloc_action_vendor_spec",
    port_name = "ieee80211_construct_action_vendor_spec",
    port_name = "ieee80211_recv_action_vendor_esp_now",
    port_name = "ieee80211_recv_action_vendor_spec",
    port_name = "ieee80211_send_action_vendor_spec",
    port_name = "register_ieee80211_action_vendor_get_key_cb",
    port_name = "register_ieee80211_action_vendor_spec_cb",
    port_name = "unregister_ieee80211_action_vendor_get_key_cb",
    port_name = "unregister_ieee80211_action_vendor_spec_cb"
))]
mod ieee80211_action_vendor;

#[cfg(any(
    port_name = "ieee80211_hostapd_beacon_txcb",
    port_name = "ieee80211_hostap_send_beacon",
    port_name = "hostap_handle_timer",
    port_name = "ap_try_sa_query",
    port_name = "ap_sa_query_timeout",
    port_name = "free_mac_info",
    port_name = "clear_mac_queue",
    port_name = "ieee80211_hostapd_ps_txcb",
    port_name = "hostap_delete_ptk",
    port_name = "hostap_deliver_data",
    port_name = "ieee80211_hostapd_data_txcb",
    port_name = "ap_rx_cb",
    port_name = "create_new_bss_for_sa_query_failed_sta",
    port_name = "ieee80211_hostap_attach",
    port_name = "wifi_softap_stop",
    port_name = "ap_try_sa_query_process",
    port_name = "wifi_softap_cur_max_ap_bss_num"
))]
mod ieee80211_hostap;

#[inline(always)]
#[allow(dead_code)]
unsafe fn nvs_base() -> *mut u8 {
    unsafe { ptr::read(&raw const g_wifi_nvs) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn nvs_u8(offset: usize) -> u8 {
    unsafe { ptr::read(nvs_base().add(offset)) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn nvs_ptr(offset: usize) -> *mut u8 {
    unsafe { nvs_base().add(offset) }
}

#[inline(always)]
unsafe fn chm_base() -> *mut u8 {
    unsafe { ptr::read(&raw const g_chm) }
}

#[inline(always)]
unsafe fn scan_base() -> *mut u8 {
    unsafe { ptr::read(&raw const g_scan) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_u8(offset: usize) -> u8 {
    let base = (&raw const g_ic).cast::<u8>();
    unsafe { ptr::read(base.add(offset)) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_u16(offset: usize) -> u16 {
    let base = (&raw const g_ic).cast::<u8>();
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_u32(offset: usize) -> u32 {
    let base = (&raw const g_ic).cast::<u8>();
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_pointer(offset: usize) -> *mut c_void {
    let base = (&raw const g_ic).cast::<u8>();
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_write_u8(offset: usize, value: u8) {
    let base = (&raw mut g_ic).cast::<u8>();
    unsafe { ptr::write(base.add(offset), value) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_write_u16(offset: usize, value: u16) {
    let base = (&raw mut g_ic).cast::<u8>();
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_write_u32(offset: usize, value: u32) {
    let base = (&raw mut g_ic).cast::<u8>();
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_write_pointer(offset: usize, value: *mut c_void) {
    let base = (&raw mut g_ic).cast::<u8>();
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn misc_u32(offset: usize) -> u32 {
    let base = unsafe { ptr::read(&raw const g_misc_nvs) };
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn osi_free(allocation: *mut c_void) {
    let raw = unsafe { osi_function(0xb0) };
    let free: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(raw) };
    unsafe { free(allocation) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn osi_function(offset: usize) -> *const () {
    let table = unsafe { ptr::read(&raw const g_osi_funcs_p) };
    unsafe { ptr::read_unaligned(table.add(offset).cast::<*const ()>()) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn osi_wifi_zalloc(size: usize) -> *mut u8 {
    let function: unsafe extern "C" fn(usize) -> *mut u8 =
        unsafe { mem::transmute(osi_function(0x174)) };
    unsafe { function(size) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn osi_wifi_malloc(size: usize) -> *mut u8 {
    let function: unsafe extern "C" fn(usize) -> *mut u8 =
        unsafe { mem::transmute(osi_function(0x168)) };
    unsafe { function(size) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn osi_create(offset: usize) -> *mut c_void {
    let function: unsafe extern "C" fn() -> *mut c_void =
        unsafe { mem::transmute(osi_function(offset)) };
    unsafe { function() }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn osi_mutex(offset: usize, mutex: *mut c_void) {
    let function: unsafe extern "C" fn(*mut c_void) -> c_int =
        unsafe { mem::transmute(osi_function(offset)) };
    unsafe { function(mutex) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn osi_timer(offset: usize, timer: *mut c_void) {
    let function: unsafe extern "C" fn(*mut c_void) =
        unsafe { mem::transmute(osi_function(offset)) };
    unsafe { function(timer) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn osi_timer_arm(timer: *mut c_void, timeout: u32, repeat: bool) {
    let function: unsafe extern "C" fn(*mut c_void, u32, bool) =
        unsafe { mem::transmute(osi_function(0xe0)) };
    unsafe { function(timer, timeout, repeat) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn osi_void(offset: usize) {
    let function: unsafe extern "C" fn() = unsafe { mem::transmute(osi_function(offset)) };
    unsafe { function() };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn request_set_handler(request: *mut u8, handler: *const ()) {
    unsafe { ptr::write_unaligned(request.add(4).cast::<*const ()>(), handler) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn request_with_u8(command: u8, argument: u8, handler: *const ()) -> *mut u8 {
    let request = unsafe { osi_wifi_zalloc(24) };
    if !request.is_null() {
        unsafe {
            ptr::write(request, command);
            request_set_handler(request, handler);
            ptr::write(request.add(8), argument);
        }
    }
    request
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn request_without_argument(command: u8, handler: *const ()) -> *mut u8 {
    let request = unsafe { osi_wifi_zalloc(24) };
    if !request.is_null() {
        unsafe {
            ptr::write(request, command);
            request_set_handler(request, handler);
        }
    }
    request
}

#[repr(C)]
#[allow(dead_code)]
struct ApStaAidArgs {
    mac: *const u8,
    aid: *mut u16,
}

#[repr(C)]
#[allow(dead_code)]
struct IpcConfig {
    function: *const (),
    argument: *mut c_void,
    argument_size: u32,
}

#[repr(C)]
#[allow(dead_code)]
struct InactiveTimeArgs {
    interface: u32,
    inactive_time: *mut u16,
}

#[cfg(port_name = "ieee80211_mt_key_clear_mask")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_mt_key_clear_mask(index: u32, bit: u32) {
    trace_entry!(ieee80211_mt_key_clear_mask);
    let offset = 0x1c8usize.wrapping_add((index as usize).wrapping_mul(4));
    let mask = 1u32 << (bit & 31);
    unsafe { ic_write_u32(offset, ic_u32(offset) & !mask) };
}

#[cfg(port_name = "ieee80211_mt_key_is_mask")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_mt_key_is_mask(index: u32, bit: u32) -> c_int {
    trace_entry!(ieee80211_mt_key_is_mask);
    let offset = 0x1c8usize.wrapping_add((index as usize).wrapping_mul(4));
    i32::from(unsafe { ic_u32(offset) } & (1u32 << (bit & 31)) != 0)
}

#[cfg(port_name = "ieee80211_mt_key_is_mask_zero")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_mt_key_is_mask_zero(index: u32) -> c_int {
    trace_entry!(ieee80211_mt_key_is_mask_zero);
    let offset = 0x1c8usize.wrapping_add((index as usize).wrapping_mul(4));
    i32::from(unsafe { ic_u32(offset) } == 0)
}

#[cfg(port_name = "ieee80211_mt_key_set_mask")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_mt_key_set_mask(index: u32, bit: u32) {
    trace_entry!(ieee80211_mt_key_set_mask);
    let offset = 0x1c8usize.wrapping_add((index as usize).wrapping_mul(4));
    let mask = 1u32 << (bit & 31);
    unsafe { ic_write_u32(offset, ic_u32(offset) | mask) };
}

#[cfg(port_name = "esp_wifi_ap_set_group_mgmt_cipher_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_set_group_mgmt_cipher_internal(cipher: u32) {
    trace_entry!(esp_wifi_ap_set_group_mgmt_cipher_internal);
    let internal = unsafe { cipher_type_map_public_to_internal_external(cipher) };
    unsafe { ic_write_u16(0x29c, internal as u16) };
}

#[cfg(port_name = "esp_wifi_auth_done_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_auth_done_internal() -> c_int {
    trace_entry!(esp_wifi_auth_done_internal);
    unsafe { cnx_auth_done() };
    1
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_register_eapol_txdonecb_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_register_eapol_txdonecb_internal(callback: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_register_eapol_txdonecb_internal);
    unsafe { wifi_sta_reg_eapol_txdone_cb(callback) };
    0
}

#[cfg(port_name = "esp_wifi_set_wpa2_ent_state_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_wpa2_ent_state_internal(state: u32) -> c_int {
    trace_entry!(esp_wifi_set_wpa2_ent_state_internal);
    unsafe { ic_write_u32(0x240, state) };
    0
}

#[cfg(port_name = "esp_wifi_set_wps_start_flag_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_wps_start_flag_internal(flag: u8) -> c_int {
    trace_entry!(esp_wifi_set_wps_start_flag_internal);
    unsafe { wifi_set_wps_start_flag(flag) }
}

#[cfg(port_name = "esp_wifi_sta_set_reset_nvs_pmk_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_set_reset_nvs_pmk_internal(value: u8) -> c_int {
    trace_entry!(esp_wifi_sta_set_reset_nvs_pmk_internal);
    unsafe { ic_write_u8(0x202, value) };
    0
}

#[cfg(port_name = "ieee80211_espnow_set_init_flag")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_espnow_set_init_flag(flag: u8) {
    trace_entry!(ieee80211_espnow_set_init_flag);
    unsafe { ic_write_u8(0x1d0, flag) };
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "wifi_sta_connect_internal_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_sta_connect_internal_process(arg: *mut c_void) -> c_int {
    trace_entry!(wifi_sta_connect_internal_process);
    match unsafe { cnx_do_handoff_internal(arg) } {
        1 | 4 => -1,
        _ => 0,
    }
}

#[cfg(port_name = "esp_wifi_get_appie_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_appie_internal(index: u32) -> *mut c_void {
    trace_entry!(esp_wifi_get_appie_internal);
    if index > 10 {
        ptr::null_mut()
    } else {
        unsafe { ic_pointer(0x28 + (index as usize) * 4) }
    }
}

#[cfg(port_name = "esp_wifi_get_pmf_config_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_pmf_config_internal(out: *mut u8, interface: u32) {
    trace_entry!(esp_wifi_get_pmf_config_internal);
    let offset = if interface == 0 { 864 } else { 1021 };
    unsafe {
        ptr::write(out.add(1), u8::from(nvs_u8(offset + 1) != 0));
        ptr::write(out, u8::from(nvs_u8(offset) != 0));
    }
}

#[cfg(port_name = "esp_wifi_get_spp_attrubute_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_spp_attrubute_internal(selector: u32) -> u16 {
    trace_entry!(esp_wifi_get_spp_attrubute_internal);
    if selector > 1 {
        0
    } else {
        unsafe { ic_u16(0x270 + (selector as usize) * 2) }
    }
}

#[cfg(port_name = "esp_wifi_unset_appie_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_unset_appie_internal(kind: u8) -> c_int {
    trace_entry!(esp_wifi_unset_appie_internal);
    unsafe { esp_wifi_set_appie_internal_external(kind, ptr::null_mut(), 0, 0) }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_get_macaddr_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_macaddr_internal(interface: u8, address: *mut u8) -> c_int {
    trace_entry!(esp_wifi_get_macaddr_internal);
    unsafe { wifi_get_macaddr(interface, address) }.wrapping_sub(1)
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_register_wpa2_cb_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_register_wpa2_cb_internal(callbacks: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_register_wpa2_cb_internal);
    unsafe { esp_wifi_unregister_wpa2_cb_external() };
    unsafe { ic_write_pointer(0x1b8, callbacks) };
    0
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_register_wpa_cb_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_register_wpa_cb_internal(callbacks: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_register_wpa_cb_internal);
    unsafe { esp_wifi_unregister_wpa_cb_external() };
    unsafe { ic_write_pointer(0x1b4, callbacks) };
    0
}

#[cfg(port_name = "esp_wifi_get_wps_status_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_wps_status_internal() -> u32 {
    trace_entry!(esp_wifi_get_wps_status_internal);
    unsafe { misc_u32(8) }
}

#[cfg(port_name = "esp_wifi_get_wps_type_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_wps_type_internal() -> u32 {
    trace_entry!(esp_wifi_get_wps_type_internal);
    unsafe { misc_u32(4) }
}

#[cfg(port_name = "esp_wifi_sta_get_ap_info_prof_pmk_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_ap_info_prof_pmk_internal() -> *mut u8 {
    trace_entry!(esp_wifi_sta_get_ap_info_prof_pmk_internal);
    let selected = unsafe { nvs_u8(159) } as usize;
    unsafe { nvs_ptr(160 + selected * 140 + 107) }
}

#[cfg(port_name = "esp_wifi_unregister_wpa2_cb_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_unregister_wpa2_cb_internal() -> c_int {
    trace_entry!(esp_wifi_unregister_wpa2_cb_internal);
    let callbacks = unsafe { ic_pointer(0x1b8) };
    if !callbacks.is_null() {
        unsafe { osi_free(callbacks) };
    }
    unsafe { ic_write_pointer(0x1b8, ptr::null_mut()) };
    0
}

#[cfg(port_name = "esp_wifi_unregister_wpa_cb_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_unregister_wpa_cb_internal() -> c_int {
    trace_entry!(esp_wifi_unregister_wpa_cb_internal);
    let callbacks = unsafe { ic_pointer(0x1b4) };
    if !callbacks.is_null() {
        unsafe { osi_free(callbacks) };
    }
    unsafe { ic_write_pointer(0x1b4, ptr::null_mut()) };
    0
}

#[cfg(port_name = "ieee80211_get_ptk")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_get_ptk(address: *const u8) -> u8 {
    trace_entry!(ieee80211_get_ptk);
    let node = unsafe { cnx_node_search(address) };
    if node.is_null() {
        0
    } else {
        unsafe { ptr::read(node.add(0x134)) }
    }
}

#[cfg(port_name = "wifi_init_key")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_init_key(key: *mut u8) {
    trace_entry!(wifi_init_key);
    unsafe {
        memset(key.cast(), 0, 168);
        memset(key.add(8).cast(), 255, 144);
    }
}

#[cfg(port_name = "esp_wifi_enable_sta_privacy_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_enable_sta_privacy_internal() -> c_int {
    trace_entry!(esp_wifi_enable_sta_privacy_internal);
    let station = unsafe { ic_pointer(0x10).cast::<u8>() };
    if !station.is_null() {
        let flags = unsafe { ptr::read_unaligned(station.add(0xa4).cast::<u32>()) };
        unsafe { ptr::write_unaligned(station.add(0xa4).cast::<u32>(), flags | 0x10) };
    }
    1
}

#[cfg(port_name = "esp_wifi_sta_update_ap_info_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_update_ap_info_internal() -> c_int {
    trace_entry!(esp_wifi_sta_update_ap_info_internal);
    let to_flash = u32::from(unsafe { ic_u8(0x215) } == 0);
    unsafe {
        wifi_nvs_set_external(13, nvs_ptr(160).cast(), to_flash);
        wifi_nvs_commit_external();
    }
    0
}

#[cfg(port_name = "ieee80211_set_sta_gtk_index")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_set_sta_gtk_index(offset: u32, index: u8) {
    trace_entry!(ieee80211_set_sta_gtk_index);
    let station = unsafe { ic_pointer(0x10).cast::<u8>() };
    let gtk = unsafe { ptr::read_unaligned(station.add(0xe4).cast::<*mut u8>()) };
    unsafe {
        ptr::write(gtk.add(0x135), index);
        ptr::write(gtk.add(offset as usize).add(0x137), index);
    }
}

#[cfg(port_name = "esp_wifi_sta_prof_is_wapi_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_prof_is_wapi_internal() -> c_int {
    trace_entry!(esp_wifi_sta_prof_is_wapi_internal);
    i32::from(matches!(unsafe { ic_u8(0x1fd) }, 11 | 12))
}

#[cfg(port_name = "clear_ic_key")]
#[unsafe(no_mangle)]
pub extern "C" fn clear_ic_key(index: u32) {
    trace_entry!(clear_ic_key);
    if index > 24 {
        return;
    }
    let offset = 0x140 + index as usize * 4;
    let key = unsafe { ic_pointer(offset) };
    if !key.is_null() {
        unsafe {
            osi_free(key);
            ic_write_pointer(offset, ptr::null_mut());
        }
    }
}

#[cfg(port_name = "esp_wifi_is_wpa3_compatible_mode_enabled")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_is_wpa3_compatible_mode_enabled(interface: u32) -> c_int {
    trace_entry!(esp_wifi_is_wpa3_compatible_mode_enabled);
    match interface {
        1 => i32::from(unsafe { nvs_u8(1348) } != 0),
        0 if unsafe { nvs_u8(1192) } == 0 => i32::from(unsafe { nvs_u8(864) } != 0),
        _ => 0,
    }
}

#[cfg(port_name = "esp_wifi_sta_prof_is_wpa_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_prof_is_wpa_internal() -> c_int {
    trace_entry!(esp_wifi_sta_prof_is_wpa_internal);
    let mode = unsafe { ic_u8(0x1fd) };
    i32::from(matches!(mode, 2 | 3 | 6) || unsafe { ic_u16(0x1fc) } == 0x0405)
}

#[cfg(port_name = "esp_wifi_get_hostap_private_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_hostap_private_internal() -> *mut c_void {
    trace_entry!(esp_wifi_get_hostap_private_internal);
    let access_point = unsafe { ic_pointer(0x14).cast::<u8>() };
    if access_point.is_null() {
        ptr::null_mut()
    } else {
        unsafe { ptr::read_unaligned(access_point.add(0x13c).cast()) }
    }
}

#[cfg(port_name = "esp_wifi_ap_is_sta_sae_reauth_node")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_ap_is_sta_sae_reauth_node(address: *const u8) -> c_int {
    trace_entry!(esp_wifi_ap_is_sta_sae_reauth_node);
    if address.is_null() {
        return 0;
    }
    let node = unsafe { cnx_node_search(address) };
    if node.is_null() {
        0
    } else {
        (unsafe { ptr::read(node.add(0x0f)) } & 1) as c_int
    }
}

#[cfg(port_name = "esp_wifi_sta_get_mgmt_group_cipher")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_mgmt_group_cipher() -> u8 {
    trace_entry!(esp_wifi_sta_get_mgmt_group_cipher);
    const CIPHERS: [u8; 6] = [6, 0, 0, 0, 10, 11];
    let index = unsafe { ic_u8(0x206) }.wrapping_sub(9) as usize;
    CIPHERS.get(index).copied().unwrap_or(0)
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "ieee80211_set_key")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_set_key(index: u32, key: *mut c_void) -> c_int {
    trace_entry!(ieee80211_set_key);
    if index > 24 || key.is_null() {
        return 0;
    }
    let offset = 0x140 + index as usize * 4;
    let old = unsafe { ic_pointer(offset) };
    if old == key {
        return 1;
    }
    if !old.is_null() {
        unsafe { osi_free(old) };
    }
    unsafe { ic_write_pointer(offset, key) };
    1
}

#[cfg(port_name = "esp_wifi_get_config_sae_pwe_h2e_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_config_sae_pwe_h2e_internal(interface: u32) -> u8 {
    trace_entry!(esp_wifi_get_config_sae_pwe_h2e_internal);
    match interface {
        0 => unsafe { nvs_u8(1047) },
        1 => unsafe { nvs_u8(1196) },
        _ => {
            unsafe {
                wifi_log(
                    1,
                    4,
                    1,
                    b"Wrong interface provided to get SAE PWE value\0".as_ptr(),
                )
            };
            0
        }
    }
}

#[cfg(port_name = "ieee80211w_get_active_igtk_key_id")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211w_get_active_igtk_key_id(interface: u32) -> u16 {
    trace_entry!(ieee80211w_get_active_igtk_key_id);
    match interface {
        0 => unsafe { ptr::read_volatile(&raw const s_sta_igtk_active_idx) },
        1 => unsafe { ptr::read_volatile(&raw const s_ap_igtk_active_idx) },
        _ => u16::MAX,
    }
}

#[cfg(port_name = "esp_wifi_disarm_sta_connection_timer_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_disarm_sta_connection_timer_internal() -> c_int {
    trace_entry!(esp_wifi_disarm_sta_connection_timer_internal);
    let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
    unsafe { osi_mutex(0x54, lock) };
    let station = unsafe { ic_pointer(0x10).cast::<u8>() };
    if !station.is_null() {
        let timer = unsafe { station.add(4).cast() };
        unsafe {
            osi_timer(0xe4, timer);
            osi_timer(0xe8, timer);
        }
    }
    unsafe { osi_mutex(0x58, lock) };
    0
}

#[cfg(port_name = "esp_wifi_set_wps_status_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_wps_status_internal(status: u32) -> c_int {
    trace_entry!(esp_wifi_set_wps_status_internal);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request =
        unsafe { request_with_u8(45, status as u8, wifi_set_wps_status_process as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_set_wps_type_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_wps_type_internal(kind: u32) -> c_int {
    trace_entry!(esp_wifi_set_wps_type_internal);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request =
        unsafe { request_with_u8(44, kind as u8, wifi_set_wps_type_process as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_get_sta_hw_key_idx_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_sta_hw_key_idx_internal(index: u32, flags: u32) -> c_int {
    trace_entry!(esp_wifi_get_sta_hw_key_idx_internal);
    if flags & 32 != 0 || flags & 16 == 0 {
        4
    } else {
        match index {
            0 | 2 => 1,
            1 => 0,
            _ => 4,
        }
    }
}

#[cfg(port_name = "esp_wifi_sta_prof_is_wpa2_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_prof_is_wpa2_internal() -> c_int {
    trace_entry!(esp_wifi_sta_prof_is_wpa2_internal);
    i32::from(matches!(
        unsafe { ic_u8(0x1fd) },
        4 | 5 | 7 | 8 | 10 | 13 | 14
    ))
}

#[cfg(port_name = "ieee80211w_get_igtk_from_keyidx")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211w_get_igtk_from_keyidx(interface: u32, key_index: u32) -> *mut c_void {
    trace_entry!(ieee80211w_get_igtk_from_keyidx);
    if !(4..=5).contains(&key_index) {
        return ptr::null_mut();
    }
    let offset = (key_index as usize - 4) * 40;
    match interface {
        0 => unsafe { (&raw mut s_sta_igtk).add(offset).cast() },
        1 => unsafe { (&raw mut s_ap_igtk).add(offset).cast() },
        _ => ptr::null_mut(),
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_ap_notify_node_sae_auth_done")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_ap_notify_node_sae_auth_done(node: *mut u8) -> c_int {
    trace_entry!(esp_wifi_ap_notify_node_sae_auth_done);
    if node.is_null() {
        return 0;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0;
    }
    unsafe {
        ptr::write(request, 96);
        request_set_handler(request, wifi_ap_sta_sae_auth_done_process as *const ());
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<*mut u8>(), node);
    }
    i32::from(unsafe { ieee80211_ioctl(request.cast()) } == 0)
}

#[cfg(port_name = "esp_wifi_get_sta_key_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_sta_key_internal(
    key: *mut u8,
    key_length: *mut c_int,
    sequence: *mut u8,
    key_index: *mut c_int,
    address: *mut u8,
    address_length: usize,
    flags: u32,
) -> c_int {
    trace_entry!(esp_wifi_get_sta_key_internal);
    let hardware_index =
        unsafe { esp_wifi_get_sta_hw_key_idx_external(ptr::read(key_index) as u32, flags) };
    if flags & 0x10 == 0 || hardware_index > 0 {
        return -1;
    }
    unsafe {
        ic_get_key(
            key,
            key_length,
            key_index,
            sequence,
            hardware_index as u8,
            address,
            address_length as u8,
        )
    };
    0
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_set_wps_cb_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_set_wps_cb_internal(callback: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_set_wps_cb_internal);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 47);
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<*mut c_void>(), callback);
        request_set_handler(request, wifi_set_wps_cb_process as *const ());
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_set_rssi_threshold")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_rssi_threshold(threshold: i32) -> c_int {
    trace_entry!(esp_wifi_set_rssi_threshold);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 83);
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<i32>(), threshold);
        request_set_handler(request, wifi_set_rssi_threshold_process as *const ());
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_get_assoc_bssid_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_assoc_bssid_internal(bssid: *mut u8) -> c_int {
    trace_entry!(esp_wifi_get_assoc_bssid_internal);
    let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
    unsafe { osi_mutex(0x54, lock) };
    let station = unsafe { ic_pointer(0x10).cast::<u8>() };
    let mut result = -1;
    if !station.is_null() && unsafe { ptr::read_unaligned(station.add(0x98).cast::<u32>()) } == 5 {
        let node = unsafe { ptr::read_unaligned(station.add(0xe4).cast::<*mut u8>()) };
        if !node.is_null() {
            unsafe { memcpy(bssid.cast(), node.add(4).cast(), 6) };
            result = 0;
        }
    }
    unsafe { osi_mutex(0x58, lock) };
    result
}

#[cfg(port_name = "wifi_ant_update_empty_func")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_ant_update_empty_func() -> c_int {
    trace_entry!(wifi_ant_update_empty_func);
    0
}

#[cfg(port_name = "wifi_get_init_state")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_get_init_state() -> c_int {
    trace_entry!(wifi_get_init_state);
    unsafe { ptr::read_volatile(&raw const s_wifi_init_state) }
}

#[cfg(port_name = "esp_wifi_set_keep_alive_time")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_keep_alive_time(time: u32) -> c_int {
    trace_entry!(esp_wifi_set_keep_alive_time);
    unsafe { ic_set_keep_alive_time(time) }
}

#[cfg(port_name = "esp_wifi_set_sleep_min_active_time")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_sleep_min_active_time(time: u32) -> c_int {
    trace_entry!(esp_wifi_set_sleep_min_active_time);
    unsafe { ic_set_sleep_min_active_time(time) }
}

#[cfg(port_name = "esp_wifi_set_sleep_wait_broadcast_data_time")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_sleep_wait_broadcast_data_time(time: u32) -> c_int {
    trace_entry!(esp_wifi_set_sleep_wait_broadcast_data_time);
    unsafe { ic_set_sleep_wait_broadcast_data_time(time) }
}

#[cfg(port_name = "wifi_is_stop_in_progress")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_is_stop_in_progress() -> u8 {
    trace_entry!(wifi_is_stop_in_progress);
    unsafe { ptr::read_volatile(&raw const s_wifi_stop_in_progress) }
}

#[cfg(port_name = "esp_wifi_internal_set_log_level")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_internal_set_log_level(level: u32) -> c_int {
    trace_entry!(esp_wifi_internal_set_log_level);
    if level > 7 {
        -1
    } else {
        unsafe { ptr::write_volatile(&raw mut g_log_level, level) };
        0
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_register_80211_tx_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_register_80211_tx_cb(callback: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_register_80211_tx_cb);
    if unsafe { wifi_init_completed_external() } == 0 {
        0x3001
    } else {
        unsafe { ic_write_pointer(0x1c0, callback) };
        0
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_set_promiscuous_rx_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_set_promiscuous_rx_cb(callback: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_set_promiscuous_rx_cb);
    if unsafe { wifi_init_completed_external() } == 0 {
        0x3001
    } else {
        unsafe { ic_register_promis_rx_cb(callback) };
        0
    }
}

#[cfg(port_name = "net80211_funcs_deinit")]
#[unsafe(no_mangle)]
pub extern "C" fn net80211_funcs_deinit() -> c_int {
    trace_entry!(net80211_funcs_deinit);
    let functions = unsafe { ptr::read(&raw const net80211_funcs) };
    if !functions.is_null() {
        unsafe {
            osi_free(functions);
            ptr::write(&raw mut net80211_funcs, ptr::null_mut());
        }
    }
    0
}

#[cfg(port_name = "esp_wifi_get_promiscuous")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_promiscuous(enabled: *mut u8) -> c_int {
    trace_entry!(esp_wifi_get_promiscuous);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if enabled.is_null() {
        return 0x102;
    }
    unsafe { ptr::write(enabled, u8::from(ic_u8(0x1eb) == 1)) };
    0
}

#[cfg(port_name = "esp_wifi_get_ps")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_ps(power_save: *mut u32) -> c_int {
    trace_entry!(esp_wifi_get_ps);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if power_save.is_null() {
        return 0x102;
    }
    unsafe { ptr::write(power_save, pm_get_sleep_type()) };
    0
}

#[cfg(port_name = "esp_wifi_get_event_mask")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_event_mask(mask: *mut u32) -> c_int {
    trace_entry!(esp_wifi_get_event_mask);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if mask.is_null() {
        return 0x102;
    }
    unsafe { ptr::write(mask, ptr::read_volatile(&raw const g_wifi_event_mask)) };
    0
}

#[cfg(port_name = "wifi_init_completed")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_init_completed() -> c_int {
    trace_entry!(wifi_init_completed);
    if unsafe { wifi_api_lock_external() } != 0 {
        return 0;
    }
    let completed = i32::from(unsafe { ptr::read_volatile(&raw const s_wifi_init_state) } == 3);
    let _ = unsafe { wifi_api_unlock_external() };
    completed
}

#[cfg(port_name = "wifi_api_unlock")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_api_unlock() -> c_int {
    trace_entry!(wifi_api_unlock);
    if unsafe { current_task_is_wifi_task_external() } == 0 {
        let lock = unsafe { ptr::read(&raw const s_wifi_api_lock) };
        if !lock.is_null() {
            unsafe { osi_mutex(0x58, lock) };
        }
    }
    0
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "wifi_assert")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_assert(condition: c_int, first: *const u8, second: *const u8, line: u32) {
    trace_entry!(wifi_assert);
    if condition != 0 {
        return;
    }
    unsafe { wifi_log(4, 1, 1, b"%s %s %u\n\0".as_ptr(), first, second, line) };
    loop {
        core::hint::spin_loop();
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "wifi_event_post")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_event_post(event_id: i32, data: *mut c_void, data_size: u32) -> c_int {
    trace_entry!(wifi_event_post);
    let event_post: unsafe extern "C" fn(*const u8, i32, *mut c_void, usize, u32) -> c_int =
        unsafe { mem::transmute(osi_function(0xb4)) };
    let result = unsafe {
        event_post(
            ptr::read(&raw const WIFI_EVENT),
            event_id,
            data,
            data_size as usize,
            u32::MAX,
        )
    };
    if result != 0 {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                b"failed to post WiFi event=%d ret=%d\0".as_ptr(),
                event_id,
                result,
            )
        };
    }
    result
}

#[cfg(port_name = "wifi_check_chan_param")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_check_chan_param(channel: u8, secondary: u32) -> c_int {
    trace_entry!(wifi_check_chan_param);
    let allowed = unsafe { ieee80211_regdomain_check_channel_external(channel) };
    if allowed == 0 || secondary > 2 {
        return 0;
    }
    let mode = unsafe { chm_get_snd_chan_mode_external(channel) };
    if secondary == 0 {
        allowed
    } else {
        ((mode >> (secondary - 1)) & 1) as c_int
    }
}

#[cfg(port_name = "esp_wifi_start")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_start() -> c_int {
    trace_entry!(esp_wifi_start);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { request_without_argument(1, wifi_start_process as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_set_storage")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_storage(storage: u32) -> c_int {
    trace_entry!(esp_wifi_set_storage);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if storage > 1 {
        return 0x102;
    }
    let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
    unsafe {
        osi_mutex(0x54, lock);
        ic_write_u8(0x215, storage as u8);
        osi_mutex(0x58, lock);
    }
    0
}

#[cfg(port_name = "esp_wifi_set_mode")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_mode(mode: u32) -> c_int {
    trace_entry!(esp_wifi_set_mode);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { request_with_u8(10, mode as u8, wifi_set_mode_process as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_ap_get_sta_aid")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_sta_aid(mac: *const u8, aid: *mut u16) -> c_int {
    trace_entry!(esp_wifi_ap_get_sta_aid);
    if mac.is_null() || aid.is_null() {
        return 0x102;
    }
    let mut arguments = ApStaAidArgs { mac, aid };
    let mut config = IpcConfig {
        function: esp_wifi_ap_get_sta_aid_local as *const (),
        argument: (&raw mut arguments).cast(),
        argument_size: 0,
    };
    unsafe { esp_wifi_ipc_internal((&raw mut config).cast(), 1) }
}

#[cfg(port_name = "esp_wifi_restore")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_restore() -> c_int {
    trace_entry!(esp_wifi_restore);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let _ = unsafe { esp_wifi_stop() };
    let request = unsafe { request_without_argument(28, wifi_restore_process as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_clear_ap_list")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_clear_ap_list() -> c_int {
    trace_entry!(esp_wifi_clear_ap_list);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 {
        return 0x3002;
    }
    let request = unsafe { request_without_argument(90, wifi_clear_ap_list_process as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_disconnect_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_disconnect_internal() -> c_int {
    trace_entry!(esp_wifi_disconnect_internal);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 {
        return 0x3002;
    }
    let request =
        unsafe { request_without_argument(4, wifi_disconnect_process_external as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_connect_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_connect_internal() -> c_int {
    trace_entry!(esp_wifi_connect_internal);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 {
        return 0x3002;
    }
    let request = unsafe { request_without_argument(3, wifi_connect_process as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_scan_stop")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_scan_stop() -> c_int {
    trace_entry!(esp_wifi_scan_stop);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 {
        return 0x3002;
    }
    let request = unsafe { request_without_argument(6, wifi_scan_stop_process as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_get_max_tx_power")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_max_tx_power(power: *mut i8) -> c_int {
    trace_entry!(esp_wifi_get_max_tx_power);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 {
        return 0x3002;
    }
    if power.is_null() {
        return 0x102;
    }
    unsafe { ptr::write(power, phy_get_most_tpw()) };
    0
}

#[cfg(port_name = "esp_wifi_get_mode")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_mode(mode: *mut u32) -> c_int {
    trace_entry!(esp_wifi_get_mode);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if mode.is_null() {
        return 0x102;
    }
    let _ = unsafe { wifi_api_lock_external() };
    unsafe { ptr::write(mode, nvs_u8(0) as u32) };
    let _ = unsafe { wifi_api_unlock_external() };
    0
}

#[cfg(port_name = "esp_wifi_set_promiscuous")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_promiscuous(enabled: u8) -> c_int {
    trace_entry!(esp_wifi_set_promiscuous);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe {
        request_with_u8(
            23,
            u8::from(enabled != 0),
            wifi_set_promis_process as *const (),
        )
    };
    if !request.is_null() {
        let _ = unsafe { ieee80211_ioctl(request.cast()) };
    }
    0
}

#[cfg(port_name = "esp_wifi_sta_get_aid")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_aid(aid: *mut u16) -> c_int {
    trace_entry!(esp_wifi_sta_get_aid);
    let mut config = IpcConfig {
        function: esp_wifi_sta_get_aid_local as *const (),
        argument: aid.cast(),
        argument_size: 0,
    };
    unsafe { esp_wifi_ipc_internal((&raw mut config).cast(), 1) }
}

#[cfg(port_name = "esp_wifi_sta_get_negotiated_phymode")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_negotiated_phymode(phymode: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_sta_get_negotiated_phymode);
    let mut config = IpcConfig {
        function: esp_wifi_sta_get_negotiated_phymode_local as *const (),
        argument: phymode,
        argument_size: 0,
    };
    unsafe { esp_wifi_ipc_internal((&raw mut config).cast(), 1) }
}

#[cfg(port_name = "esp_wifi_set_event_mask")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_event_mask(mask: u32) -> c_int {
    trace_entry!(esp_wifi_set_event_mask);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 33);
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<u32>(), mask);
        request_set_handler(request, wifi_set_event_mask as *const ());
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_get_inactive_time")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_inactive_time(interface: u32, inactive_time: *mut u16) -> c_int {
    trace_entry!(esp_wifi_get_inactive_time);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if inactive_time.is_null() {
        return 0x102;
    }
    let mut arguments = InactiveTimeArgs {
        interface,
        inactive_time,
    };
    let mut config = IpcConfig {
        function: esp_wifi_get_inactive_time_local as *const (),
        argument: (&raw mut arguments).cast(),
        argument_size: 0,
    };
    unsafe { esp_wifi_ipc_internal((&raw mut config).cast(), 1) }
}

#[cfg(port_name = "esp_wifi_get_mac")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_mac(interface: u32, mac: *mut u8) -> c_int {
    trace_entry!(esp_wifi_get_mac);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if interface > 2 {
        return 0x3004;
    }
    if mac.is_null() {
        return 0x102;
    }
    let _ = unsafe { wifi_api_lock_external() };
    let _ = unsafe { wifi_get_macaddr(interface as u8, mac) };
    let _ = unsafe { wifi_api_unlock_external() };
    0
}

#[cfg(port_name = "esp_wifi_set_channel")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_channel(primary: u8, secondary: u32) -> c_int {
    trace_entry!(esp_wifi_set_channel);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 && unsafe { ic_u8(0x1eb) } == 0 {
        return 0x3002;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 16);
        request_set_handler(request, wifi_set_channel_process as *const ());
        ptr::write(request.add(8), primary);
        ptr::write(request.add(9), secondary as u8);
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_set_dynamic_cs")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_dynamic_cs(enabled: u8) -> c_int {
    trace_entry!(esp_wifi_set_dynamic_cs);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 {
        return 0x3002;
    }
    let request = unsafe { request_with_u8(95, enabled, wifi_set_dynamic_cs_process as *const ()) };
    if !request.is_null() {
        let _ = unsafe { ieee80211_ioctl(request.cast()) };
    }
    0
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_set_vendor_ie_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_set_vendor_ie_cb(callback: *mut c_void, context: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_set_vendor_ie_cb);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 30);
        request_set_handler(request, wifi_set_vnd_ie_cb_process as *const ());
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<*mut c_void>(), callback);
        ptr::write_unaligned(request.add(20).cast::<*mut c_void>(), context);
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_deauth_sta")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_deauth_sta(aid: u16) -> c_int {
    trace_entry!(esp_wifi_deauth_sta);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 {
        return 0x3002;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 37);
        request_set_handler(request, wifi_deauth_sta_process as *const ());
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<u32>(), aid as u32);
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_force_wakeup_acquire")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_force_wakeup_acquire() -> c_int {
    trace_entry!(esp_wifi_force_wakeup_acquire);
    force_wakeup(1)
}

#[cfg(port_name = "esp_wifi_force_wakeup_release")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_force_wakeup_release() -> c_int {
    trace_entry!(esp_wifi_force_wakeup_release);
    force_wakeup(0)
}

#[cfg(any(
    port_name = "esp_wifi_force_wakeup_acquire",
    port_name = "esp_wifi_force_wakeup_release"
))]
fn force_wakeup(acquire: u8) -> c_int {
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 {
        return 0x3002;
    }
    let request = unsafe { request_with_u8(97, acquire, wifi_force_wakeup_process as *const ()) };
    if !request.is_null() {
        let _ = unsafe { ieee80211_ioctl(request.cast()) };
    }
    0
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_get_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_channel(primary: *mut u8, secondary: *mut u32) -> c_int {
    trace_entry!(esp_wifi_get_channel);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if primary.is_null() || secondary.is_null() {
        return 0x102;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 18);
        request_set_handler(request, wifi_get_channel_process as *const ());
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<*mut u8>(), primary);
        ptr::write_unaligned(request.add(20).cast::<*mut u32>(), secondary);
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_internal_offchan_cancel")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_internal_offchan_cancel(id: u8) -> c_int {
    trace_entry!(esp_wifi_internal_offchan_cancel);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 115);
        request_set_handler(request, wifi_offchan_cancel_process as *const ());
        ptr::write(request.add(8), id);
        ptr::write(request.add(9), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<u32>(), 0);
        ptr::write_unaligned(request.add(16).cast::<u32>(), 0);
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_set_max_tx_power")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_max_tx_power(power: i8) -> c_int {
    trace_entry!(esp_wifi_set_max_tx_power);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if unsafe { ic_u8(0x1e9) } <= 1 {
        return 0x3002;
    }
    if !(8..=84).contains(&power) {
        return 0x102;
    }
    let request = unsafe { request_with_u8(32, power as u8, wifi_set_max_tpw as *const ()) };
    if request.is_null() {
        0x101
    } else {
        unsafe { ieee80211_ioctl(request.cast()) }
    }
}

#[cfg(port_name = "esp_wifi_set_ps")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_ps(power_save: u32) -> c_int {
    trace_entry!(esp_wifi_set_ps);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if power_save > 2 {
        return 0x102;
    }
    let request =
        unsafe { request_with_u8(19, power_save as u8, wifi_set_ps_process as *const ()) };
    if !request.is_null() {
        let _ = unsafe { ieee80211_ioctl(request.cast()) };
    }
    0
}

#[cfg(port_name = "wifi_api_lock")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_api_lock() -> c_int {
    trace_entry!(wifi_api_lock);
    let mut lock = unsafe { ptr::read(&raw const s_wifi_api_lock) };
    if lock.is_null() {
        if unsafe { ptr::read(&raw const g_osi_funcs_p) }.is_null() {
            return 0x3001;
        }
        lock = unsafe { osi_create(0x4c) };
        unsafe { ptr::write(&raw mut s_wifi_api_lock, lock) };
        if lock.is_null() {
            return 0x101;
        }
    }
    if unsafe { current_task_is_wifi_task_external() } == 0 {
        unsafe { osi_mutex(0x54, lock) };
    }
    0
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_ap_get_sta_list")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_ap_get_sta_list(station_list: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_ap_get_sta_list);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if station_list.is_null() {
        return 0x102;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 9);
        request_set_handler(request, wifi_get_sta_list_process as *const ());
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<u32>(), 0);
        ptr::write_unaligned(request.add(20).cast::<*mut c_void>(), station_list);
        ieee80211_ioctl(request.cast())
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_get_config")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_config(interface: u32, config: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_get_config);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if interface > 2 {
        return 0x3004;
    }
    if config.is_null() {
        return 0x102;
    }
    if interface == 0 {
        return unsafe { wifi_station_get_config_local(config) };
    }
    let functions = unsafe { ptr::read(&raw const net80211_funcs).cast::<u8>() };
    let get_config: *const () = unsafe { ptr::read_unaligned(functions.add(0xd4).cast()) };
    if get_config.is_null() {
        return 0x102;
    }
    let call: unsafe extern "C" fn(*mut c_void) -> c_int = unsafe { mem::transmute(get_config) };
    unsafe { call(config) }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_get_country")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_country(country: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_get_country);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if country.is_null() {
        return 0x102;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 21);
        request_set_handler(request, wifi_get_country as *const ());
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<*mut c_void>(), country);
        ptr::write_unaligned(request.add(16).cast::<u32>(), 0);
        ieee80211_ioctl(request.cast())
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_get_scan_parameters")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_scan_parameters(output: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_get_scan_parameters);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if output.is_null() {
        return 0x102;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 103);
        request_set_handler(request, wifi_get_scan_params_process as *const ());
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<u32>(), 0);
        ptr::write_unaligned(request.add(20).cast::<*mut c_void>(), output);
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_ap_get_max_sta_conn")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_max_sta_conn() -> u8 {
    trace_entry!(esp_wifi_ap_get_max_sta_conn);
    unsafe { nvs_u8(1014) }
}

#[cfg(port_name = "esp_wifi_ap_get_owe_config_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_owe_config_internal() -> u8 {
    trace_entry!(esp_wifi_ap_get_owe_config_internal);
    unsafe { nvs_u8(1349) }
}

#[cfg(port_name = "esp_wifi_ap_get_prof_ap_ssid_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_prof_ap_ssid_internal() -> *mut u8 {
    trace_entry!(esp_wifi_ap_get_prof_ap_ssid_internal);
    unsafe { nvs_ptr(872) }
}

#[cfg(port_name = "esp_wifi_ap_get_prof_authmode_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_prof_authmode_internal() -> u8 {
    trace_entry!(esp_wifi_ap_get_prof_authmode_internal);
    unsafe { nvs_u8(1012) }
}

#[cfg(port_name = "esp_wifi_ap_get_prof_pairwise_cipher_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_prof_pairwise_cipher_internal() -> u8 {
    trace_entry!(esp_wifi_ap_get_prof_pairwise_cipher_internal);
    unsafe { nvs_u8(1023) }
}

#[cfg(port_name = "esp_wifi_ap_get_prof_password_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_prof_password_internal() -> *mut u8 {
    trace_entry!(esp_wifi_ap_get_prof_password_internal);
    unsafe { nvs_ptr(914) }
}

#[cfg(port_name = "esp_wifi_ap_get_prof_pmk_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_prof_pmk_internal() -> *mut u8 {
    trace_entry!(esp_wifi_ap_get_prof_pmk_internal);
    unsafe { nvs_ptr(1300) }
}

#[cfg(port_name = "esp_wifi_ap_get_sae_ext_config_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_sae_ext_config_internal() -> u8 {
    trace_entry!(esp_wifi_ap_get_sae_ext_config_internal);
    unsafe { nvs_u8(1025) }
}

#[cfg(port_name = "esp_wifi_ap_get_transition_disable_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_transition_disable_internal() -> u8 {
    trace_entry!(esp_wifi_ap_get_transition_disable_internal);
    unsafe { nvs_u8(1340) }
}

#[cfg(port_name = "esp_wifi_ap_get_gtk_rekeying_config_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_gtk_rekeying_config_internal() -> u16 {
    trace_entry!(esp_wifi_ap_get_gtk_rekeying_config_internal);
    unsafe { u16::from_le_bytes([nvs_u8(1026), nvs_u8(1027)]) }
}

#[cfg(port_name = "esp_wifi_get_user_init_flag_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_user_init_flag_internal() -> c_int {
    trace_entry!(esp_wifi_get_user_init_flag_internal);
    i32::from(unsafe { ic_u8(0x1e9) } >= 2)
}

#[cfg(port_name = "esp_wifi_sta_get_config_sae_pk_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_config_sae_pk_internal() -> u8 {
    trace_entry!(esp_wifi_sta_get_config_sae_pk_internal);
    unsafe { nvs_u8(1048) }
}

#[cfg(port_name = "esp_wifi_sta_get_group_cipher_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_group_cipher_internal() -> u8 {
    trace_entry!(esp_wifi_sta_get_group_cipher_internal);
    unsafe { ic_u8(0x200) }
}

#[cfg(port_name = "esp_wifi_sta_get_pairwise_cipher_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_pairwise_cipher_internal() -> u8 {
    trace_entry!(esp_wifi_sta_get_pairwise_cipher_internal);
    unsafe { ic_u8(0x1fe) }
}

#[cfg(port_name = "esp_wifi_sta_get_prof_authmode_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_prof_authmode_internal() -> u8 {
    trace_entry!(esp_wifi_sta_get_prof_authmode_internal);
    unsafe { ic_u8(0x1fd) }
}

#[cfg(port_name = "esp_wifi_sta_get_prof_password_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_prof_password_internal() -> *mut u8 {
    trace_entry!(esp_wifi_sta_get_prof_password_internal);
    unsafe { nvs_ptr(47) }
}

#[cfg(port_name = "esp_wifi_sta_get_prof_ssid_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_prof_ssid_internal() -> *mut u8 {
    trace_entry!(esp_wifi_sta_get_prof_ssid_internal);
    unsafe { nvs_ptr(4) }
}

#[cfg(port_name = "esp_wifi_sta_get_reset_nvs_pmk_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_reset_nvs_pmk_internal() -> u8 {
    trace_entry!(esp_wifi_sta_get_reset_nvs_pmk_internal);
    unsafe { ic_u8(0x202) }
}

#[cfg(port_name = "esp_wifi_sta_get_sae_identifier_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_sae_identifier_internal() -> *mut u8 {
    trace_entry!(esp_wifi_sta_get_sae_identifier_internal);
    unsafe { nvs_ptr(1149) }
}

#[cfg(port_name = "esp_wifi_sta_is_ap_notify_completed_rsne_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_is_ap_notify_completed_rsne_internal() -> c_int {
    trace_entry!(esp_wifi_sta_is_ap_notify_completed_rsne_internal);
    i32::from(unsafe { ic_u8(0x203) } != 0)
}

#[cfg(port_name = "esp_wifi_sta_get_prof_pmk_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_get_prof_pmk_internal() -> *mut u8 {
    trace_entry!(esp_wifi_sta_get_prof_pmk_internal);
    unsafe { nvs_ptr(112) }
}

#[cfg(port_name = "esp_wifi_sta_disable_sae_pk_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_disable_sae_pk_internal() {
    trace_entry!(esp_wifi_sta_disable_sae_pk_internal);
    unsafe { ic_write_u8(0x291, 0) };
}

#[cfg(port_name = "ieee80211_get_sta_gtk_index")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_get_sta_gtk_index() -> u8 {
    trace_entry!(ieee80211_get_sta_gtk_index);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    let bss = unsafe { ptr::read_unaligned(sta.add(0xe4).cast::<*const u8>()) };
    unsafe { ptr::read(bss.add(0x135)) }
}

macro_rules! nvs_flag_port {
    ($name:ident, $port:literal, $offset:expr) => {
        #[cfg(port_name = $port)]
        #[unsafe(no_mangle)]
        pub extern "C" fn $name() -> c_int {
            trace_entry!($name);
            i32::from(unsafe { nvs_u8($offset) } != 0)
        }
    };
}

nvs_flag_port!(
    esp_wifi_is_rm_enabled_internal,
    "esp_wifi_is_rm_enabled_internal",
    866
);
nvs_flag_port!(
    esp_wifi_is_btm_enabled_internal,
    "esp_wifi_is_btm_enabled_internal",
    867
);
nvs_flag_port!(
    esp_wifi_is_mbo_enabled_internal,
    "esp_wifi_is_mbo_enabled_internal",
    868
);
nvs_flag_port!(
    esp_wifi_is_ft_enabled_internal,
    "esp_wifi_is_ft_enabled_internal",
    1044
);

#[cfg(port_name = "esp_wifi_set_sigma_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_sigma_internal(sigma: u8) {
    trace_entry!(esp_wifi_set_sigma_internal);
    unsafe { ic_write_u8(0x2a0, sigma) };
}

#[cfg(port_name = "wifi_ap_pmf_enabled")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_ap_pmf_enabled() -> c_int {
    trace_entry!(wifi_ap_pmf_enabled);
    let ap = unsafe { ic_pointer(0x14).cast::<u8>() };
    if ap.is_null() || (unsafe { nvs_u8(1021) } == 0 && unsafe { nvs_u8(1348) } == 0) {
        return 0;
    }
    let count = unsafe { nvs_u8(1014) };
    for index in 1..=count {
        let slot = if index <= 10 {
            236 + usize::from(index) * 4
        } else {
            516 + usize::from(index) * 4
        };
        let node = unsafe { ptr::read_unaligned(ap.add(slot).cast::<*const u8>()) };
        if !node.is_null() {
            let value = unsafe { ptr::read_volatile(node.add(763)) };
            if value != 0 {
                return i32::from(value);
            }
        }
    }
    0
}

#[cfg(port_name = "ieee80211_get_key")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_get_key(index: u32) -> *mut c_void {
    trace_entry!(ieee80211_get_key);
    if index > 24 {
        ptr::null_mut()
    } else {
        unsafe { ic_pointer(0x140 + index as usize * 4) }
    }
}

#[cfg(port_name = "esp_wifi_sta_is_running_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_is_running_internal() -> c_int {
    trace_entry!(esp_wifi_sta_is_running_internal);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    i32::from(!sta.is_null() && unsafe { ptr::read_unaligned(sta.add(0x98).cast::<u32>()) } == 5)
}

#[cfg(port_name = "ieee80211_unregister_wapi_cb")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_unregister_wapi_cb() -> c_int {
    trace_entry!(ieee80211_unregister_wapi_cb);
    let callback = unsafe { ic_pointer(0x274) };
    if !callback.is_null() {
        unsafe { osi_free(callback) };
    }
    unsafe { ic_write_pointer(0x274, ptr::null_mut()) };
    0
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "ieee80211_get_mac_addr_from_frame")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_get_mac_addr_from_frame(packet: *mut u8) -> *mut u8 {
    trace_entry!(ieee80211_get_mac_addr_from_frame);
    if packet.is_null() {
        return ptr::null_mut();
    }
    let txdesc = unsafe { ptr::read_unaligned(packet.add(44).cast::<*const u8>()) };
    let flags = unsafe { ptr::read_unaligned(txdesc.cast::<u32>()) };
    let desc = unsafe { ptr::read_unaligned(packet.add(4).cast::<*const u8>()) };
    let frame = unsafe { ptr::read_unaligned(desc.add(4).cast::<*mut u8>()) };
    unsafe { frame.add(if flags & 0x40000 != 0 { 12 } else { 4 }) }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_del_key_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_del_key_internal(arg0: u32, arg1: *mut u8, arg2: u32) -> c_int {
    trace_entry!(esp_wifi_del_key_internal);
    unsafe { ic_del_key_three(arg0, arg1, arg2) }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_get_key_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_get_key_internal(
    out0: *mut u8,
    out1: *mut u32,
    out2: *mut u32,
    out_bytes: *mut u8,
    key_type: u32,
    key_index: u32,
    key_flags: u32,
) -> c_int {
    trace_entry!(esp_wifi_get_key_internal);
    unsafe { ic_get_key_seven(out0, out1, out2, out_bytes, key_type, key_index, key_flags) }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_register_tx_cb_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_register_tx_cb_internal(callback: *const (), kind: u8) -> c_int {
    trace_entry!(esp_wifi_register_tx_cb_internal);
    unsafe { ic_register_tx_cb(callback, u32::from(kind), 1) };
    0
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "ieee80211_register_wapi_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_register_wapi_cb(callback: *mut c_void) -> c_int {
    trace_entry!(ieee80211_register_wapi_cb);
    unsafe { ieee80211_unregister_wapi_cb_external() };
    unsafe { ic_write_pointer(0x274, callback) };
    1
}

#[cfg(port_name = "esp_wifi_enable_sae_pk_only_mode_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_enable_sae_pk_only_mode_internal() {
    trace_entry!(esp_wifi_enable_sae_pk_only_mode_internal);
    if unsafe { nvs_u8(1046) } != 0 {
        unsafe {
            ic_write_u8(0x292, 1);
            ic_write_u8(0x293, 1);
        }
    } else {
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"Ignore transition_disable received".as_ptr().cast(),
            )
        };
    }
}

#[cfg(port_name = "esp_wifi_deauthenticate_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_deauthenticate_internal(reason: u8) {
    trace_entry!(esp_wifi_deauthenticate_internal);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    if unsafe { ptr::read_unaligned(sta.add(0x98).cast::<u32>()) } == 0 {
        return;
    }
    let status = unsafe { ptr::read(sta.add(0x140)) };
    if matches!(status, 1 | 2 | 5) {
        unsafe { ieee80211_sta_new_state((&raw mut g_ic).cast::<u8>().cast(), 0, u32::from(reason) << 8) };
    }
}

#[cfg(port_name = "esp_wifi_sta_notify_dpp_config_set_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_notify_dpp_config_set_internal(configured: u8) {
    trace_entry!(esp_wifi_sta_notify_dpp_config_set_internal);
    unsafe { ic_write_u8(0x2f4, configured) };
    let text = if configured != 0 {
        c"configured"
    } else {
        c"cleared"
    };
    unsafe {
        wifi_log(
            1,
            4,
            4,
            c"DPP credentials %s".as_ptr().cast(),
            text.as_ptr(),
        )
    };
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_set_key_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_set_key_internal(
    arg0: u32,
    arg1: u32,
    arg2: u32,
    arg3: *mut u8,
    arg4: u32,
    arg5: u32,
    arg6: u32,
) -> c_int {
    trace_entry!(esp_wifi_set_key_internal);
    let no_pmf = u32::from(unsafe { ic_u16(0x204) } == 0);
    let spp = u32::from(unsafe { ieee80211_get_spp_external(arg0, arg3) } != 0);
    unsafe { ic_set_key_nine(arg0, arg1, arg2, arg3, arg4, arg5, arg6, no_pmf, spp) }
}

#[cfg(port_name = "esp_wifi_sta_disable_owe_trans_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_disable_owe_trans_internal() {
    trace_entry!(esp_wifi_sta_disable_owe_trans_internal);
    if unsafe { nvs_u8(1046) } != 0 {
        unsafe {
            ic_write_u8(0x299, 1);
            wifi_log(
                1,
                4,
                4,
                c"OWE transition mode disabled based on AP notification for ssid:%s"
                    .as_ptr()
                    .cast(),
                nvs_ptr(8),
            );
        }
    } else {
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"Ignore transition disable received".as_ptr().cast(),
            )
        };
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_internal_supplicant_header_md5_check")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_internal_supplicant_header_md5_check(idf_md5: *const u8) -> c_int {
    trace_entry!(esp_wifi_internal_supplicant_header_md5_check);
    if idf_md5.is_null() {
        return 0;
    }
    let internal = unsafe { ptr::read(&raw const g_wifi_supplicant_funcs_md5) };
    let length = unsafe { strlen(internal) };
    if unsafe { strncmp(internal, idf_md5, length) } == 0 {
        return 0;
    }
    unsafe {
        net80211_printf(
            c"Invalid supplicant md5, internal: %s, idf: %s\n"
                .as_ptr()
                .cast(),
            internal,
            idf_md5,
        )
    };
    0x102
}

#[cfg(port_name = "esp_wifi_sta_disable_wpa2_authmode_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_disable_wpa2_authmode_internal() {
    trace_entry!(esp_wifi_sta_disable_wpa2_authmode_internal);
    if unsafe { nvs_u8(1046) } == 1 {
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"WPA3-Personal transition mode disabled based on AP notification for ssid:%s"
                    .as_ptr()
                    .cast(),
                nvs_ptr(8),
            );
            ic_write_u8(0x293, 1);
        }
    } else {
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"Ignore transition_disable received".as_ptr().cast(),
            )
        };
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_sta_get_bss_channel_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_sta_get_bss_channel_internal(argument: *mut u8) -> u8 {
    trace_entry!(esp_wifi_sta_get_bss_channel_internal);
    let mut storage = [0u8; 8];
    let result = unsafe { storage.as_mut_ptr().add(7) };
    core::hint::black_box(storage.as_mut_ptr());
    if unsafe { ic_pointer(0x10) }.is_null() || argument.is_null() {
        return 0;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return unsafe { ptr::read(result) };
    }
    unsafe {
        ptr::write(request, 116);
        request_set_handler(
            request,
            wifi_sta_get_bss_channel_process_external as *const (),
        );
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(12).cast::<*mut u8>(), result);
        ptr::write_unaligned(request.add(20).cast::<*mut u8>(), argument);
        ieee80211_ioctl(request.cast());
    }
    unsafe { ptr::read(result) }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "wifi_sta_get_bss_channel_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_sta_get_bss_channel_process(request: *const u8) -> c_int {
    trace_entry!(wifi_sta_get_bss_channel_process);
    let output = unsafe { ptr::read_unaligned(request.add(12).cast::<*mut u8>()) };
    if output.is_null() {
        return 0x102;
    }
    let bssid = unsafe { ptr::read_unaligned(request.add(20).cast::<*mut u8>()) };
    if bssid.is_null() {
        return 0x102;
    }
    if unsafe { ic_pointer(0x10) }.is_null() {
        unsafe { ptr::write(output, 0) };
        return 0;
    }
    let entry = unsafe { cnx_rc_search(bssid) };
    let channel = if entry.is_null() {
        unsafe { wifi_log(1, 64, 4, c"AP bss not found in rc list".as_ptr().cast()) };
        0
    } else {
        unsafe { ptr::read(entry.add(0xab)) }
    };
    unsafe { ptr::write(output, channel) };
    0
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_ap_deauth_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_ap_deauth_internal(address: *mut u8, reason: u32) -> c_int {
    trace_entry!(esp_wifi_ap_deauth_internal);
    if unsafe { ic_u32(0x74) } != 0 {
        return unsafe { esp_mesh_map_deauth(address, reason) };
    }
    if address.is_null() {
        return 0x102;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0;
    }
    unsafe {
        ptr::write(request, 94);
        request_set_handler(request, wifi_ap_remove_sta_node_process as *const ());
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), reason as u8);
        ptr::write_unaligned(request.add(12).cast::<*mut u8>(), address);
        ieee80211_ioctl(request.cast());
    }
    0
}

#[inline(always)]
unsafe fn wpa2_ent_request(argument: *mut c_void, command: u8, handler: *const ()) -> c_int {
    if argument.is_null() {
        return 0x102;
    }
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write_volatile(request, command);
        ptr::write_volatile(request.add(8).cast::<u16>(), 0);
        ptr::write_volatile(request.add(10), 0);
        ptr::write_volatile(request.add(12).cast::<*mut c_void>(), argument);
        ptr::write_volatile(request.add(4).cast::<*const ()>(), handler);
        ptr::write_volatile(request.add(20).cast::<u32>(), 0);
        ieee80211_ioctl(request.cast())
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_sta_wpa2_ent_enable_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_sta_wpa2_ent_enable_internal(argument: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_sta_wpa2_ent_enable_internal);
    unsafe { wpa2_ent_request(argument, 41, wifi_wpa2_ent_enable_process as *const ()) }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_sta_wpa2_ent_disable_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_sta_wpa2_ent_disable_internal(argument: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_sta_wpa2_ent_disable_internal);
    unsafe { wpa2_ent_request(argument, 42, wifi_wpa2_ent_disable_process as *const ()) }
}

#[inline(always)]
fn interface_available(interface: u32, mode: u32) -> bool {
    !((interface == 0 && mode & 253 != 1) || (interface == 1 && interface < mode.wrapping_sub(2)))
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_remain_on_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_remain_on_channel(params: *mut u32) -> c_int {
    trace_entry!(esp_wifi_remain_on_channel);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if params.is_null() {
        return 0x102;
    }
    let interface = unsafe { ptr::read(params) };
    if interface >= 3 {
        return 0x3004;
    }
    let mode = u32::from(unsafe { nvs_u8(0) });
    if !interface_available(interface, mode) {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"%s: Interface %d not available in mode %d".as_ptr().cast(),
                c"esp_wifi_remain_on_channel".as_ptr(),
                interface,
                mode,
            )
        };
        return 0x3005;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 86);
        ptr::write_unaligned(request.add(8).cast::<u16>(), 0);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(20).cast::<*mut u32>(), params);
        request_set_handler(request, wifi_roc_process as *const ());
        ptr::write_unaligned(request.add(12).cast::<u32>(), 0);
        ieee80211_ioctl(request.cast())
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_action_tx_req")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_action_tx_req(request_data: *mut u8) -> c_int {
    trace_entry!(esp_wifi_action_tx_req);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if request_data.is_null() {
        return 0x102;
    }
    let interface = unsafe { ptr::read_unaligned(request_data.cast::<u32>()) };
    if interface >= 3 {
        return 0x3004;
    }
    let mode = u32::from(unsafe { nvs_u8(0) });
    if !interface_available(interface, mode) {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"%s: Interface %d not available in mode %d".as_ptr().cast(),
                c"esp_wifi_action_tx_req".as_ptr(),
                interface,
                mode,
            )
        };
        return 0x3005;
    }
    let zero = [0u8; 6];
    if unsafe { memcmp(request_data.add(4).cast(), zero.as_ptr().cast(), 6) } == 0 {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"%s: Destination MAC address cannot be all zeros"
                    .as_ptr()
                    .cast(),
                c"esp_wifi_action_tx_req".as_ptr(),
            )
        };
        return 0x102;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write_volatile(request, 85);
        ptr::write_volatile(request.add(8).cast::<u16>(), 0);
        ptr::write_volatile(request.add(10), 0);
        ptr::write_volatile(request.add(20).cast::<*mut u8>(), request_data);
        ptr::write_volatile(
            request.add(4).cast::<*const ()>(),
            wifi_action_tx_process as *const (),
        );
        ptr::write_volatile(request.add(12).cast::<u32>(), 0);
        ieee80211_ioctl(request.cast())
    }
}

#[inline(always)]
fn op_class_channel_bit(channel: u8) -> u32 {
    match channel {
        1..=14 => u32::from(channel),
        36..=64 if channel & 3 == 0 => 1 + u32::from(channel - 36) / 4,
        100..=144 if channel & 3 == 0 => 9 + u32::from(channel - 100) / 4,
        149..=177 if channel & 3 == 1 => 21 + u32::from(channel - 149) / 4,
        _ => 0,
    }
}

/// # Safety
///
/// C ABI entry point for the retail body of the same name. Every pointer argument must meet that
/// body's contract: valid for the reads and writes it makes through it, or NULL where it accepts NULL.
#[cfg(port_name = "esp_wifi_op_class_supported_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_op_class_supported_internal(
    op_class: u8,
    first_channel: u8,
    last_channel: u8,
    channel_step: u8,
    bandwidth: u8,
    channel_flags: *mut u16,
) -> c_int {
    trace_entry!(esp_wifi_op_class_supported_internal);
    let mut country = [0u8; 3];
    let mut band_mode = 0u32;
    unsafe { esp_wifi_get_country_code(country.as_mut_ptr()) };
    let regdomain = unsafe { ieee80211_get_regdomain_external(country.as_ptr()) };
    unsafe { esp_wifi_get_band_mode(&raw mut band_mode) };
    if (115..=130).contains(&op_class) || ((81..=84).contains(&op_class) && band_mode & !2 != 1) {
        return 0;
    }
    let mut supported = 0;
    let mut channel = first_channel;
    while channel <= last_channel {
        if unsafe { ieee80211_regdomain_chan_in_range_external(u32::from(channel)) } == 0 {
            if unsafe { chm_get_band_external(first_channel) } == 1 {
                let old = unsafe { ptr::read_volatile(channel_flags) };
                let bit = 1u32.wrapping_shl(op_class_channel_bit(channel)) as u16;
                unsafe { ptr::write_volatile(channel_flags, old | bit) };
            }
        } else if bandwidth == 0 {
            supported = 1;
        } else if bandwidth <= 3
            && unsafe { get_channel_max_bandwidth_external(channel, regdomain) } > 1
        {
            let mask: u32 = match bandwidth {
                1 => 0x0aaa_aaaa,
                2 => 0x1555_5554,
                _ => 0,
            };
            if mask.wrapping_shr(op_class_channel_bit(channel)) & 1 != 0 {
                supported = 1;
            }
        }
        channel = channel.wrapping_add(channel_step);
    }
    supported
}

#[cfg(port_name = "esp_wifi_sta_pmf_enabled")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_sta_pmf_enabled() -> u16 {
    trace_entry!(esp_wifi_sta_pmf_enabled);
    unsafe { u16::from_le_bytes([ic_u8(0x204), ic_u8(0x205)]) }
}

#[cfg(port_name = "esp_wifi_use_supp_pmk_cache")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_use_supp_pmk_cache() -> u8 {
    trace_entry!(esp_wifi_use_supp_pmk_cache);
    unsafe { ic_u8(0x260) }
}

#[cfg(port_name = "ieee80211_espnow_get_init_flag")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_espnow_get_init_flag() -> u8 {
    trace_entry!(ieee80211_espnow_get_init_flag);
    unsafe { ic_u8(0x1d0) }
}

#[cfg(port_name = "wifi_sta_get_prof_password")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_sta_get_prof_password() -> *mut u8 {
    trace_entry!(wifi_sta_get_prof_password);
    unsafe { nvs_ptr(47) }
}

#[cfg(port_name = "ieee80211_sta_is_connected")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_sta_is_connected() -> c_int {
    trace_entry!(ieee80211_sta_is_connected);
    i32::from(unsafe { ptr::read(&raw const g_sta_connected_flag) } == 1)
}

#[cfg(port_name = "cipher_map_net80211_to_public_cipher")]
#[unsafe(no_mangle)]
pub extern "C" fn cipher_map_net80211_to_public_cipher(cipher: u32) -> c_int {
    trace_entry!(cipher_map_net80211_to_public_cipher);
    match cipher {
        0 => 0,
        1 => 3,
        2 => 12,
        3 => 4,
        4..=6 => 12,
        7 => 1,
        8 => 2,
        9 => 12,
        10 => 7,
        _ => 12,
    }
}

#[cfg(port_name = "cipher_type_map_public_to_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn cipher_type_map_public_to_internal(cipher: u32) -> u8 {
    trace_entry!(cipher_type_map_public_to_internal);
    match cipher {
        0 => 0,
        1 => 7,
        2 => 8,
        3 => 1,
        4 => 3,
        5 => 32,
        6 => 9,
        7 => 10,
        8 => 11,
        9 => 12,
        10 => 13,
        11 => 14,
        _ => 32,
    }
}

#[cfg(port_name = "ieee80211_get_cipher_mic_len")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_get_cipher_mic_len(cipher: u8) -> u8 {
    trace_entry!(ieee80211_get_cipher_mic_len);
    match cipher {
        3 | 4 => 8,
        7..=9 => 16,
        _ => 0,
    }
}

#[cfg(port_name = "chm_get_band_from_chan")]
#[unsafe(no_mangle)]
pub extern "C" fn chm_get_band_from_chan(_channel: u8) -> c_int {
    trace_entry!(chm_get_band_from_chan);
    1
}

#[cfg(port_name = "chm_get_current_band")]
#[unsafe(no_mangle)]
pub extern "C" fn chm_get_current_band() -> c_int {
    trace_entry!(chm_get_current_band);
    1
}

#[cfg(port_name = "chm_set_snd_chan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_set_snd_chan(channel: *mut u8) {
    trace_entry!(chm_set_snd_chan);
    let mode = unsafe { chm_get_snd_chan_mode_external(ptr::read(channel)) };
    unsafe {
        ptr::write(
            channel.add(1),
            if mode & 2 != 0 { 2 } else { (mode & 1) as u8 },
        )
    };
}

#[cfg(port_name = "chm_end_op_timeout")]
#[unsafe(no_mangle)]
pub extern "C" fn chm_end_op_timeout(argument: *mut c_void) {
    trace_entry!(chm_end_op_timeout);
    unsafe { ieee80211_timer_process_external(7, 8, argument as usize as u32) };
}

#[cfg(port_name = "chm_phy_change_channel.constprop.0")]
core::arch::global_asm!(
    ".globl chm_phy_change_channel",
    ".set chm_phy_change_channel, chm_phy_change_channel.constprop.0",
);

#[cfg(port_name = "chm_phy_change_channel.constprop.0")]
#[unsafe(export_name = "chm_phy_change_channel.constprop.0")]
pub extern "C" fn chm_phy_change_channel_constprop_0(frequency: u16, mode: c_int) {
    trace_entry!(chm_phy_change_channel_constprop_0);
    unsafe {
        pm_wake_up();
        ic_mac_deinit();
        phy_change_channel(frequency, 1, 0, mode);
        ic_mac_init();
        pm_wake_done();
    }
}

#[cfg(port_name = "chm_is_at_home_channel")]
#[unsafe(no_mangle)]
pub extern "C" fn chm_is_at_home_channel() -> c_int {
    trace_entry!(chm_is_at_home_channel);
    let chm = unsafe { chm_base() };
    i32::from(unsafe { ptr::read(chm.add(0x50)) == ptr::read(chm.add(0x52)) })
}

#[cfg(port_name = "chm_change_channel")]
#[unsafe(no_mangle)]
pub extern "C" fn chm_change_channel() {
    trace_entry!(chm_change_channel);
    let state = unsafe { chm_base() };
    let channel = unsafe { state.add(4) };
    let min_duration = unsafe { ptr::read_unaligned(state.add(8).cast::<u32>()) };
    let max_duration = unsafe { ptr::read_unaligned(state.add(12).cast::<u32>()) };
    let argument = unsafe { ptr::read_unaligned(state.add(16).cast::<*mut c_void>()) };
    let start_raw = unsafe { ptr::read_unaligned(state.add(20).cast::<*const ()>()) };
    unsafe {
        wifi_log(
            1,
            8,
            5,
            c"change: chan<%d,%d>, dur<%d,%d>".as_ptr().cast(),
            u32::from(ptr::read(state.add(4))),
            u32::from(ptr::read(state.add(5))),
            min_duration,
            max_duration,
        );
    }
    let is_chip: unsafe extern "C" fn() -> c_int = unsafe { mem::transmute(osi_function(4)) };
    if unsafe { is_chip() } == 0 || unsafe { ptr::read(state.add(0x52)) != ptr::read(state.add(4)) }
    {
        unsafe { chm_set_current_channel_external(channel) };
    }
    if !start_raw.is_null() {
        unsafe {
            wifi_log(1, 8, 5, c"enter start op, arg=%p".as_ptr().cast(), argument);
            let start: unsafe extern "C" fn(*mut c_void, c_int) = mem::transmute(start_raw);
            start(argument, 0);
        }
    }
    if min_duration == 0 && max_duration == 0 {
        unsafe {
            memset(state.add(4).cast(), 0, 24);
            ptr::write(state.add(4), u8::MAX);
        }
        return;
    }
    if min_duration != 0 && min_duration < max_duration {
        unsafe {
            wifi_log(1, 8, 5, c"start min timer".as_ptr().cast());
            osi_timer(0xe4, state.add(36).cast());
            osi_timer_arm(state.add(36).cast(), min_duration, false);
        }
    }
    unsafe {
        wifi_log(1, 8, 5, c"start max timer".as_ptr().cast());
        osi_timer(0xe4, state.add(56).cast());
        osi_timer_arm(state.add(56).cast(), max_duration, false);
    }
}

#[cfg(port_name = "ieee80211_regdomain_max_tx_power")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_regdomain_max_tx_power() -> i8 {
    trace_entry!(ieee80211_regdomain_max_tx_power);
    const MAP: [(i8, i8); 12] = [
        (-4, -1),
        (8, 2),
        (20, 5),
        (28, 7),
        (34, 8),
        (44, 11),
        (52, 13),
        (56, 14),
        (60, 15),
        (66, 16),
        (72, 18),
        (80, 20),
    ];
    let power = unsafe { phy_get_most_tpw() };
    for &(threshold, result) in &MAP {
        if power <= threshold {
            return result;
        }
    }
    20
}

#[cfg(port_name = "ieee80211_regdomain_get_country_info")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_get_country_info(
    country: *const u8,
    info: *mut u8,
    last_channel: *mut u8,
) -> c_int {
    trace_entry!(ieee80211_regdomain_get_country_info);
    let domain = unsafe { ieee80211_get_regdomain_external(country) };
    if domain.is_null() {
        return -1;
    }
    unsafe { memcpy(info.cast(), country.cast(), 3) };
    let count = unsafe { ptr::read(domain) };
    for index in 0..count {
        let entry = unsafe { domain.add(usize::from(index) * 4) };
        let first = unsafe { ptr::read(entry.add(2)) };
        let last = unsafe { ptr::read(entry.add(3)) };
        if unsafe { chm_get_band_external(last) } != 1 {
            continue;
        }
        if unsafe { ptr::read(info.add(3)) } == 0 {
            unsafe { ptr::write(info.add(3), first) };
        }
        let channels = unsafe { ptr::read(info.add(4)) }
            .wrapping_add(1u8.wrapping_add(last).wrapping_sub(first));
        unsafe {
            ptr::write(info.add(4), channels);
            ptr::write(last_channel, last);
        }
        let field = u16::from_le_bytes([unsafe { ptr::read(entry.add(4)) }, unsafe {
            ptr::read(entry.add(5))
        }]);
        unsafe { ptr::write(info.add(5), ((field >> 3) & 0x3f) as u8) };
    }
    0
}

#[cfg(port_name = "chm_get_current_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_get_current_channel() -> *mut u8 {
    trace_entry!(chm_get_current_channel);
    unsafe { chm_base().add(0x52) }
}

#[cfg(port_name = "chm_get_home_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_get_home_channel() -> *mut u8 {
    trace_entry!(chm_get_home_channel);
    unsafe { chm_base().add(0x50) }
}

#[cfg(port_name = "chm_get_chan_info")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_get_chan_info(channel: u8) -> *mut u8 {
    trace_entry!(chm_get_chan_info);
    if !(1..=14).contains(&channel) {
        ptr::null_mut()
    } else {
        unsafe { chm_base().add(0x54 + usize::from(channel - 1) * 12) }
    }
}

#[cfg(port_name = "chm_release_lock")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_release_lock() {
    trace_entry!(chm_release_lock);
    let chm = unsafe { chm_base() };
    unsafe {
        ptr::write_unaligned(chm.add(0x20).cast::<u32>(), 0);
        ptr::write_unaligned(chm.add(0x1c).cast::<u32>(), 0);
        ptr::write_unaligned(chm.add(0x4c).cast::<u16>(), 0);
    }
}

#[cfg(port_name = "chm_mhz2num")]
#[unsafe(no_mangle)]
pub extern "C" fn chm_mhz2num(mhz: u32, flags: u32) -> c_int {
    trace_entry!(chm_mhz2num);
    if mhz == 2484 {
        14
    } else if mhz < 2484 {
        (mhz.wrapping_sub(2407) as i32) / 5
    } else if flags & 0x80 == 0 {
        -1
    } else {
        (mhz.wrapping_sub(2512) / 20) as i32 + 15
    }
}

#[cfg(port_name = "chm_check_channel_is_valid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_check_channel_is_valid(channel: u8) -> c_int {
    trace_entry!(chm_check_channel_is_valid);
    let flags = unsafe { ptr::read_unaligned(nvs_ptr(1480).cast::<u32>()) };
    if flags & 1 != 0 && (1..=14).contains(&channel) {
        return 1;
    }
    if flags & 2 == 0 {
        return 0;
    }
    if (36..=64).contains(&channel) {
        return i32::from((channel - 36) % 4 == 0);
    }
    if (100..=144).contains(&channel) {
        return i32::from((channel - 100) % 4 == 0);
    }
    if (149..=177).contains(&channel) {
        return i32::from((channel - 149) % 4 == 0);
    }
    0
}

#[cfg(port_name = "ieee80211_regdomain_update_in_connect")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_update_in_connect(
    state: *mut u8,
    country: *const u8,
) -> c_int {
    trace_entry!(ieee80211_regdomain_update_in_connect);
    unsafe { ieee80211_regdomain_update_external(state.add(684), country) }
}

#[cfg(port_name = "ieee80211_regdomain_update_in_scan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_update_in_scan(
    state: *mut u8,
    country: *const u8,
) -> c_int {
    trace_entry!(ieee80211_regdomain_update_in_scan);
    unsafe { ieee80211_regdomain_update_external(state.add(80), country) }
}

#[cfg(port_name = "ieee80211_rate_ref_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_rate_ref_init() {
    trace_entry!(ieee80211_rate_ref_init);
    unsafe {
        ic_write_u8(465, 1);
        ic_write_u8(466, 0);
        ic_write_u8(468, 0);
    }
}

#[cfg(port_name = "ieee80211_regdomain_get_country")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_get_country() -> *mut WifiCountry {
    trace_entry!(ieee80211_regdomain_get_country);
    let configured = unsafe { nvs_ptr(0x404).cast::<WifiCountry>() };
    if unsafe { ptr::read_unaligned(nvs_ptr(0x40c).cast::<u32>()) } != 0 {
        return configured;
    }
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    if sta.is_null() || unsafe { ptr::read_unaligned(sta.add(0x98).cast::<u32>()) } != 5 {
        return configured;
    }
    let bss = unsafe { ptr::read_unaligned(sta.add(0xe4).cast::<*mut u8>()) };
    if bss.is_null() {
        return configured;
    }
    let country = unsafe { bss.add(0x2ac).cast::<WifiCountry>() };
    if unsafe { (*country).schan } != 0 {
        country
    } else {
        configured
    }
}

#[cfg(port_name = "ieee80211_regdomain_policy")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_policy() -> u32 {
    trace_entry!(ieee80211_regdomain_policy);
    unsafe { ptr::read_unaligned((&raw const (*regdomain_country_external()).policy)) }
}

#[cfg(port_name = "ieee80211_regdomain_min_chan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_min_chan(_band: u32) -> u8 {
    trace_entry!(ieee80211_regdomain_min_chan);
    if unsafe { ptr::read_unaligned(nvs_ptr(0x40c).cast::<u32>()) } == 0 {
        1
    } else {
        unsafe { (*regdomain_country_external()).schan }
    }
}

#[cfg(port_name = "ieee80211_regdomain_max_chan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_max_chan(_band: u32) -> u8 {
    trace_entry!(ieee80211_regdomain_max_chan);
    if unsafe { ptr::read_unaligned(nvs_ptr(0x40c).cast::<u32>()) } == 0 {
        14
    } else {
        let c = unsafe { &*regdomain_country_external() };
        c.schan.wrapping_add(c.nchan).wrapping_sub(1)
    }
}

#[cfg(port_name = "ieee80211_regdomain_ap_min_chan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_ap_min_chan(_band: u32) -> u8 {
    trace_entry!(ieee80211_regdomain_ap_min_chan);
    let value = unsafe { (*regdomain_country_external()).schan };
    if value == 0 {
        unsafe { nvs_u8(0x407) }
    } else {
        value
    }
}

#[cfg(port_name = "ieee80211_regdomain_ap_max_chan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_ap_max_chan(_band: u32) -> u8 {
    trace_entry!(ieee80211_regdomain_ap_max_chan);
    let c = unsafe { &*regdomain_country_external() };
    if c.schan | c.nchan == 0 {
        0
    } else {
        c.schan.wrapping_add(c.nchan).wrapping_sub(1)
    }
}

#[cfg(port_name = "ieee80211_regdomain_chan_num")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_chan_num(_band: u32) -> u8 {
    trace_entry!(ieee80211_regdomain_chan_num);
    if unsafe { ptr::read_unaligned(nvs_ptr(0x40c).cast::<u32>()) } == 0 {
        14
    } else {
        unsafe { (*regdomain_country_external()).nchan }
    }
}

#[cfg(port_name = "ieee80211_regdomain_is_active_scan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_is_active_scan(channel: u32) -> c_int {
    trace_entry!(ieee80211_regdomain_is_active_scan);
    i32::from(unsafe { ptr::read_unaligned(nvs_ptr(0x40c).cast::<u32>()) } != 0 || channel < 12)
}

#[cfg(port_name = "ieee80211_regdomain_chan_in_range")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_chan_in_range(channel: u32) -> u32 {
    trace_entry!(ieee80211_regdomain_chan_in_range);
    let band = unsafe { chm_get_band_external(channel as u8) };
    u32::from(
        channel <= u32::from(unsafe { regdomain_max_external(band) })
            && channel >= u32::from(unsafe { regdomain_min_external(band) }),
    )
}

#[cfg(port_name = "ieee80211_regdomain_check_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_check_channel(channel: u8) -> u32 {
    trace_entry!(ieee80211_regdomain_check_channel);
    if unsafe { chm_check_channel_external(channel) } == 0 {
        0
    } else {
        (unsafe { ieee80211_regdomain_chan_in_range_external(u32::from(channel)) }) & 1
    }
}

#[cfg(port_name = "ieee80211_regdomain_check_ap_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_check_ap_channel(channel: u32) -> u32 {
    trace_entry!(ieee80211_regdomain_check_ap_channel);
    let valid = unsafe { chm_check_channel_external(channel as u8) };
    let band = unsafe { chm_get_band_external(channel as u8) };
    if valid == 0
        || channel > u32::from(unsafe { regdomain_ap_max_external(band) })
        || channel < u32::from(unsafe { regdomain_ap_min_external(band) })
    {
        0
    } else {
        valid as u32
    }
}

#[cfg(port_name = "ieee80211_get_regdomain")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_get_regdomain(country: *const u8) -> *const u8 {
    trace_entry!(ieee80211_get_regdomain);
    let mut entry = &raw const regdomain_table;
    while unsafe { *entry } != 0x23 {
        if unsafe { memcmp(country.cast(), entry.cast(), 2) } == 0 {
            return unsafe { (&raw const regulatory_data).add(10 * usize::from(*entry.add(2))) };
        }
        entry = unsafe { entry.add(3) };
    }
    ptr::null()
}

#[cfg(port_name = "ieee80211_is_40mhz_valid_bw")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_is_40mhz_valid_bw(channel: u8) -> c_int {
    trace_entry!(ieee80211_is_40mhz_valid_bw);
    let country = unsafe { regdomain_country_external() };
    let rd = unsafe { get_regdomain_external(country.cast()) };
    if rd.is_null() {
        1
    } else {
        i32::from(unsafe { get_channel_max_bandwidth_external(channel, rd) } >= 2)
    }
}

#[cfg(port_name = "ieee80211_add_countryie")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_countryie(out: *mut u8) -> *mut u8 {
    trace_entry!(ieee80211_add_countryie);
    let c = unsafe { regdomain_country_external() };
    if unsafe { memcmp(c.cast(), c"01".as_ptr().cast(), 2) } == 0 {
        return out;
    }
    unsafe {
        *out = 7;
        *out.add(1) = 6;
        ptr::copy_nonoverlapping((*c).cc.as_ptr(), out.add(2), 3);
        *out.add(5) = (*c).schan;
        *out.add(6) = (*c).nchan;
        *out.add(7) = (*c).max_tx_power as u8;
        out.add(8)
    }
}

#[cfg(port_name = "ieee80211_add_dsparams")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_dsparams(out: *mut u8, channel: *const u8) -> *mut u8 {
    trace_entry!(ieee80211_add_dsparams);
    if channel.is_null()
        || (unsafe { ptr::read(channel.add(8)) } & 0x80 == 0
            && unsafe { ptr::read(channel.add(9)) } & 1 == 0)
    {
        return out;
    }
    unsafe {
        ptr::write(out, 3);
        ptr::write(out.add(1), 1);
        ptr::write(out.add(2), ptr::read(channel));
        out.add(3)
    }
}

#[cfg(port_name = "ieee80211_add_rates")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_rates(out: *mut u8, rates: *const u8) -> *mut u8 {
    trace_entry!(ieee80211_add_rates);
    let count = unsafe { ptr::read(rates) }.min(8);
    if count == 0 {
        return out;
    }
    unsafe {
        ptr::write(out, 1);
        ptr::write(out.add(1), count);
        ptr::copy_nonoverlapping(rates.add(1), out.add(2), usize::from(count));
        out.add(2 + usize::from(count))
    }
}

#[cfg(port_name = "ieee80211_add_xrates")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_xrates(out: *mut u8, rates: *const u8) -> *mut u8 {
    trace_entry!(ieee80211_add_xrates);
    let count = unsafe { ptr::read(rates) };
    if count <= 8 {
        return out;
    }
    let extra = count - 8;
    let advertise_h2e = unsafe { ptr::read(nvs_ptr(1196)) } == 1;
    let payload = unsafe {
        ptr::write(out, 50);
        ptr::write(out.add(1), extra + u8::from(advertise_h2e));
        if advertise_h2e {
            ptr::write(out.add(2), 0xfb);
            out.add(3)
        } else {
            out.add(2)
        }
    };
    unsafe {
        ptr::copy_nonoverlapping(rates.add(9), payload, usize::from(extra));
        payload.add(usize::from(extra))
    }
}

#[cfg(port_name = "get_channel_max_bandwidth")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn get_channel_max_bandwidth(channel: u8, rd: *const u8) -> u32 {
    trace_entry!(get_channel_max_bandwidth);
    if rd.is_null() {
        // SAFETY: wifi_log takes a NUL-terminated format without arguments here, as retail logs it.
        unsafe { wifi_log(1, 1, 1, c"rd is null".as_ptr().cast()) };
        return 0;
    }
    let count = unsafe { *rd };
    let entries = unsafe { rd.add(2) };
    for i in 0..count {
        let e = unsafe { entries.add(usize::from(i) * 4) };
        if channel >= unsafe { *e } && channel <= unsafe { *e.add(1) } {
            return (u32::from(unsafe { *e.add(2) }) | (u32::from(unsafe { *e.add(3) }) << 8)) & 7;
        }
    }
    if channel == 14 {
        return 1;
    }
    let minimum = unsafe { regdomain_min_external(chm_get_band_external(channel)) };
    for i in 0..count {
        let e = unsafe { entries.add(usize::from(i) * 4) };
        if minimum >= unsafe { *e } && minimum <= unsafe { *e.add(1) } {
            return (u32::from(unsafe { *e.add(2) }) | (u32::from(unsafe { *e.add(3) }) << 8)) & 7;
        }
    }
    0
}

#[cfg(port_name = "ieee80211_update_phy_country")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_update_phy_country() -> c_int {
    trace_entry!(ieee80211_update_phy_country);
    if unsafe { ic_u8(0x1e9) } > 1 {
        let update: unsafe extern "C" fn(*const u8) -> c_int =
            unsafe { mem::transmute(osi_function(0xd8)) };
        let _ = unsafe { update((*regdomain_country_external()).cc.as_ptr()) };
    }
    0
}

#[cfg(port_name = "ieee80211_regdomain_update")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_regdomain_update(dst: *mut u8, ie: *const u8) -> c_int {
    trace_entry!(ieee80211_regdomain_update);
    let band = unsafe { chm_get_current_band_external() };
    if dst.is_null() || ie.is_null() {
        return 0;
    }
    // Retail truncates the triplet count to a byte (zext.b): a length-0 element gives 255, so
    // band 1 returns before reading past the element.
    let count = ((i32::from(unsafe { *ie.add(1) }) - 3) / 3) as u8;
    if band == 1 && count > 1 {
        return 0;
    }
    let mut country = WifiCountry {
        cc: unsafe { [*ie.add(2), *ie.add(3), *ie.add(4)] },
        schan: 0,
        nchan: 0,
        max_tx_power: 0,
        reserved: [0; 2],
        policy: 0,
    };
    if band == 1 && count != 0 {
        let first = unsafe { *ie.add(5) };
        let channels = unsafe { *ie.add(6) };
        if first <= 14 && u16::from(first) + u16::from(channels) <= 15 {
            country.schan = first;
            country.nchan = channels;
            country.max_tx_power = unsafe { *ie.add(7) } as i8;
        }
    }
    if country.schan == 0 {
        return 0;
    }
    let configured = unsafe { nvs_ptr(0x404) };
    let policy = unsafe { ptr::read_unaligned(nvs_ptr(0x40c).cast::<u32>()) };
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    let associated = !sta.is_null()
        && matches!(
            unsafe { ptr::read_unaligned(sta.add(0x98).cast::<u32>()) },
            3 | 5
        );
    if policy == 0
        && associated
        && unsafe { memcmp(configured.cast(), (&raw const country).cast(), 12) } != 0
    {
        let _ = unsafe { ieee80211_update_phy_country_external() };
        unsafe { ic_write_u8(0x214, 1) };
    }
    if unsafe { memcmp(dst.cast(), (&raw const country).cast(), 12) } == 0 {
        return 1;
    }
    unsafe { memcpy(dst.cast(), (&raw const country).cast(), 12) };
    unsafe { ic_write_u8(0x214, 1) };
    if policy != 1 && associated {
        let _ = unsafe { ieee80211_update_phy_country_external() };
    }
    1
}

#[cfg(port_name = "chm_acquire_lock")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_acquire_lock(
    priority: u8,
    callback: *const (),
    context: *mut c_void,
) -> c_int {
    trace_entry!(chm_acquire_lock);
    let mut state = unsafe { chm_base() };
    if unsafe { *state.add(0x4c) } != 0 {
        if unsafe { *state.add(0x4d) } < priority {
            return 3;
        }
        unsafe { chm_cancel_op_external() };
        state = unsafe { chm_base() };
    }
    unsafe {
        *state.add(0x4c) = 1;
        *state.add(0x4d) = priority;
        ptr::write_unaligned(state.add(0x1c).cast::<*const ()>(), callback);
        ptr::write_unaligned(state.add(0x20).cast::<*mut c_void>(), context);
    }
    0
}

#[cfg(port_name = "chm_cancel_op")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_cancel_op() {
    trace_entry!(chm_cancel_op);
    let mut state = unsafe { chm_base() };
    if unsafe { *state.add(4) } != u8::MAX {
        unsafe { osi_timer(0xe4, state.add(0x24).cast()) };
        state = unsafe { chm_base() };
        unsafe { osi_timer(0xe4, state.add(0x38).cast()) };
        unsafe { chm_end_op_external(4) };
    }
    state = unsafe { chm_base() };
    let raw = unsafe { ptr::read_unaligned(state.add(0x1c).cast::<*const ()>()) };
    if !raw.is_null() {
        let callback: unsafe extern "C" fn(*mut c_void, c_int) = unsafe { mem::transmute(raw) };
        let context = unsafe { ptr::read_unaligned(state.add(0x20).cast::<*mut c_void>()) };
        unsafe { callback(context, 4) };
    }
}

#[cfg(port_name = "chm_deinit")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_deinit() {
    trace_entry!(chm_deinit);
    let state = unsafe { chm_base() };
    unsafe { osi_timer(0xe8, state.add(0x24).cast()) };
    let state = unsafe { chm_base() };
    unsafe { osi_timer(0xe8, state.add(0x38).cast()) };
}

#[cfg(port_name = "chm_end_op")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_end_op(status: c_int) {
    trace_entry!(chm_end_op);
    let state = unsafe { chm_base() };
    let callback = unsafe { ptr::read_unaligned(state.add(0x18).cast::<*const ()>()) };
    let argument = unsafe { ptr::read_unaligned(state.add(0x10).cast::<*mut c_void>()) };
    unsafe {
        memset(state.add(4).cast(), 0, 24);
        *state.add(4) = u8::MAX;
    }
    if !callback.is_null() {
        let call: unsafe extern "C" fn(*mut c_void, c_int) = unsafe { mem::transmute(callback) };
        unsafe { call(argument, status) };
    }
}

#[cfg(port_name = "chm_end_op_timeout_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_end_op_timeout_process(argument: u32) {
    trace_entry!(chm_end_op_timeout_process);
    if argument == 0 {
        let state = unsafe { chm_base() };
        unsafe { osi_timer(0xe4, state.add(0x38).cast()) };
    }
    unsafe { chm_end_op_external(0) };
}

#[cfg(port_name = "chm_get_channel_index")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_get_channel_index(channel: u8) -> u8 {
    trace_entry!(chm_get_channel_index);
    let scan = unsafe { scan_base() };
    let count = unsafe { *scan.add(0x48) };
    let channels = unsafe { ptr::read_unaligned(scan.add(0x4c).cast::<*const u8>()) };
    for index in 0..count {
        if unsafe { *channels.add(usize::from(index)) } == channel {
            return index;
        }
    }
    u8::MAX
}

#[cfg(port_name = "chm_get_snd_chan_mode")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_get_snd_chan_mode(channel: u8) -> c_int {
    trace_entry!(chm_get_snd_chan_mode);
    let minimum = u32::from(unsafe { regdomain_min_external(1) });
    let maximum = u32::from(unsafe { regdomain_max_external(1) });
    if channel == 14 {
        return 0;
    }
    let ordered = i32::from(channel);
    let upper = maximum.wrapping_sub(3) as i32;
    let lower = minimum.wrapping_add(3) as i32;
    let mut mode = 0;
    if channel < 10 && ordered < upper {
        mode |= 1;
    }
    if ordered > lower {
        mode |= 2;
    }
    mode
}

#[cfg(port_name = "chm_return_home_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_return_home_channel() {
    trace_entry!(chm_return_home_channel);
    let state = unsafe { chm_base() };
    unsafe {
        wifi_log(
            1,
            8,
            5,
            c"back home chan=<%u,%u>, current chan=<%u,%u>"
                .as_ptr()
                .cast(),
            u32::from(*state.add(0x50)),
            u32::from(*state.add(0x51)),
            u32::from(*state.add(0x52)),
            u32::from(*state.add(0x53)),
        );
        if *state.add(0x50) != *state.add(0x52) || *state.add(0x51) != *state.add(0x53) {
            chm_set_current_channel_external(state.add(0x50));
        }
    }
}

#[cfg(port_name = "chm_set_current_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_set_current_channel(channel: *const u8) {
    trace_entry!(chm_set_current_channel);
    let mut number = unsafe { *channel };
    if !(1..=14).contains(&number) {
        unsafe {
            wifi_log(
                1,
                8,
                1,
                c"invalid channel, ch_num:%d".as_ptr().cast(),
                c_int::from(number),
            )
        };
        return;
    }
    let info = unsafe { chm_get_chan_info_external(number) };
    if info.is_null() {
        unsafe {
            wifi_log(
                1,
                8,
                1,
                c"invalid channel info, ch_num:%d".as_ptr().cast(),
                c_int::from(number),
            )
        };
        return;
    }
    let mut frequency = unsafe { ptr::read_unaligned(info.add(2).cast::<u16>()) };
    unsafe { ic_set_current_channel(channel) };
    let secondary = unsafe { *channel.add(1) };
    number = unsafe { *channel };
    let bandwidth = if secondary == 2 && (5..=13).contains(&number) {
        frequency = frequency.wrapping_sub(10);
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"ht40d freq=%d, chan=%d".as_ptr().cast(),
                c_int::from(frequency),
                c_int::from(number),
            )
        };
        3
    } else if secondary == 1 && (1..=9).contains(&number) {
        frequency = frequency.wrapping_add(10);
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"ht40u freq=%d, chan=%d".as_ptr().cast(),
                c_int::from(frequency),
                c_int::from(number),
            )
        };
        2
    } else {
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"ht20 freq=%d, chan=%d".as_ptr().cast(),
                c_int::from(frequency),
                c_int::from(number),
            )
        };
        let is_chip: unsafe extern "C" fn() -> c_int = unsafe { mem::transmute(osi_function(4)) };
        i32::from(unsafe { is_chip() } == 0)
    };
    unsafe { chm_phy_change_channel(frequency, bandwidth) };
    let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
    unsafe { osi_mutex(0x54, lock) };
    let state = unsafe { chm_base() };
    unsafe {
        *state.add(0x52) = *channel;
        *state.add(0x53) = *channel.add(1);
        osi_mutex(0x58, lock);
    }
}

#[cfg(port_name = "chm_set_home_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_set_home_channel(channel: *const u8) {
    trace_entry!(chm_set_home_channel);
    if channel.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"wl_chm.c".as_ptr(),
                662,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
    unsafe { osi_mutex(0x54, lock) };
    let state = unsafe { chm_base() };
    let old_primary = unsafe { *state.add(0x50) };
    let old_secondary = unsafe { *state.add(0x51) };
    let new_primary = unsafe { *channel };
    let new_secondary = unsafe { *channel.add(1) };
    unsafe {
        *state.add(0x50) = new_primary;
        *state.add(0x51) = new_secondary;
        osi_mutex(0x58, ptr::read(&raw const g_wifi_global_lock));
    }
    if new_primary != old_primary || new_secondary != old_secondary {
        let mut event = [0u32; 4];
        unsafe {
            *(event.as_mut_ptr().cast::<u8>()) = old_primary;
            *event.as_mut_ptr().add(1) = u32::from(old_secondary);
            *(event.as_mut_ptr().add(2).cast::<u8>()) = *channel;
            *event.as_mut_ptr().add(3) = u32::from(*channel.add(1));
            wifi_event_post_external(43, event.as_ptr().cast(), 16);
            ic_write_u8(0x214, 1);
        }
    }
}

#[cfg(port_name = "chm_start_op")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_start_op(
    operation: *const u8,
    minimum: u32,
    maximum: u32,
    start: *const (),
    end: *const (),
    argument: *mut c_void,
) -> c_int {
    trace_entry!(chm_start_op);
    let state = unsafe { chm_base() };
    if unsafe { *state.add(4) } != u8::MAX {
        return 3;
    }
    unsafe {
        *state.add(4) = *operation;
        *state.add(5) = *operation.add(1);
        ptr::write_unaligned(state.add(8).cast::<u32>(), minimum);
        ptr::write_unaligned(state.add(0xc).cast::<u32>(), maximum);
        ptr::write_unaligned(state.add(0x10).cast::<*mut c_void>(), argument);
        ptr::write_unaligned(state.add(0x14).cast::<*const ()>(), start);
        ptr::write_unaligned(state.add(0x18).cast::<*const ()>(), end);
        chm_change_channel_external();
    }
    0
}

#[cfg(port_name = "chm_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chm_init(argument: *mut c_void) {
    trace_entry!(chm_init);
    let mode = unsafe { ptr::read_unaligned(nvs_ptr(1480).cast::<u32>()) };
    unsafe { ic_write_u8(0x2a1, mode as u8) };
    let state = unsafe { chm_base() };
    unsafe { *state.add(0x4f) = 14 };
    for index in 0..14usize {
        let entry = unsafe { state.add(0x54 + index * 12) };
        let frequency = if index == 13 {
            2484
        } else {
            2412 + 5 * index as u16
        };
        unsafe {
            ptr::write_unaligned(entry.add(2).cast::<u16>(), frequency);
            ptr::write_unaligned(entry.add(8).cast::<u32>(), 131);
            if *entry == 0 {
                *entry = chm_mhz2num_external(frequency, 131);
            }
        }
    }
    let mut channel = [0u8; 2];
    if unsafe { nvs_u8(0) } == 2 {
        if mode == 2 || (mode != 1 && unsafe { nvs_u8(1332) } == 0 && unsafe { nvs_u8(1337) } != 0)
        {
            channel = unsafe { [nvs_u8(1336), nvs_u8(1335)] };
        } else {
            channel = unsafe { [nvs_u8(1011), nvs_u8(1020)] };
        }
    } else {
        channel[0] = if mode == 1 {
            unsafe { regdomain_min_external(1) }
        } else {
            1
        };
    }
    let state = unsafe { chm_base() };
    unsafe {
        *state.add(4) = u8::MAX;
        ptr::write_unaligned(state.cast::<*mut c_void>(), argument);
        chm_set_home_channel_external(channel.as_ptr());
        chm_set_current_channel_external(channel.as_ptr());
    }
    let setfn: unsafe extern "C" fn(*mut c_void, *const (), *mut c_void) =
        unsafe { mem::transmute(osi_function(0xec)) };
    let state = unsafe { chm_base() };
    unsafe {
        setfn(
            state.add(0x24).cast(),
            chm_end_op_timeout_external as *const (),
            ptr::null_mut(),
        );
        setfn(
            state.add(0x38).cast(),
            chm_end_op_timeout_external as *const (),
            1usize as *mut c_void,
        );
    }
}

#[cfg(port_name = "ieee80211_find_elem_match")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_find_elem_match(
    id: u8,
    elements: *const u8,
    mut remaining: c_int,
    pattern: *const u8,
    pattern_length: c_int,
    pattern_offset: c_int,
) -> *const u8 {
    trace_entry!(ieee80211_find_elem_match);
    let mut element = elements;
    let pattern_end = (pattern_offset as u32).wrapping_add(pattern_length as u32) as c_int;
    while remaining > 1 {
        let payload_length = c_int::from(unsafe { *element.add(1) });
        let element_length = payload_length + 2;
        if element_length > remaining {
            break;
        }
        if unsafe { *element } == id
            && payload_length >= pattern_end
            && unsafe {
                memcmp(
                    element.add(2).offset(pattern_offset as isize).cast(),
                    pattern.cast(),
                    pattern_length as usize,
                )
            } == 0
        {
            return element;
        }
        element = unsafe { element.add(element_length as usize) };
        remaining -= element_length;
    }
    ptr::null()
}

#[cfg(port_name = "ieee80211_find_elem")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_find_elem(
    id: u8,
    elements: *const u8,
    length: c_int,
) -> *const u8 {
    trace_entry!(ieee80211_find_elem);
    unsafe { ieee80211_find_elem_match_external(id, elements, length, ptr::null(), 0, 0) }
}

#[cfg(port_name = "ieee80211_find_ie")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_find_ie(
    id: u8,
    elements: *const u8,
    length: c_int,
) -> *const u8 {
    trace_entry!(ieee80211_find_ie);
    unsafe { ieee80211_find_elem_external(id, elements, length) }
}

#[cfg(port_name = "ieee80211_freedom_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_freedom_init() {
    trace_entry!(ieee80211_freedom_init);
    unsafe {
        for offset in 0..4 {
            ic_write_u8(0x1c0 + offset, 0);
        }
        ic_register_tx_cb(ieee80211_freedom_inside_cb as *const (), 8, 0);
    }
}

#[cfg(port_name = "ieee80211_freedom_deinit")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_freedom_deinit() {
    trace_entry!(ieee80211_freedom_deinit);
    unsafe {
        ic_write_u32(0x1c0, 0);
        pp_unregister_tx_cb(8);
    }
}

#[cfg(port_name = "ieee80211_setup_pmf")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_setup_pmf() {
    trace_entry!(ieee80211_setup_pmf);
    unsafe {
        let _ =
            ieee80211_recv_action_register_external(8, 0, ieee80211_recv_sa_query_req as *const ());
        let _ = ieee80211_recv_action_register_external(
            8,
            1,
            ieee80211_recv_sa_query_resp as *const (),
        );
        let _ =
            ieee80211_send_action_register_external(8, 0, ieee80211_send_sa_query_req as *const ());
        let _ = ieee80211_send_action_register_external(
            8,
            1,
            ieee80211_send_sa_query_resp as *const (),
        );
    }
}

#[cfg(port_name = "ieee80211_user_ie_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_user_ie_init() {
    trace_entry!(ieee80211_user_ie_init);
    unsafe {
        for offset in [0x88usize, 0x8c, 0x90, 0x94, 0x98, 0x9c] {
            ic_write_u32(offset, 0);
        }
        memset((&raw mut g_ic).cast::<u8>().add(0xa0).cast(), 0, 40);
        for offset in [0xc8usize, 0xcc, 0x2b4, 0x2b8] {
            ic_write_u32(offset, 0);
        }
    }
}

#[cfg(port_name = "ieee80211_ifattach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ifattach() -> c_int {
    trace_entry!(ieee80211_ifattach);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    let ap = unsafe { ic_pointer(0x14).cast::<u8>() };
    if !sta.is_null() {
        unsafe { ptr::write_unaligned(sta.add(0x144).cast::<u32>(), 0) };
        let result = unsafe { ieee80211_phy_init_external(sta, 1, u32::from(ic_u8(0x2a4))) };
        if result != 0 {
            return result;
        }
    }
    if !ap.is_null() {
        unsafe { ptr::write_unaligned(ap.add(0x144).cast::<u32>(), 0) };
        let result = unsafe { ieee80211_phy_init_external(ap, 1, u32::from(ic_u8(0x2a2))) };
        if result != 0 {
            return result;
        }
    }
    unsafe {
        ic_write_u16(0x20, 100);
        ieee80211_crypto_attach_external((&raw mut g_ic).cast::<u8>());
        ieee80211_proto_attach_external((&raw mut g_ic).cast::<u8>());
        if !sta.is_null() && ic_u8(0x2a4) == 3 {
            ieee80211_ht_attach(sta);
        }
        if !ap.is_null() && ic_u8(0x2a2) == 3 {
            ieee80211_ht_attach(ap);
        }
        ieee80211_rate_ref_init_external();
        ieee80211_scan_attach_external((&raw mut g_ic).cast::<u8>());
        ieee80211_action_vendor_spec_attach_external();
        ieee80211_ftm_attach();
        ic_write_u32(0x74, 0);
        ic_write_u32(0x2a8, 0);
        ic_write_u32(0x2ac, 0);
        ieee80211_user_ie_init_external();
        ieee80211_freedom_init_external();
        ieee80211_rfid_locp_recv_reset_external();
    }
    0
}

#[cfg(port_name = "ieee80211_ifdetach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ifdetach() -> c_int {
    trace_entry!(ieee80211_ifdetach);
    unsafe {
        ieee80211_freedom_deinit_external();
        ieee80211_ftm_detach();
        ieee80211_scan_deattach_external();
        let _ = ieee80211_phy_deinit_external();
    }
    0
}

#[cfg(port_name = "wifi_create_sta")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_create_sta() -> c_int {
    trace_entry!(wifi_create_sta);
    if unsafe { ic_pointer(0x10) }.is_null() {
        let sta = unsafe { osi_wifi_zalloc(580) };
        if sta.is_null() {
            return 257;
        }
        let mode = unsafe { nvs_u8(156) };
        unsafe {
            ptr::write_unaligned(sta.add(0x138).cast::<u32>(), 0);
            ptr::write_unaligned(sta.add(0x98).cast::<u32>(), 0);
            ic_write_pointer(0x10, sta.cast());
            ic_write_u8(0x2a4, mode);
            *sta.add(0x154) = mode;
            ptr::write_unaligned(
                sta.add(0x226).cast::<u16>(),
                ptr::read_unaligned(nvs_ptr(1190).cast()),
            );
        }
        let node = unsafe { osi_wifi_zalloc(1008) };
        unsafe { ptr::write_unaligned(sta.add(0xe8).cast::<*mut u8>(), node) };
        let band = unsafe { chm_get_current_band_external() };
        unsafe { ic_write_u8(0x29e, nvs_u8(157)) };
        let phy_mode = unsafe { ic_u8(0x2a4 + usize::from(band != 1)) };
        if node.is_null() {
            unsafe {
                osi_free(sta.cast());
                ic_write_pointer(0x10, ptr::null_mut());
            }
            return 257;
        }
        unsafe {
            ptr::copy_nonoverlapping([0xffu8; 6].as_ptr(), node.add(4), 6);
            let _ = ieee80211_phy_init_external(sta, band as u32, u32::from(phy_mode));
            ptr::write_unaligned(node.cast::<*mut u8>(), sta);
            if phy_mode == 3 {
                ieee80211_ht_attach(sta);
            }
            ic_register_rx_cb(sta_rx_cb as *const (), 0);
            ic_register_michael_mic_failure_cb(sta_michael_mic_failure as *const ());
            ieee80211_setup_pmf_external();
        }
    }
    unsafe { ic_set_interface(0, ic_pointer(0x10).cast()) };
    0
}

#[cfg(port_name = "wifi_destroy_sta")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_destroy_sta() {
    trace_entry!(wifi_destroy_sta);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    if !sta.is_null() {
        if unsafe { *sta.add(0x154) } == 3 {
            unsafe { ieee80211_ht_deattach(sta) };
        }
        let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
        unsafe {
            osi_mutex(0x54, lock);
            ic_write_pointer(0x10, ptr::null_mut());
            osi_mutex(0x58, lock);
            osi_free(ptr::read_unaligned(sta.add(0xe8).cast::<*mut c_void>()));
            osi_free(sta.cast());
            cnx_clear_blacklist();
            cnx_remove_all_rc();
            ic_register_rx_cb(ptr::null(), 0);
        }
    }
    unsafe { ic_set_interface(0, ic_pointer(0x10).cast()) };
}

#[cfg(port_name = "wifi_mode_set")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_mode_set(mode: u32) -> c_int {
    trace_entry!(wifi_mode_set);
    let table = unsafe { ptr::read(&raw const net80211_funcs).cast::<u8>() };
    let create = unsafe { ptr::read_unaligned(table.add(0xc0).cast::<*const ()>()) };
    let destroy = unsafe { ptr::read_unaligned(table.add(0xc4).cast::<*const ()>()) };
    match mode {
        0 => unsafe {
            wifi_log(1, 1, 3, c"mode : null".as_ptr().cast());
            wifi_destroy_sta_external();
            if !destroy.is_null() {
                let call: unsafe extern "C" fn() = mem::transmute(destroy);
                call();
            }
            0
        },
        1 => unsafe {
            let result = wifi_create_sta_external();
            if result != 0 {
                return result;
            }
            if !destroy.is_null() {
                let call: unsafe extern "C" fn() = mem::transmute(destroy);
                call();
            }
            wifi_log(
                1,
                1,
                3,
                c"mode : sta (%02x:%02x:%02x:%02x:%02x:%02x)"
                    .as_ptr()
                    .cast(),
                u32::from(ic_u8(0x20e)),
                u32::from(ic_u8(0x20f)),
                u32::from(ic_u8(0x210)),
                u32::from(ic_u8(0x211)),
                u32::from(ic_u8(0x212)),
                u32::from(ic_u8(0x213)),
            );
            0
        },
        2 | 3 => unsafe {
            if mode == 3 {
                let result = wifi_create_sta_external();
                if result != 0 {
                    return result;
                }
            }
            if create.is_null() {
                return 258;
            }
            let call: unsafe extern "C" fn() -> c_int = mem::transmute(create);
            let result = call();
            if result != 0 {
                return result;
            }
            if mode == 2 {
                wifi_destroy_sta_external();
                wifi_log(
                    1,
                    1,
                    3,
                    c"mode : softAP (%02x:%02x:%02x:%02x:%02x:%02x)"
                        .as_ptr()
                        .cast(),
                    u32::from(ic_u8(0x208)),
                    u32::from(ic_u8(0x209)),
                    u32::from(ic_u8(0x20a)),
                    u32::from(ic_u8(0x20b)),
                    u32::from(ic_u8(0x20c)),
                    u32::from(ic_u8(0x20d)),
                );
            } else {
                wifi_log(1, 1, 3,
                    c"mode : sta (%02x:%02x:%02x:%02x:%02x:%02x) + softAP (%02x:%02x:%02x:%02x:%02x:%02x)".as_ptr().cast(),
                    u32::from(ic_u8(0x20e)), u32::from(ic_u8(0x20f)), u32::from(ic_u8(0x210)),
                    u32::from(ic_u8(0x211)), u32::from(ic_u8(0x212)), u32::from(ic_u8(0x213)),
                    u32::from(ic_u8(0x208)), u32::from(ic_u8(0x209)), u32::from(ic_u8(0x20a)),
                    u32::from(ic_u8(0x20b)), u32::from(ic_u8(0x20c)), u32::from(ic_u8(0x20d)));
            }
            0
        },
        _ => 258,
    }
}

#[cfg(port_name = "cnx_get_authtype_strength")]
#[unsafe(no_mangle)]
pub extern "C" fn cnx_get_authtype_strength(authentication: u32) -> i8 {
    trace_entry!(cnx_get_authtype_strength);
    const STRENGTH: [i8; 18] = [0, 1, 2, 4, 4, 6, 7, 7, 5, 3, 9, -1, -1, 7, 8, 8, 5, -1];
    STRENGTH.get(authentication as usize).copied().unwrap_or(-1)
}

#[cfg(port_name = "ieee80211_cipher_name")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_cipher_name(cipher: u32) -> *const u8 {
    trace_entry!(ieee80211_cipher_name);
    match cipher {
        0 => c"NONE".as_ptr().cast(),
        1 => c"TKIP".as_ptr().cast(),
        2 => c"AES-OCB".as_ptr().cast(),
        3 => c"CCMP".as_ptr().cast(),
        4 => c"TKIP-MIC".as_ptr().cast(),
        5 => c"CKIP".as_ptr().cast(),
        6 => c"WEP".as_ptr().cast(),
        7 => c"WEP40".as_ptr().cast(),
        8 => c"WEP104".as_ptr().cast(),
        9 => c"CMAC128".as_ptr().cast(),
        10 => c"SMS4".as_ptr().cast(),
        11 => c"GCM".as_ptr().cast(),
        12 => c"GCM256".as_ptr().cast(),
        13 => c"GMAC128".as_ptr().cast(),
        14 => c"GMAC256".as_ptr().cast(),
        32 => c"INVALID".as_ptr().cast(),
        _ => c"UNKNOWN".as_ptr().cast(),
    }
}

#[cfg(port_name = "ieee80211_scan_attach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_scan_attach(ic: *mut u8) {
    trace_entry!(ieee80211_scan_attach);
    let scan = unsafe { scan_base() };
    unsafe {
        ptr::write_unaligned(ic.add(4).cast::<*mut u8>(), scan);
        *scan.add(0x9b) = u8::MAX;
        ptr::write_unaligned(scan.add(0x30).cast::<u32>(), 120);
        ptr::write_unaligned(scan.add(0x38).cast::<u32>(), 360);
        ptr::write_unaligned(scan.add(0x4c).cast::<*mut u8>(), &raw mut g_scan_chan_list);
        *scan.add(0x48) = 14;
        ptr::write_unaligned(scan.add(0x118).cast::<u16>(), 30);
        ptr::write_unaligned(scan.add(0x34).cast::<u32>(), 0);
        *scan.add(0xa3) = 0;
        *scan.add(0x110) = 0;
        ptr::write_unaligned(scan.add(0x114).cast::<u32>(), 0);
        *scan.add(0x11a) = 0;
        scan_reset_default_app_params_external();
    }
    let setfn: unsafe extern "C" fn(*mut c_void, *const (), *mut c_void) =
        unsafe { mem::transmute(osi_function(0xec)) };
    let scan = unsafe { scan_base() };
    unsafe {
        setfn(
            scan.add(4).cast(),
            scan_inter_channel_timeout as *const (),
            ptr::null_mut(),
        );
    }
    let scan = unsafe { scan_base() };
    unsafe {
        setfn(
            scan.add(0x18).cast(),
            scan_enter_oper_channel as *const (),
            ptr::null_mut(),
        );
    }
    let scan = unsafe { scan_base() };
    unsafe {
        ptr::write_unaligned(ic.add(0x1a8).cast::<*mut u8>(), ic.add(0x1a4));
        ptr::write_unaligned(ic.add(0x1a4).cast::<u32>(), 0);
        wifi_log(
            1,
            9,
            5,
            c"hint=%d, act_dur=<%d,%d>, pas_dur=%d, nchans=%d history_num=%d"
                .as_ptr()
                .cast(),
            u32::from(*scan.add(0x9b)),
            ptr::read_unaligned(scan.add(0x34).cast::<u32>()),
            ptr::read_unaligned(scan.add(0x30).cast::<u32>()),
            ptr::read_unaligned(scan.add(0x38).cast::<u32>()),
            u32::from(*scan.add(0x48)),
            u32::from(*scan.add(0x110)),
        );
    }
}

#[cfg(port_name = "ieee80211_scan_deattach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_scan_deattach() {
    trace_entry!(ieee80211_scan_deattach);
    let scan = unsafe { scan_base() };
    unsafe { osi_timer(0xe8, scan.add(4).cast()) };
    let scan = unsafe { scan_base() };
    unsafe { osi_timer(0xe8, scan.add(0x18).cast()) };
}

#[cfg(port_name = "scan_add_probe_ssid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_add_probe_ssid(index: u32, ssid: *const u8, length: u32, mode: u8) {
    trace_entry!(scan_add_probe_ssid);
    if index > 2 {
        return;
    }
    if mode == 1 {
        if ssid.is_null() || length > 32 {
            return;
        }
        let scan = unsafe { scan_base() };
        let slot = unsafe { scan.add(0x50 + index as usize * 36) };
        unsafe {
            ptr::write_unaligned(slot.cast::<u32>(), length);
            memset(slot.add(4).cast(), 0, 32);
            let scan = scan_base();
            memcpy(
                scan.add(0x54 + index as usize * 36).cast(),
                ssid.cast(),
                length as usize,
            );
        }
    }
    unsafe { *scan_base().add(0x98 + index as usize) = mode };
}

#[cfg(port_name = "scan_build_chan_list")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_build_chan_list(flags: u32, channel: u8) -> c_int {
    trace_entry!(scan_build_chan_list);
    let list = unsafe { ptr::read_unaligned(scan_base().add(0x4c).cast::<*mut u8>()) };
    for index in 0..14usize {
        unsafe { *list.add(index) = index as u8 + 1 };
    }
    unsafe { *scan_base().add(0x48) = 14 };
    if flags & 0x20000 == 0 {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"first chan=%d".as_ptr().cast(),
                c_int::from(*list),
            )
        };
        return 0;
    }
    if channel <= 14 {
        let mut index = channel.wrapping_sub(1);
        while index != 0 {
            let list = unsafe { ptr::read_unaligned(scan_base().add(0x4c).cast::<*mut u8>()) };
            unsafe { *list.add(usize::from(index)) = *list.add(usize::from(index - 1)) };
            index -= 1;
        }
        let list = unsafe { ptr::read_unaligned(scan_base().add(0x4c).cast::<*mut u8>()) };
        unsafe { *list = channel };
    }
    if unsafe { ic_u8(0x2f5) } & 1 != 0 {
        let owe_channel = unsafe { *sta_get_owe_data().add(0x55) };
        if owe_channel != channel && owe_channel <= 14 {
            let mut index = unsafe { chm_get_channel_index_external(owe_channel) };
            if index != 255 {
                if owe_channel < channel {
                    index = u32::from((index as u8).wrapping_add(1));
                }
                while index > 1 {
                    let list =
                        unsafe { ptr::read_unaligned(scan_base().add(0x4c).cast::<*mut u8>()) };
                    unsafe { *list.add(index as usize) = *list.add(index as usize - 1) };
                    index -= 1;
                }
                let list = unsafe { ptr::read_unaligned(scan_base().add(0x4c).cast::<*mut u8>()) };
                unsafe { *list.add(1) = owe_channel };
            }
        }
    }
    let list = unsafe { ptr::read_unaligned(scan_base().add(0x4c).cast::<*mut u8>()) };
    unsafe {
        wifi_log(
            1,
            8,
            4,
            c"first chan=%d".as_ptr().cast(),
            c_int::from(*list),
        )
    };
    0
}

#[cfg(port_name = "scan_cancel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_cancel() -> c_int {
    trace_entry!(scan_cancel);
    let mut scan = unsafe { scan_base() };
    let gate: *const c_void;
    if unsafe { *scan.add(0x46) } & 1 != 0 {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"cancel previous scan, ss_state=0x%x, just_scan=%d"
                    .as_ptr()
                    .cast(),
                u32::from(*scan.add(0x46)),
                c_int::from(*scan.add(0x47)),
            );
            ptr::write_unaligned(scan_base().add(0x46).cast::<u16>(), 0);
            chm_cancel_op_external();
            scan = scan_base();
            osi_timer(0xe4, scan.add(0x18).cast());
            scan = scan_base();
            osi_timer(0xe4, scan.add(4).cast());
            scan_set_global_scan_times();
            scan = scan_base();
            ic_write_u8(0x2f6, 0);
            *scan.add(0xa3) = 0;
            *scan.add(0x11a) = 0;
            *scan.add(0x119) = 0;
            scan_reset_offchan_duration_external();
        }
        if unsafe { ic_u32(0x74) } == 0 {
            return 0;
        }
        gate = unsafe { ptr::read_unaligned(scan.add(0x3c).cast::<*const c_void>()) };
    } else {
        gate = unsafe { ic_u32(0x74) as usize as *const c_void };
    }
    if gate.is_null() {
        0
    } else if unsafe { ptr::read_unaligned(scan_base().add(0x3c).cast::<u32>()) } == 0 {
        -1
    } else {
        0
    }
}

#[cfg(port_name = "scan_enter_oper_channel_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_enter_oper_channel_process(argument: u32) {
    trace_entry!(scan_enter_oper_channel_process);
    if unsafe { *scan_base().add(0x46) } & 1 == 0 {
        return;
    }
    let timer = unsafe { ptr::read_volatile(0x6003_5000usize as *const u32) };
    unsafe {
        wifi_log(
            1,
            8,
            5,
            c"oper_channel: arg=%p time=%d".as_ptr().cast(),
            argument,
            timer,
        );
        let _ = scan_pm_offchan_external(scan_enter_oper_channel_handler as *const ());
    }
}

#[cfg(port_name = "scan_flush_all_tx_buf")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_flush_all_tx_buf(transmit: u32) {
    trace_entry!(scan_flush_all_tx_buf);
    loop {
        let packet = unsafe { ic_pointer(0x1a4).cast::<u8>() };
        if packet.is_null() {
            return;
        }
        unsafe { wifi_log(1, 8, 5, c"send eb=%p at home".as_ptr().cast(), packet) };
        let head = unsafe { ic_pointer(0x1a4).cast::<u8>() };
        let next = unsafe { ptr::read_unaligned(head.add(0x28).cast::<*mut u8>()) };
        unsafe { ic_write_pointer(0x1a4, next.cast()) };
        if next.is_null() {
            unsafe { ic_write_pointer(0x1a8, (&raw mut g_ic).cast::<u8>().add(0x1a4).cast()) };
        }
        unsafe { ptr::write_unaligned(packet.add(0x28).cast::<u32>(), 0) };
        if transmit != 0 {
            unsafe { ic_tx_pkt(packet) };
        } else {
            unsafe {
                wifi_log(1, 64, 3, c"clear tx_buf".as_ptr().cast());
                ic_ebuf_recycle_tx(packet);
            }
        }
    }
}

#[cfg(port_name = "scan_get_scan_id")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_get_scan_id() -> u8 {
    trace_entry!(scan_get_scan_id);
    let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
    unsafe { osi_mutex(0x54, lock) };
    let id = unsafe { *scan_base().add(0x114) };
    unsafe { osi_mutex(0x58, ptr::read(&raw const g_wifi_global_lock)) };
    let scan = unsafe { scan_base() };
    unsafe {
        wifi_log(
            1,
            8,
            5,
            c"get_scan_id=%d".as_ptr().cast(),
            ptr::read_unaligned(scan.add(0x114).cast::<u32>()),
        )
    };
    id
}

#[cfg(port_name = "scan_get_type")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_get_type() -> u32 {
    trace_entry!(scan_get_type);
    unsafe { ptr::read_unaligned(scan_base().cast::<u32>()) }
}

#[cfg(port_name = "scan_inter_channel_timeout_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_inter_channel_timeout_process(argument: u32) {
    trace_entry!(scan_inter_channel_timeout_process);
    let mut scan = unsafe { scan_base() };
    unsafe {
        wifi_log(
            1,
            8,
            5,
            c"inter_channel_timeout: arg=%p, ss_state=0x%x"
                .as_ptr()
                .cast(),
            argument,
            u32::from(*scan.add(0x46)),
        )
    };
    scan = unsafe { scan_base() };
    let state = unsafe { *scan.add(0x46) };
    if state & 1 == 0 {
        return;
    }
    if state & (2 | 8) != 0 {
        unsafe { wifi_log(1, 8, 5, c"channel used".as_ptr().cast()) };
        let arm: unsafe extern "C" fn(*mut c_void, u32, c_int) =
            unsafe { mem::transmute(osi_function(0xe0)) };
        unsafe { arm(scan_base().add(4).cast(), 0, 0) };
        return;
    }
    if unsafe { ptr::read_unaligned(scan.cast::<u32>()) } & 0x200 != 0 {
        let arm: unsafe extern "C" fn(*mut c_void, u32, c_int) =
            unsafe { mem::transmute(osi_function(0xe0)) };
        let delay = unsafe { ptr::read_unaligned(scan.add(0x2c).cast::<u32>()) };
        unsafe { arm(scan.add(4).cast(), delay, 0) };
    }
    unsafe { scan_next_channel() };
}

#[cfg(port_name = "wifi_ant_to_ant_type")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_ant_to_ant_type(antenna: c_int) -> c_int {
    trace_entry!(wifi_ant_to_ant_type);
    match antenna {
        0 => 0,
        1 => 1,
        _ => 2,
    }
}

#[cfg(port_name = "ftm_burst_dur_to_usec")]
#[unsafe(no_mangle)]
pub extern "C" fn ftm_burst_dur_to_usec(duration: u8) -> u32 {
    trace_entry!(ftm_burst_dur_to_usec);
    if (2..=11).contains(&duration) {
        125u32 << (duration - 1)
    } else {
        0
    }
}

#[cfg(port_name = "is_non_esp_oui")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn is_non_esp_oui(element: *const u8) -> c_int {
    trace_entry!(is_non_esp_oui);
    if unsafe { ptr::read(element.add(1)) } <= 3 {
        return 0;
    }
    let oui = u32::from(unsafe { ptr::read(element.add(2)) })
        | (u32::from(unsafe { ptr::read(element.add(3)) }) << 8)
        | (u32::from(unsafe { ptr::read(element.add(4)) }) << 16);
    i32::from(oui != 0x34fe18)
}

#[cfg(port_name = "is_esp_manufacturer_oui")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn is_esp_manufacturer_oui(element: *const u8) -> c_int {
    trace_entry!(is_esp_manufacturer_oui);
    if unsafe { ptr::read(element.add(1)) } <= 3 {
        return 0;
    }
    let value = u32::from(unsafe { ptr::read(element.add(2)) })
        | (u32::from(unsafe { ptr::read(element.add(3)) }) << 8)
        | (u32::from(unsafe { ptr::read(element.add(4)) }) << 16)
        | (u32::from(unsafe { ptr::read(element.add(5)) }) << 24);
    i32::from(value == 0xdd34fe18)
}

#[cfg(port_name = "ieee80211_parse_action")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_parse_action(
    node: *const u8,
    frame: *const u8,
    body: *const u8,
    end: *const u8,
) -> c_int {
    trace_entry!(ieee80211_parse_action);
    let len = (end as usize).wrapping_sub(body as usize) as u32;
    if len <= 1 {
        return -1;
    }

    let category = unsafe { ptr::read(body) };
    if category == 127 || category == 4 {
        return 0;
    }

    if !node.is_null() && unsafe { memcmp(frame.add(0x0a).cast(), node.add(0x04).cast(), 6) } != 0 {
        return -1;
    }

    let action = unsafe { ptr::read(body.add(1)) };
    match category {
        3 => match action {
            0 | 1 => i32::from(len < 9).wrapping_neg(),
            2 => i32::from(len < 6).wrapping_neg(),
            _ => 0,
        },
        7 => i32::from(action <= 1 && len == 2).wrapping_neg(),
        8 => i32::from(action <= 1 && len < 4).wrapping_neg(),
        _ => 0,
    }
}

#[inline(always)]
unsafe fn nvs_cfg_item(index: u8) -> *mut u8 {
    let table = unsafe { ptr::read(&raw const g_wifi_nvs_cfg) };
    unsafe { table.add(usize::from(index) * 52) }
}

#[inline(always)]
unsafe fn load_u16(base: *const u8, offset: usize) -> u16 {
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn load_u32(base: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn nvs_item_dest(item: *const u8) -> *mut u8 {
    unsafe { load_u32(item, 0x30) as usize as *mut u8 }
}

#[inline(always)]
unsafe fn menu_nvs_enabled() -> bool {
    let base = &raw const g_wifi_menuconfig;
    unsafe { load_u32(base, 36) != 0 }
}

#[cfg(port_name = "wifi_nvs_get")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_get() -> *mut u8 {
    trace_entry!(wifi_nvs_get);
    unsafe { nvs_base() }
}

#[cfg(port_name = "wifi_nvs_validate_ap_num")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_validate_ap_num() -> c_int {
    trace_entry!(wifi_nvs_validate_ap_num);
    let value = unsafe { nvs_ptr(158) };
    if unsafe { ptr::read(value) } > 5 {
        unsafe { ptr::write(value, 5) };
    }
    0
}

#[cfg(port_name = "wifi_nvs_validate_lr_info")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_validate_lr_info() -> c_int {
    trace_entry!(wifi_nvs_validate_lr_info);
    if unsafe { nvs_u8(1) } == 1 && unsafe { nvs_u8(1341) } == 0 && unsafe { nvs_u8(1185) } == 0 {
        unsafe {
            ptr::write(nvs_ptr(1185), 1);
            ptr::write(nvs_ptr(1341), 1);
            ptr::write(nvs_ptr(1), 0);
        }
    }
    0
}

#[cfg(port_name = "wifi_nvs_validate_sta_listen_interval")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_validate_sta_listen_interval() -> c_int {
    trace_entry!(wifi_nvs_validate_sta_listen_interval);
    let value = unsafe { nvs_ptr(154).cast::<u16>() };
    if unsafe { ptr::read_unaligned(value) } == 0 {
        unsafe { ptr::write_unaligned(value, 3) };
    }
    0
}

#[cfg(port_name = "ieee80211_adjust_2nd_chan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_adjust_2nd_chan() -> c_int {
    trace_entry!(ieee80211_adjust_2nd_chan);
    let mode = unsafe { chm_get_snd_chan_mode_external(nvs_u8(1011)) };
    let secondary = unsafe { nvs_u8(1020) };
    if secondary == 1 && mode & 1 == 0 {
        unsafe { ptr::write(nvs_ptr(1020), 2) };
    } else if secondary == 2 && mode & 2 == 0 {
        unsafe { ptr::write(nvs_ptr(1020), 1) };
    }
    let persist = u32::from(unsafe { ic_u8(0x215) } == 0);
    unsafe { wifi_nvs_set_external(33, usize::from(nvs_u8(1020)) as *mut c_void, persist) }
}

#[cfg(port_name = "wifi_nvs_commit")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_commit() -> c_int {
    trace_entry!(wifi_nvs_commit);
    if !unsafe { menu_nvs_enabled() } || unsafe { ic_u8(0x215) } != 0 {
        return 0;
    }
    let nvs = unsafe { nvs_base() };
    if nvs.is_null() {
        return -1;
    }
    let handle = unsafe { load_u32(nvs, 1040) };
    if handle == 0 {
        return -1;
    }
    let commit: unsafe extern "C" fn(u32) -> c_int = unsafe { mem::transmute(osi_function(0x12c)) };
    unsafe { commit(handle) }
}

#[cfg(port_name = "wifi_nvs_deinit")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_deinit() {
    trace_entry!(wifi_nvs_deinit);
    let cfg = unsafe { ptr::read(&raw const g_wifi_nvs_cfg) };
    if !cfg.is_null() {
        if unsafe { menu_nvs_enabled() } {
            let handle = unsafe { load_u32(nvs_base(), 1040) };
            if handle != 0 {
                let close: unsafe extern "C" fn(u32) =
                    unsafe { mem::transmute(osi_function(0x128)) };
                unsafe {
                    close(handle);
                    ptr::write_unaligned(nvs_ptr(1040).cast::<u32>(), 0);
                }
            }
        }
        unsafe { osi_free(cfg.cast()) };
    }
    unsafe { ptr::write(&raw mut g_wifi_nvs_cfg, ptr::null_mut()) };
}

#[cfg(port_name = "wifi_nvs_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_init() -> c_int {
    trace_entry!(wifi_nvs_init);
    let mut result = unsafe { wifi_nvs_cfg_init() };
    if result == 0 && unsafe { menu_nvs_enabled() } {
        let open: unsafe extern "C" fn(*const u8, u32, *mut u32) -> c_int =
            unsafe { mem::transmute(osi_function(0x124)) };
        result = unsafe { open(c"nvs.net80211".as_ptr().cast(), 1, nvs_ptr(1040).cast()) };
        if result != 0 {
            unsafe {
                wifi_log(
                    1,
                    258,
                    2,
                    c"wifi osi_nvs_open fail ret=%d\n".as_ptr().cast(),
                    result,
                )
            };
        }
    }
    if result == 0 {
        result = unsafe { wifi_nvs_load(0) };
        if result == 0 {
            return 0;
        }
    }
    unsafe {
        wifi_log(1, 1, 1, c"init nvs: failed, ret=%x".as_ptr().cast(), result);
        wifi_nvs_deinit_external();
    }
    result
}

#[cfg(port_name = "wifi_set_default_ssid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_set_default_ssid() {
    trace_entry!(wifi_set_default_ssid);
    let ssid = unsafe { nvs_ptr(872) };
    unsafe { memset(ssid.cast(), 0, 36) };
    unsafe {
        sprintf(
            ssid.add(4),
            c"ESP_%02X%02X%02X".as_ptr().cast(),
            u32::from(ic_u8(0x20b)),
            u32::from(ic_u8(0x20c)),
            u32::from(ic_u8(0x20d)),
        )
    };
    unsafe { ptr::write_unaligned(nvs_ptr(872).cast::<u32>(), 10) };
}

#[cfg(port_name = "wifi_nvs_compare_cfg_diff")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_compare_cfg_diff(index: u8, value: *const u8) -> c_int {
    trace_entry!(wifi_nvs_compare_cfg_diff);
    if unsafe { ic_u8(0x215) } != 0 {
        return 0;
    }
    let item = unsafe { nvs_cfg_item(index) };
    let handle = unsafe { load_u32(nvs_base(), 1040) };
    match unsafe { ptr::read(item.add(0x21)) } {
        0 => {
            let mut stored = 0u8;
            let get: unsafe extern "C" fn(u32, *const u8, *mut u8) -> c_int =
                unsafe { mem::transmute(osi_function(280)) };
            let rc = unsafe { get(handle, item, &raw mut stored) };
            let min = unsafe { load_u32(item, 0x24) as i32 };
            let max = unsafe { load_u16(item, 0x28) };
            if rc != 0 || i32::from(stored) < min || u16::from(stored) > max {
                stored = unsafe { load_u32(item, 0x2c) as u8 };
            }
            c_int::from(unsafe { ptr::read(value) } != stored)
        }
        1 => {
            let mut stored = 0i8;
            let get: unsafe extern "C" fn(u32, *const u8, *mut i8) -> c_int =
                unsafe { mem::transmute(osi_function(272)) };
            let rc = unsafe { get(handle, item, &raw mut stored) };
            let min = unsafe { load_u32(item, 0x24) as i32 };
            let max = i32::from(unsafe { load_u16(item, 0x28) });
            if rc != 0 || i32::from(stored) < min || i32::from(stored) > max {
                stored = unsafe { load_u32(item, 0x2c) as u8 as i8 };
            }
            c_int::from(unsafe { ptr::read(value.cast::<i8>()) } != stored)
        }
        2 => {
            let mut stored = 0u16;
            let get: unsafe extern "C" fn(u32, *const u8, *mut u16) -> c_int =
                unsafe { mem::transmute(osi_function(288)) };
            let rc = unsafe { get(handle, item, &raw mut stored) };
            let min = unsafe { load_u32(item, 0x24) as i32 };
            let max = unsafe { load_u16(item, 0x28) };
            if rc != 0 || i32::from(stored) < min || stored > max {
                stored = unsafe { load_u32(item, 0x2c) as u16 };
            }
            c_int::from(unsafe { ptr::read_unaligned(value.cast::<u16>()) } != stored)
        }
        6 | 7 => {
            let mut length = usize::from(unsafe { load_u16(item, 0x22) });
            let stored = unsafe { osi_wifi_zalloc(length) };
            if stored.is_null() {
                return 1;
            }
            let get: unsafe extern "C" fn(u32, *const u8, *mut c_void, *mut usize) -> c_int =
                unsafe { mem::transmute(osi_function(308)) };
            if unsafe { get(handle, item, stored.cast(), &raw mut length) } != 0 {
                unsafe { memcpy(stored.cast(), item.add(0x2c).cast(), length) };
            }
            let different = unsafe { memcmp(stored.cast(), value.cast(), length) != 0 };
            unsafe { osi_free(stored.cast()) };
            c_int::from(different)
        }
        _ => 1,
    }
}

#[cfg(port_name = "wifi_nvs_set")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_set(index: u8, value: usize, mut persist: u8) -> c_int {
    trace_entry!(wifi_nvs_set);
    if index >= 91 {
        unsafe { wifi_log(1, 258, 2, c"wifi_nvs_set: wrong index\n".as_ptr().cast()) };
        return 0x102;
    }
    if !unsafe { menu_nvs_enabled() } {
        persist = 0;
    }
    let item = unsafe { nvs_cfg_item(index) };
    let destination = unsafe { nvs_item_dest(item) };
    let handle = unsafe { load_u32(nvs_base(), 1040) };
    let kind = unsafe { ptr::read(item.add(0x21)) };
    let result = match kind {
        0 => {
            unsafe { ptr::write(destination, value as u8) };
            if persist == 0 {
                return 0;
            }
            let set: unsafe extern "C" fn(u32, *const u8, u8) -> c_int =
                unsafe { mem::transmute(osi_function(276)) };
            unsafe { set(handle, item, ptr::read(destination)) }
        }
        1 => {
            unsafe { ptr::write(destination, value as u8) };
            if persist == 0 {
                return 0;
            }
            let set: unsafe extern "C" fn(u32, *const u8, i8) -> c_int =
                unsafe { mem::transmute(osi_function(268)) };
            unsafe { set(handle, item, ptr::read(destination) as i8) }
        }
        2 => {
            unsafe { ptr::write_unaligned(destination.cast::<u16>(), value as u16) };
            if persist == 0 {
                return 0;
            }
            let set: unsafe extern "C" fn(u32, *const u8, u16) -> c_int =
                unsafe { mem::transmute(osi_function(284)) };
            unsafe { set(handle, item, value as u16) }
        }
        6 | 7 => {
            if value == 0 {
                unsafe { wifi_log(1, 258, 2, c"wifi_nvs_set: wrong value\n".as_ptr().cast()) };
                return 0x102;
            }
            let length = usize::from(unsafe { load_u16(item, 0x22) });
            if kind == 6 {
                unsafe {
                    strncpy(destination, value as *const u8, length);
                    ptr::write(destination.add(length.wrapping_sub(1)), 0);
                }
            } else {
                unsafe { memcpy(destination.cast(), value as *const c_void, length) };
            }
            if persist == 0 {
                return 0;
            }
            let set: unsafe extern "C" fn(u32, *const u8, *mut c_void, usize) -> c_int =
                unsafe { mem::transmute(osi_function(304)) };
            unsafe { set(handle, item, destination.cast(), length) }
        }
        _ => {
            unsafe {
                wifi_log(
                    1,
                    258,
                    2,
                    c"wifi_nvs_set: unknow type=%d index=%d\n".as_ptr().cast(),
                    u32::from(kind),
                    u32::from(ptr::read(item.add(0x20))),
                )
            };
            return 0x3008;
        }
    };
    if result != 0 {
        unsafe {
            wifi_log(
                1,
                258,
                2,
                c"wifi_nvs_set fail, index=%d ret=%d\n".as_ptr().cast(),
                u32::from(index),
                result,
            )
        };
    }
    result
}

#[inline(always)]
unsafe fn hostap_list(kind: u32) -> *mut u8 {
    match kind {
        0 => &raw mut g_deauth_mac_list,
        1 => &raw mut g_sa_query_mac_list,
        2 => &raw mut g_auth_mac_list,
        _ => &raw mut g_assoc_mac_list,
    }
}

#[cfg(port_name = "hostap_query_mac_in_list")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hostap_query_mac_in_list(mac: *const u8, kind: u32) -> c_int {
    trace_entry!(hostap_query_mac_in_list);
    if mac.is_null() {
        unsafe { wifi_log(1, 2, 1, c"arg is NULL".as_ptr().cast()) };
        return 0;
    }
    let lock = unsafe { ptr::read(&raw const mac_list_lock) };
    if lock.is_null() || kind > 3 {
        return 0;
    }
    let list = unsafe { hostap_list(kind) };
    unsafe { osi_mutex(0x54, lock) };
    let mut entry = unsafe { ptr::read_unaligned(list.cast::<*mut u8>()) };
    let mut found = 0;
    while !entry.is_null() {
        if unsafe { memcmp(entry.add(4).cast(), mac.cast(), 6) } == 0 {
            found = 1;
            break;
        }
        entry = unsafe { ptr::read_unaligned(entry.cast::<*mut u8>()) };
    }
    unsafe { osi_mutex(0x58, ptr::read(&raw const mac_list_lock)) };
    found
}

#[cfg(port_name = "hostap_add_in_mac_list")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hostap_add_in_mac_list(mac: *const u8, kind: u32) -> c_int {
    trace_entry!(hostap_add_in_mac_list);
    if mac.is_null() {
        unsafe { wifi_log(1, 2, 1, c"addr is NULL".as_ptr().cast()) };
        return 0x102;
    }
    if kind == 0
        && unsafe { ptr::read_unaligned((&raw const g_deauth_mac_list).add(8).cast::<i32>()) } >= 32
    {
        return 0x101;
    }
    if unsafe { hostap_query_mac_in_list_external(mac, kind) } != 0 {
        unsafe {
            wifi_log(
                1,
                2,
                4,
                c"addr already exists in list %d".as_ptr().cast(),
                kind,
            )
        };
        return -1;
    }
    if unsafe { ptr::read(&raw const mac_list_lock) }.is_null() {
        return -1;
    }
    let entry = unsafe { osi_wifi_zalloc(12) };
    if entry.is_null() {
        unsafe { wifi_log(1, 2, 1, c"malloc  fail".as_ptr().cast()) };
        return 0x101;
    }
    unsafe { memcpy(entry.add(4).cast(), mac.cast(), 6) };
    if kind > 3 {
        return 0x102;
    }
    let list = unsafe { hostap_list(kind) };
    unsafe { osi_mutex(0x54, ptr::read(&raw const mac_list_lock)) };
    let tail = unsafe { ptr::read_unaligned(list.add(4).cast::<*mut *mut u8>()) };
    unsafe {
        ptr::write_unaligned(entry.cast::<*mut u8>(), ptr::null_mut());
        ptr::write(tail, entry);
        ptr::write_unaligned(list.add(4).cast::<*mut *mut u8>(), entry.cast());
        let count = ptr::read_unaligned(list.add(8).cast::<u32>());
        ptr::write_unaligned(list.add(8).cast::<u32>(), count.wrapping_add(1));
        osi_mutex(0x58, ptr::read(&raw const mac_list_lock));
    }
    0
}

#[cfg(port_name = "hostap_del_mac_info_from_list")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hostap_del_mac_info_from_list(mac: *const u8, kind: u32) -> c_int {
    trace_entry!(hostap_del_mac_info_from_list);
    if mac.is_null() {
        unsafe { wifi_log(1, 2, 1, c"arg is NULL".as_ptr().cast()) };
        return 0x102;
    }
    let lock = unsafe { ptr::read(&raw const mac_list_lock) };
    if lock.is_null() {
        return -1;
    }
    if kind > 3 {
        return 0x102;
    }
    let list = unsafe { hostap_list(kind) };
    unsafe { osi_mutex(0x54, lock) };
    let count = unsafe { ptr::read_unaligned(list.add(8).cast::<u32>()) };
    let first = unsafe { ptr::read_unaligned(list.cast::<*mut u8>()) };
    let mut entry = first;
    let mut skipped = 0u8;
    while !entry.is_null() {
        if unsafe { memcmp(entry.add(4).cast(), mac.cast(), 6) } != 0 {
            skipped = skipped.wrapping_add(1);
            entry = unsafe { ptr::read_unaligned(entry.cast::<*mut u8>()) };
            continue;
        }
        let next = unsafe { ptr::read_unaligned(entry.cast::<*mut u8>()) };
        if entry == first {
            unsafe { ptr::write_unaligned(list.cast::<*mut u8>(), next) };
            if next.is_null() {
                unsafe { ptr::write_unaligned(list.add(4).cast::<*mut *mut u8>(), list.cast()) };
            }
        } else {
            let mut previous = first;
            while unsafe { ptr::read_unaligned(previous.cast::<*mut u8>()) } != entry {
                previous = unsafe { ptr::read_unaligned(previous.cast::<*mut u8>()) };
            }
            unsafe { ptr::write_unaligned(previous.cast::<*mut u8>(), next) };
            if next.is_null() {
                unsafe {
                    ptr::write_unaligned(list.add(4).cast::<*mut *mut u8>(), previous.cast())
                };
            }
        }
        unsafe {
            ptr::write_unaligned(list.add(8).cast::<u32>(), count.wrapping_sub(1));
            free_mac_info(entry);
        }
        break;
    }
    unsafe { osi_mutex(0x58, ptr::read(&raw const mac_list_lock)) };
    if skipped == count as u8 {
        unsafe {
            wifi_log(
                1,
                2,
                4,
                c"addr is not exist in list %d".as_ptr().cast(),
                kind,
            )
        };
        return 0x105;
    }
    0
}

#[cfg(port_name = "wifi_ap_reg_rxcb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_ap_reg_rxcb(callback: *mut c_void) {
    trace_entry!(wifi_ap_reg_rxcb);
    unsafe { ptr::write(&raw mut ap_rxcb, callback) };
}

#[cfg(port_name = "ieee80211_free_beacon_eb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_free_beacon_eb() {
    trace_entry!(ieee80211_free_beacon_eb);
    if unsafe { ptr::read_volatile(&raw const g_beacon_eb_allocated) } == 0 {
        return;
    }
    for index in 0..2 {
        let packet =
            unsafe { ptr::read_volatile((&raw const g_beacon_eb).cast::<*mut u8>().add(index)) };
        if packet.is_null() {
            continue;
        }
        let flags = unsafe {
            let address = ptr::read_unaligned(packet.add(44).cast::<u32>()) as usize as *mut u32;
            ptr::read_volatile(address)
        };
        if flags & 0x0080_0000 != 0 {
            let address =
                unsafe { ptr::read_unaligned(packet.add(44).cast::<u32>()) as usize as *mut u32 };
            unsafe { ptr::write_volatile(address, flags & !0x0080_0000) };
        } else {
            unsafe { ic_ebuf_recycle_tx(packet) };
        }
        unsafe {
            ptr::write_volatile(
                (&raw mut g_beacon_eb).cast::<*mut u8>().add(index),
                ptr::null_mut(),
            )
        };
    }
    unsafe { ptr::write_volatile(&raw mut g_beacon_eb_allocated, 0) };
}

#[cfg(port_name = "ap_sa_query_timeout_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ap_sa_query_timeout_process(node: *mut u8) {
    trace_entry!(ap_sa_query_timeout_process);
    if unsafe { cnx_node_is_existing(node) } == 0 {
        unsafe {
            wifi_log(
                1,
                0x10004,
                2,
                c"BSS already removed, simply leave...".as_ptr().cast(),
            )
        };
        return;
    }
    unsafe {
        osi_timer(0xe4, node.add(0x304).cast());
        osi_timer(0xe8, node.add(0x304).cast());
        wifi_log(
            1,
            64,
            3,
            c"STA not responded to %d SA Query attempts, Reset connection sending disassoc"
                .as_ptr()
                .cast(),
            ptr::read_unaligned(node.add(0x300).cast::<u32>()),
        );
        ptr::write_unaligned(node.add(0x300).cast::<u32>(), 0);
        ptr::write(node.add(0x2fc), 0);
    }
    let result = unsafe { ieee80211_send_mgmt(node, 160, 2) };
    unsafe {
        ptr::write_unaligned(node.add(0x3b0).cast::<u16>(), 209);
        pwrsave_flushq_external(node, 0);
    }
    if result != 0 {
        let mut mac = [0u8; 6];
        unsafe {
            memcpy(mac.as_mut_ptr().cast(), node.add(4).cast(), 6);
            cnx_node_leave(node);
        }
        if unsafe { hostap_query_mac_in_list_external(mac.as_ptr(), 1) } != 0 {
            unsafe {
                create_new_bss_for_sa_query_failed_sta(mac.as_ptr());
                let _ = hostap_del_mac_info_from_list_external(mac.as_ptr(), 1);
            }
        }
    }
}

#[cfg(port_name = "hostap_handle_timer_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hostap_handle_timer_process(node: *mut u8) {
    trace_entry!(hostap_handle_timer_process);
    let ap = unsafe { ic_pointer(0x14).cast::<u8>() };
    if node.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_hostap.c".as_ptr(),
                705u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    if unsafe { cnx_node_is_existing(node) } == 0 {
        unsafe {
            wifi_log(
                1,
                0x10004,
                2,
                c"inactive timer, bss(%p) is removed".as_ptr().cast(),
                node,
            )
        };
        return;
    }
    if unsafe { ptr::read(node.add(0x2fd)) } != 0 {
        unsafe { pwrsave_flushq_external(node, 0) };
        return;
    }
    let now = unsafe { ptr::read_volatile(0x6003_5000usize as *const u32) };
    let last = unsafe { ptr::read_unaligned(node.add(0x150).cast::<u32>()) };
    let elapsed = now.wrapping_sub(last);
    let elapsed_ms = elapsed / 1000;
    let mut timeout = u32::from(unsafe { ptr::read_unaligned(ap.add(0x226).cast::<u16>()) });
    let flags = unsafe { ptr::read_unaligned(node.add(0x0c).cast::<u32>()) };
    if flags & 1 != 0 {
        let interval = u32::from(unsafe { ptr::read_unaligned(node.add(0x332).cast::<u16>()) });
        if interval != 0 && unsafe { ptr::read(ap.add(0x228)) } != 0 {
            timeout = interval.wrapping_shl(10) / 1000;
        }
    }
    if unsafe { ic_u32(0x74) } != 0 {
        let query: unsafe extern "C" fn() -> u32 = unsafe {
            mem::transmute(ptr::read_unaligned(
                (&raw const esp_mesh_quick_funcs)
                    .add(40)
                    .cast::<*const ()>(),
            ))
        };
        timeout = unsafe { query() };
    }
    if elapsed_ms >= timeout.wrapping_mul(1000) {
        unsafe {
            wifi_log(
                1,
                0x10004,
                2,
                c"inactive timer: now=%x last_rx_time=%x diff=%x, aid[%d]%02x:%02x:%02x:%02x:%02x:%02x leave".as_ptr().cast(),
                now,
                last,
                elapsed_ms,
                u32::from(ptr::read_unaligned(node.add(0x26).cast::<u16>()) & 0x3fff),
                u32::from(ptr::read(node.add(4))), u32::from(ptr::read(node.add(5))),
                u32::from(ptr::read(node.add(6))), u32::from(ptr::read(node.add(7))),
                u32::from(ptr::read(node.add(8))), u32::from(ptr::read(node.add(9))),
            );
            pwrsave_flushq_external(node, 1);
        }
        let disassoc = unsafe { ieee80211_send_mgmt(node, 160, 4) };
        let deauth = unsafe { ieee80211_send_mgmt(node, 192, 2) };
        unsafe { ptr::write_unaligned(node.add(0x3b0).cast::<u16>(), 4) };
        if disassoc != 0 && deauth != 0 {
            unsafe { cnx_node_leave(node) };
        }
        unsafe { pwrsave_flushq_external(node, 0) };
        return;
    }
    if unsafe { ic_u32(0x74) } != 0 {
        unsafe { pwrsave_flushq_external(node, 0x4e_2000) };
        return;
    }
    if flags & 1 == 0 && elapsed >= 15_000_000 {
        unsafe { pwrsave_flushq_external(node, 1) };
        let deauth = unsafe { ieee80211_send_mgmt(node, 192, 2) };
        unsafe { ptr::write_unaligned(node.add(0x3b0).cast::<u16>(), 2) };
        if deauth != 0 {
            unsafe { cnx_node_leave(node) };
        }
        unsafe { pwrsave_flushq_external(node, 0) };
        return;
    }
    unsafe { pwrsave_flushq_external(node, 0x0f_a000) };
}

#[inline(always)]
unsafe fn beacon_pointer(base: *const u8, offset: usize) -> *mut u8 {
    unsafe { ptr::read_unaligned(base.add(offset).cast::<u32>()) as usize as *mut u8 }
}

#[inline(always)]
unsafe fn beacon_desc(packet: *const u8) -> *mut u8 {
    unsafe { beacon_pointer(packet, 44) }
}

#[cfg(port_name = "ieee80211_hostap_send_beacon_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_hostap_send_beacon_process() {
    trace_entry!(ieee80211_hostap_send_beacon_process);
    let mut scratch = mem::MaybeUninit::<[u8; 56]>::uninit();
    let scratch = scratch.as_mut_ptr().cast::<u8>();
    let enabled = unsafe { ic_interface_enabled(1) };
    let mut rebuilt = 0;
    if enabled == 0 {
        unsafe {
            wifi_log(
                1,
                0x20000,
                2,
                c"softap interface disabled. stop beacon tx".as_ptr().cast(),
            )
        };
        return;
    }
    if unsafe { ic_u32(116) } != 0 {
        if unsafe { ptr::read_volatile(&raw const g_mesh_init_ps_type) } == 0 {
            let query: unsafe extern "C" fn() -> u32 = unsafe {
                mem::transmute(ptr::read_unaligned(
                    (&raw const esp_mesh_quick_funcs)
                        .add(16)
                        .cast::<*const ()>(),
                ))
            };
            if unsafe { query() } == 1 {
                return;
            }
        } else if unsafe { ieee80211_sta_is_connected_external() } != 0 {
            unsafe {
                ptr::write_unaligned(scratch.cast::<u32>(), 0x100);
                ptr::write_unaligned(scratch.add(4).cast::<u16>(), 0);
                ptr::write(scratch.add(2), esp_mesh_get_running_active_duty_cycle());
                ptr::write_unaligned(scratch.add(4).cast::<u16>(), nvs_u16_at(1016));
                wifi_mesh_event_post(65, scratch.cast(), 6);
            }
        }
    }
    if unsafe { ic_u8(532) } == 1 || (unsafe { ic_u8(487) } == 1 && unsafe { ic_u8(488) } != 0) {
        let ap = unsafe { ic_pointer(20).cast::<u8>() };
        if ap.is_null() {
            return;
        }
        let slot = (u32::from(unsafe { ptr::read_volatile(&raw const g_beacon_idx) }) + 1) & 1;
        let bss = unsafe { beacon_pointer(ap, 236) };
        unsafe {
            ptr::write_volatile(&raw mut g_beacon_idx, slot as u8);
            ic_write_u8(532, 0);
        }
        let allocated = unsafe { ieee80211_beacon_alloc(bss.cast(), scratch.cast()) };
        let current = unsafe { ptr::read_volatile(&raw const g_beacon_idx) };
        unsafe {
            ptr::write_volatile(
                (&raw mut g_beacon_eb).cast::<*mut u8>().add(slot as usize),
                allocated,
            )
        };
        let packet = unsafe {
            ptr::read_volatile(
                (&raw const g_beacon_eb)
                    .cast::<*mut u8>()
                    .add(usize::from(current)),
            )
        };
        if packet.is_null() {
            unsafe { wifi_log(1, 0x20040, 2, c"bcn a f\n".as_ptr().cast()) };
            unsafe { beacon_rearm() };
            return;
        }
        let data = unsafe { beacon_pointer(beacon_pointer(packet, 4), 4) };
        let header =
            if unsafe { ptr::read_unaligned(beacon_desc(packet).cast::<u32>()) } & 0x0004_0000 != 0
            {
                32
            } else {
                24
            };
        let offset = (unsafe { ptr::read_unaligned(scratch.add(12).cast::<u32>()) })
            .wrapping_sub(data as usize as u32)
            .wrapping_sub(header);
        unsafe { ptr::write_volatile(&raw mut tim_offset, offset as u8) };
        rebuilt = enabled;
    }
    let index = unsafe { ptr::read_volatile(&raw const g_beacon_idx) };
    let packet = unsafe {
        ptr::read_volatile(
            (&raw const g_beacon_eb)
                .cast::<*mut u8>()
                .add(usize::from(index)),
        )
    };
    if packet.is_null() {
        unsafe { wifi_log(1, 0x20040, 2, c"bcn a f\n".as_ptr().cast()) };
        unsafe { beacon_rearm() };
        return;
    }
    let desc = unsafe { beacon_desc(packet) };
    let flags = unsafe { ptr::read_unaligned(desc.cast::<u32>()) };
    if flags & 0x0080_0000 != 0 {
        unsafe {
            wifi_log(
                1,
                0x20040,
                2,
                c"The previous beacon was not Tx done".as_ptr().cast(),
            );
            beacon_rearm();
        }
        return;
    }
    let mut frame = unsafe { beacon_pointer(beacon_pointer(packet, 4), 4) };
    let ap = unsafe { ic_pointer(20).cast::<u8>() };
    let bss = unsafe { beacon_pointer(ap, 236) };
    if flags & 0x0004_0000 != 0 {
        frame = unsafe { frame.add(8) };
    }
    let home = unsafe { chm_get_home_channel_beacon() };
    let offset = usize::from(unsafe { ptr::read_volatile(&raw const tim_offset) });
    let body = unsafe { frame.add(24) };
    let tim = unsafe { body.add(offset) };
    let sequence = unsafe { ptr::read_unaligned(bss.add(206).cast::<u16>()) };
    unsafe { ptr::write_unaligned(frame.add(22).cast::<u16>(), sequence.wrapping_shl(4)) };
    if unsafe { ic_u32(116) } == 0 || rebuilt == 0 {
        unsafe { ptr::write_unaligned(bss.add(206).cast::<u16>(), sequence.wrapping_add(1)) };
    }
    if unsafe { ic_u8(536) } == 1 {
        unsafe { ic_write_u8(538, (!ic_u8(538)) & 1) };
    }
    let tsf = unsafe { hal_get_tsf_time(1) };
    let interval = u32::from(unsafe { nvs_u16_at(1016) });
    let period = unsafe { nvs_u8(1339) };
    let quotient = unsafe { __divdi3(tsf, i64::from((interval / 100).wrapping_mul(102_400))) };
    let remainder = unsafe { __moddi3(quotient, i64::from(period)) };
    let dtim_count = period.wrapping_sub(1).wrapping_sub(remainder as u8);
    unsafe {
        ptr::write(tim.add(2), dtim_count);
        let bitmap = ic_u8(430);
        ptr::write(tim.add(4), bitmap);
        memcpy(tim.add(5).cast(), (&raw const g_ic).cast::<u8>().add(431).cast(), 3);
        let mut send_mc = bitmap & 1;
        if dtim_count != 0 {
            ptr::write(tim.add(4), bitmap & 0xfe);
            send_mc = 0;
        }
        ptr::write_volatile(&raw mut g_beacon_dtim_send_mc, send_mc);
    }
    let channel = unsafe { ptr::read(home) };
    let band = unsafe { chm_get_band_external(channel) };
    if band.wrapping_sub(1) <= 1 && offset >= 3 {
        let ds = unsafe { body.add(offset - 3) };
        if unsafe { ptr::read(ds) } == 3 && unsafe { ptr::read(ds.add(1)) } == 1 {
            unsafe { ptr::write(ds.add(2), channel) };
        }
    }
    let stamp = unsafe { ptr::read_volatile(0x6003_5000usize as *const u32) };
    unsafe {
        ptr::write_unaligned(desc.add(24).cast::<u32>(), stamp);
        ptr::write_unaligned(frame.add(24).cast::<u32>(), stamp);
        ptr::write_unaligned(frame.add(28).cast::<u32>(), 0);
    }
    if unsafe { chm_is_at_home_channel_external() } == 0 {
        unsafe { beacon_rearm() };
        return;
    }
    unsafe {
        let current = ptr::read_volatile(&raw const beacon_send_start_flag);
        ptr::write_volatile(&raw mut beacon_send_start_flag, current | 1);
        ptr::write_unaligned(desc.cast::<u32>(), flags | 0x0080_0000);
        wifi_gpio_debug(13, 2);
    }
    if unsafe { ic_tx_pkt(packet) } == 1 {
        let current = unsafe { ptr::read_unaligned(desc.cast::<u32>()) };
        unsafe {
            ptr::write_unaligned(desc.cast::<u32>(), current & !0x0080_0000);
            wifi_log(
                1,
                1024,
                2,
                c"(error)ic_tx_pkt beacon, failed".as_ptr().cast(),
            );
            beacon_rearm();
        }
        return;
    }
    if unsafe { ic_u8(487) } == 1 {
        let remaining = unsafe { ic_u8(488) };
        if remaining != 0 {
            let remaining = remaining.wrapping_sub(1);
            unsafe { ic_write_u8(488, remaining) };
            if remaining == 0 {
                unsafe { ic_write_u8(532, 1) };
            }
        }
    }
}

#[inline(always)]
unsafe fn nvs_u16_at(offset: usize) -> u16 {
    unsafe { ptr::read_unaligned(nvs_ptr(offset).cast::<u16>()) }
}

#[inline(never)]
unsafe fn beacon_rearm() {
    unsafe {
        osi_timer(0xe4, (&raw mut beacon_timer).cast());
        let next = ic_get_next_tbtt();
        ptr::write_volatile(&raw mut BcnIntvl, next);
        let arm: unsafe extern "C" fn(*mut c_void, u32, c_int) = mem::transmute(osi_function(0xe0));
        arm((&raw mut beacon_timer).cast(), next, 0);
    }
}

#[inline(always)]
unsafe fn ps_read(base: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_volatile(base.add(offset).cast::<u32>()) }
}

#[inline(always)]
unsafe fn ps_write(base: *mut u8, offset: usize, value: u32) {
    unsafe { ptr::write_volatile(base.add(offset).cast::<u32>(), value) };
}

#[inline(always)]
unsafe fn ps_pointer(base: *const u8, offset: usize) -> *mut u8 {
    unsafe { ps_read(base, offset) as usize as *mut u8 }
}

#[cfg(port_name = "ieee80211_gpsq_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_gpsq_init(queue: *mut u8) {
    trace_entry!(ieee80211_gpsq_init);
    unsafe { memset(queue.cast(), 0, 20) };
    let menu = &raw const g_wifi_menuconfig;
    let mut count = if unsafe { ptr::read_unaligned(menu.add(8).cast::<u32>()) } != 0 {
        unsafe { ptr::read_unaligned(menu.add(16).cast::<u32>()) }
    } else {
        unsafe { ptr::read_unaligned(menu.add(12).cast::<u32>()) }
    };
    count = (count >> 1) | (count & 0x8000_0000);
    unsafe {
        ptr::write_unaligned(queue.add(4).cast::<u32>(), count);
        wifi_log(
            1,
            16,
            3,
            c"Total power save buffer number: %u".as_ptr().cast(),
            count,
        );
    }
}

#[cfg(port_name = "ieee80211_is_bufferable_mmpdu")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_is_bufferable_mmpdu(packet: *const u8) -> c_int {
    trace_entry!(ieee80211_is_bufferable_mmpdu);
    let txdesc = unsafe { ps_pointer(packet, 0x2c) };
    let flags = unsafe { ps_read(txdesc, 0) };
    let desc = unsafe { ps_pointer(packet, 4) };
    let mut frame = unsafe { ps_pointer(desc, 4) };
    if flags & 0x40000 != 0 {
        frame = unsafe { frame.add(8) };
    }
    let fc = u32::from(unsafe { ptr::read(frame) });
    if fc & 0x0c != 0 {
        return 0;
    }
    let subtype = fc & 0xf0;
    if subtype.wrapping_add(0x60) & 0xd0 == 0 {
        return 1;
    }
    if subtype != 0xd0 {
        return 0;
    }
    let action = unsafe { frame.add(24 + usize::from((flags & 1) as u8) * 8) };
    c_int::from(unsafe { ptr::read(action) } != 8 || unsafe { ptr::read(action.add(1)) } != 1)
}

#[cfg(port_name = "ieee80211_psq_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_psq_init(queue: *mut u8) {
    trace_entry!(ieee80211_psq_init);
    unsafe {
        memset(queue.cast(), 0, 40);
        ps_write(queue, 8, 10);
    }
}

#[cfg(port_name = "ieee80211_psq_is_buff_pkt")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_psq_is_buff_pkt() -> c_int {
    trace_entry!(ieee80211_psq_is_buff_pkt);
    let state = unsafe { ic_pointer(0x14).cast::<u8>() };
    let count = unsafe { ps_read(state, 0x124) as i32 };
    let limit = unsafe { ps_read(state, 0x120) as i32 };
    if count < limit {
        return 1;
    }
    let current = unsafe { ps_pointer(state, 0xec) };
    let max_bss = unsafe { ieee80211_psq_find_max_bss() };
    if !max_bss.is_null() {
        let max_count = unsafe { ps_read(max_bss, 0x108) as i32 };
        let current_count = unsafe { ps_read(current, 0x108) as i32 };
        if current_count < max_count {
            unsafe { ieee80211_psq_drop_one_pkt(max_bss) };
            return 1;
        }
    }
    unsafe { ieee80211_psq_send_one_pkt(current) };
    1
}

#[cfg(port_name = "ieee80211_set_tim")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_set_tim(node: *mut u8, set: c_int) -> c_int {
    trace_entry!(ieee80211_set_tim);
    let aid = unsafe { ptr::read_volatile(node.add(0x26).cast::<u16>()) };
    let ap = unsafe { ic_pointer(0x14).cast::<u8>() };
    let bss = unsafe { ps_pointer(ap, 0xec) };
    let slot = unsafe { (&raw mut g_ic).cast::<u8>().add(0x1af + usize::from((aid >> 3) & 0x7ff)) };
    let bits = unsafe { ptr::read_volatile(slot) };
    let shift = u32::from(aid & 7);
    let current = c_int::from((bits >> shift) & 1);
    if set == current {
        return 0;
    }
    let mask = 1u8 << shift;
    unsafe { ptr::write_volatile(slot, if set != 0 { bits | mask } else { bits & !mask }) };
    if bss == node {
        let flag = unsafe { (&raw mut g_ic).cast::<u8>().add(0x1ae) };
        let value = unsafe { ptr::read_volatile(flag) };
        unsafe { ptr::write_volatile(flag, if set != 0 { value | 1 } else { value & !1 }) };
    }
    1
}

#[cfg(port_name = "ieee80211_node_pwrsave")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_node_pwrsave(node: *mut u8, enable: c_int) {
    trace_entry!(ieee80211_node_pwrsave);
    let state = unsafe { ic_pointer(0x14).cast::<u8>() };
    let flags = unsafe { ps_read(node, 0x0c) };
    let bss = unsafe { ps_pointer(state, 0xec) };
    let mut count = unsafe { ps_read(state, 0x11c) };
    if enable != 0 {
        unsafe {
            ps_write(node, 0x0c, flags | 0x10);
            count = count.wrapping_add(1);
            ps_write(state, 0x11c, count);
        }
        if count != 0 && count <= i32::MAX as u32 {
            let bss_flags = unsafe { ps_read(bss, 0x0c) };
            unsafe { ps_write(bss, 0x0c, bss_flags | 0x10) };
        }
        return;
    }
    unsafe {
        ps_write(node, 0x0c, flags & !0x10);
        count = count.wrapping_sub(1);
        ps_write(state, 0x11c, count);
    }
    if count == 0 {
        let bss_flags = unsafe { ps_read(bss, 0x0c) };
        unsafe {
            ps_write(bss, 0x0c, bss_flags & !0x10);
            pwrsave_flushq_external(bss, 0);
        }
    }
    unsafe { ieee80211_set_tim_external(node, 0) };
    if unsafe { ps_read(node, 0x108) } != 0 {
        unsafe { pwrsave_flushq_external(node, 0) };
    }
}

#[cfg(port_name = "ieee80211_pwrsave_node_cleanup")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_pwrsave_node_cleanup(node: *mut u8) {
    trace_entry!(ieee80211_pwrsave_node_cleanup);
    let state = unsafe { ic_pointer(0x14).cast::<u8>() };
    let bss = unsafe { ps_pointer(state, 0xec) };
    unsafe { pwrsave_flushq_external(node, 1) };
    if unsafe { ps_read(node, 0x0c) } & 0x10 == 0 {
        return;
    }
    let count = unsafe { ps_read(state, 0x11c) }.wrapping_sub(1);
    unsafe { ps_write(state, 0x11c, count) };
    if count == 0 {
        let flags = unsafe { ps_read(bss, 0x0c) };
        unsafe {
            ps_write(bss, 0x0c, flags & !0x10);
            pwrsave_flushq_external(bss, 0);
        }
    }
}

#[cfg(port_name = "ieee80211_pwrsave_txcb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_pwrsave_txcb(node: *mut u8, tx: *mut u8) {
    trace_entry!(ieee80211_pwrsave_txcb);
    let state = unsafe { ic_pointer(0x14).cast::<u8>() };
    let mut pending = unsafe { ps_read(node, 0x10c) };
    if pending != 0 && pending <= i32::MAX as u32 {
        unsafe {
            ps_write(node, 0x10c, pending.wrapping_sub(1));
            ps_write(state, 0x128, ps_read(state, 0x128).wrapping_sub(1));
        }
        if unsafe { ps_pointer(state, 0xec) } != node {
            let info = unsafe { ps_pointer(tx, 0x2c) };
            if unsafe { ptr::read_volatile(info.add(19)) } == 1 {
                let stamp = unsafe { ptr::read_volatile(0x6003_5000usize as *const u32) };
                unsafe { ps_write(node, 0x150, stamp) };
            }
        }
    }
    let queued = unsafe { ps_read(node, 0x108) };
    pending = unsafe { ps_read(node, 0x10c) };
    if queued.wrapping_add(pending) == 0 {
        unsafe { ieee80211_set_tim_external(node, 0) };
    }
}

#[cfg(port_name = "ieee80211_pwrsave")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_pwrsave(node: *mut u8, packet: *mut u8) -> c_int {
    trace_entry!(ieee80211_pwrsave);
    let state = unsafe { ic_pointer(0x14).cast::<u8>() };
    let queue = unsafe { node.add(0x108) };
    if unsafe { ieee80211_psq_is_buff_pkt_external(queue) } == 0 {
        unsafe {
            ps_write(queue, 0x0c, ps_read(queue, 0x0c).wrapping_add(1));
            ps_write(state, 0x12c, ps_read(state, 0x12c).wrapping_add(1));
            ic_ebuf_recycle_tx(packet);
        }
        return 1;
    }
    let tail = unsafe { ps_pointer(queue, 0x14) };
    if tail.is_null() {
        unsafe { ps_write(queue, 0x10, packet as usize as u32) };
    } else {
        unsafe { ps_write(tail, 0x28, packet as usize as u32) };
    }
    let count = unsafe { ps_read(queue, 0x18) };
    unsafe {
        ps_write(packet, 0x28, 0);
        ps_write(queue, 0x14, packet as usize as u32);
        ps_write(queue, 0x18, count.wrapping_add(1));
        let depth = ps_read(queue, 0).wrapping_add(1);
        ps_write(queue, 0, depth);
        ps_write(state, 0x124, ps_read(state, 0x124).wrapping_add(1));
        if depth == 1 {
            ieee80211_set_tim_external(node, 1);
        }
    }
    0
}

#[cfg(port_name = "pwrsave_flushq")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn pwrsave_flushq(node: *mut u8, mode: u32) {
    trace_entry!(pwrsave_flushq);
    let stats = unsafe { ic_pointer(0x14).cast::<u8>() };
    if node.is_null() {
        return;
    }
    let queue = unsafe { node.add(0x108) };
    if unsafe { ps_read(queue, 0x10) } != 0 {
        loop {
            let packet = unsafe { ps_pointer(queue, 0x10) };
            if packet.is_null() {
                unsafe {
                    ps_write(queue, 0x14, 0);
                    ps_write(queue, 0x18, 0);
                }
                break;
            }
            let meta = unsafe { ps_pointer(packet, 0x2c) };
            let desc = unsafe { ps_pointer(packet, 4) };
            let flags = unsafe { ps_read(meta, 0) };
            let mut frame = unsafe { ps_pointer(desc, 4) };
            if flags & 0x40000 != 0 {
                frame = unsafe { frame.add(8) };
            }
            let next = unsafe { ps_pointer(packet, 0x28) };
            if !next.is_null() {
                unsafe {
                    let value = ptr::read_volatile(frame.add(1));
                    ptr::write_volatile(frame.add(1), value | 0x20);
                }
            }
            if mode == 0 {
                if unsafe { chm_is_at_home_channel_external() } != 0 {
                    unsafe { ic_tx_pkt(packet) };
                } else {
                    let tail_slot = unsafe { ic_pointer(0x1a8).cast::<u8>() };
                    unsafe {
                        ps_write(packet, 0x28, 0);
                        ps_write(tail_slot, 0, packet as usize as u32);
                        ic_write_pointer(0x1a8, packet.add(0x28).cast());
                    }
                }
                unsafe {
                    ps_write(queue, 4, ps_read(queue, 4).wrapping_add(1));
                    ps_write(stats, 0x128, ps_read(stats, 0x128).wrapping_add(1));
                }
            } else {
                if mode != 1 {
                    let now = unsafe { ptr::read_volatile(0x6003_5000usize as *const u32) };
                    let timestamp = unsafe { ps_read(meta, 0x18) };
                    if now.wrapping_sub(timestamp) < mode {
                        return;
                    }
                }
                unsafe {
                    ps_write(queue, 0x0c, ps_read(queue, 0x0c).wrapping_add(1));
                    ps_write(stats, 0x12c, ps_read(stats, 0x12c).wrapping_add(1));
                    ic_ebuf_recycle_tx(packet);
                }
            }
            unsafe {
                ps_write(queue, 0, ps_read(queue, 0).wrapping_sub(1));
                ps_write(stats, 0x124, ps_read(stats, 0x124).wrapping_sub(1));
                let count = ps_read(queue, 0x18);
                ps_write(queue, 0x10, next as usize as u32);
                ps_write(queue, 0x18, count.wrapping_sub(1));
            }
        }
    }
    unsafe { ps_write(queue, 0, 0) };
}

#[cfg(port_name = "esp_wifi_register_mgmt_frame_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_register_mgmt_frame_internal(
    argument0: u32,
    argument1: u32,
) -> c_int {
    trace_entry!(esp_wifi_register_mgmt_frame_internal);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write_volatile(request, 84);
        ptr::write_volatile(request.add(8).cast::<u16>(), 0);
        ptr::write_volatile(request.add(10), 0);
        ptr::write_volatile(request.add(20).cast::<u32>(), argument1);
        ptr::write_volatile(request.add(12).cast::<u32>(), argument0);
        ptr::write_volatile(
            request.add(4).cast::<*const ()>(),
            wifi_register_mgmt_frame as *const (),
        );
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_send_mgmt_frm_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_send_mgmt_frm_internal(input: *const u32) -> c_int {
    trace_entry!(esp_wifi_send_mgmt_frm_internal);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if input.is_null() {
        return 0x102;
    }
    let interface = unsafe { ptr::read(input) };
    if interface >= 3 {
        return 0x3004;
    }
    let mode = u32::from(unsafe { nvs_u8(0) });
    if (interface == 1 && mode.wrapping_sub(2) > 1) || (interface == 0 && mode & 0xfd != 1) {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"%s: Interface %d not available in mode %d".as_ptr().cast(),
                c"esp_wifi_send_mgmt_frm_internal".as_ptr(),
                interface,
                mode,
            )
        };
        return 0x3005;
    }
    let length = unsafe { ptr::read(input.add(2)) };
    let request = unsafe { osi_wifi_zalloc((length as usize).wrapping_add(44)) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 82);
        ptr::write_unaligned(
            request.add(4).cast::<*const ()>(),
            wifi_send_mgmt_frame as *const (),
        );
        ptr::write(request.add(9), 0);
        ptr::write(request.add(10), 0);
        ptr::write(request.add(8), interface as u8);
        ptr::write_unaligned(request.add(12).cast::<u32>(), 0);
        memcpy(
            request.add(20).cast(),
            input.cast(),
            (length as usize).wrapping_add(20),
        );
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_set_appie_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_set_appie_internal(
    kind: u8,
    data: *mut u8,
    length: u16,
    flags: u8,
) -> c_int {
    trace_entry!(esp_wifi_set_appie_internal);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    let request = unsafe { osi_wifi_zalloc(24) };
    if request.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(request, 46);
        ptr::write(request.add(8), kind);
        ptr::write(request.add(9), flags);
        ptr::write(request.add(10), 0);
        ptr::write_unaligned(request.add(20).cast::<*mut u8>(), data);
        ptr::write_unaligned(request.add(12).cast::<u32>(), u32::from(length));
        ptr::write_unaligned(
            request.add(4).cast::<*const ()>(),
            wifi_set_appie_process as *const (),
        );
        ieee80211_ioctl(request.cast())
    }
}

#[cfg(port_name = "esp_wifi_sta_connect_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_sta_connect_internal(argument: *const u8) -> c_int {
    trace_entry!(esp_wifi_sta_connect_internal);
    if unsafe { wifi_init_completed_external() } == 0 {
        return 0x3001;
    }
    if argument.is_null() {
        return 0x102;
    }
    let mut request = [0u32; 3];
    request[0] = wifi_sta_connect_internal_process_external as *const () as usize as u32;
    request[1] = argument as usize as u32;
    unsafe { esp_wifi_ipc_internal(request.as_mut_ptr().cast(), 1) }
}

#[cfg(port_name = "esp_wifi_sta_get_ie")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_sta_get_ie(bssid: *mut u8, element: u8) -> *mut u8 {
    trace_entry!(esp_wifi_sta_get_ie);
    if unsafe { ic_pointer(0x10) }.is_null() {
        return ptr::null_mut();
    }
    let bss = unsafe { cnx_rc_search(bssid) };
    if bss.is_null() {
        unsafe { wifi_log(1, 64, 4, c"AP bss not found in rc list".as_ptr().cast()) };
        return ptr::null_mut();
    }
    match element {
        41 => unsafe { ps_pointer(bss, 0x3b8) },
        43 => unsafe { ps_pointer(bss, 0x3bc) },
        48 => unsafe { bss.add(0x33e) },
        244 => unsafe { ps_pointer(bss, 0x338) },
        _ => {
            unsafe { wifi_log(1, 64, 4, c"Invalid element Id for get ie".as_ptr().cast()) };
            ptr::null_mut()
        }
    }
}

#[cfg(port_name = "esp_wifi_sta_prof_is_rsn_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_sta_prof_is_rsn_internal() -> c_int {
    trace_entry!(esp_wifi_sta_prof_is_rsn_internal);
    c_int::from(matches!(
        unsafe { ic_u8(0x1fd) },
        4 | 5 | 7 | 8 | 9 | 10 | 13 | 14 | 15 | 16 | 17 | 18
    ))
}

#[cfg(port_name = "esp_wifi_wpa_ptk_init_done_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_wpa_ptk_init_done_internal(address: *mut u8) -> c_int {
    trace_entry!(esp_wifi_wpa_ptk_init_done_internal);
    let node = unsafe { cnx_node_search(address) };
    if node.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_supplicant.c".as_ptr(),
                480u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let mut event = [0u8; 8];
    event[7] = if unsafe { ic_u32(0x74) } != 0 {
        unsafe { ptr::read(node.add(0x2f9)) }
    } else {
        0
    };
    let flags = unsafe { ps_read(node, 0x0c) };
    unsafe {
        ps_write(node, 0x0c, (flags & !0x0200_0000) | 1);
        memcpy(event.as_mut_ptr().cast(), node.add(4).cast(), 6);
        event[6] = ptr::read_unaligned(node.add(0x26).cast::<u16>()) as u8;
        wifi_event_post_external(14, event.as_ptr().cast(), 8);
        ptr::write(node.add(0x24), 0);
    }
    1
}

#[cfg(port_name = "ieee80211_get_spp")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_get_spp(selector: u32, address: *const u8) -> u8 {
    trace_entry!(ieee80211_get_spp);
    let node = if selector != 0 {
        unsafe { cnx_node_search(address) }
    } else {
        let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
        if sta.is_null() {
            return 0;
        }
        let bss = unsafe { ps_pointer(sta, 0xe4) };
        if bss.is_null() {
            return 0;
        }
        bss
    };
    if node.is_null() {
        0
    } else {
        unsafe { ptr::read(node.add(0x2f7)) }
    }
}

#[cfg(port_name = "ieee80211_set_gtk")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_set_gtk(address: *const u8, gtk: u8) -> c_int {
    trace_entry!(ieee80211_set_gtk);
    if address.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_supplicant.c".as_ptr(),
                428u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let node = unsafe { cnx_node_search(address) };
    if node.is_null() {
        return 0;
    }
    unsafe { ptr::write(node.add(0x135), gtk) };
    1
}

#[cfg(port_name = "esp_wifi_set_igtk_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_set_igtk_internal(interface: u32, record: *const u8) -> c_int {
    trace_entry!(esp_wifi_set_igtk_internal);
    let (active, slots) = match interface {
        0 => (&raw mut s_sta_igtk_active_idx, &raw mut s_sta_igtk),
        1 => (&raw mut s_ap_igtk_active_idx, &raw mut s_ap_igtk),
        _ => {
            unsafe { wifi_log(1, 4, 4, c"Invalid interface".as_ptr().cast()) };
            return -1;
        }
    };
    let mut index = u32::from(unsafe { ptr::read(record) })
        | (u32::from(unsafe { ptr::read(record.add(1)) }) << 8);
    if interface == 0 {
        if index & 0xfeff == 0x0400 {
            index >>= 8;
        }
        index &= 0xff;
    }
    if index != 4 && index != 5 {
        return -1;
    }
    unsafe {
        ptr::write_volatile(active, index as u16);
        memcpy(
            slots.add((index as usize - 4) * 40).cast(),
            record.cast(),
            40,
        );
    }
    0
}

#[cfg(port_name = "esp_wifi_set_sta_key_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_set_sta_key_internal(
    algorithm: c_int,
    address: *mut u8,
    key_index: c_int,
    mut mode: c_int,
    sequence: *mut u8,
    sequence_length: usize,
    material: *mut u8,
    material_length: usize,
    flags: u32,
) -> c_int {
    trace_entry!(esp_wifi_set_sta_key_internal);
    let hardware_index = unsafe { esp_wifi_get_sta_hw_key_idx_external(key_index as u32, flags) };
    if flags & 0x10 != 0 {
        mode = 1;
    } else if flags & 0x20 != 0 {
        if flags & 1 != 0 {
            mode = 2;
        } else if flags & 0x0c == 0x04 {
            mode = 0;
        }
    }
    unsafe {
        pp_install_key_external(
            algorithm,
            address,
            key_index,
            mode,
            sequence,
            sequence_length,
            material,
            material_length,
            hardware_index,
        )
    }
}

#[cfg(port_name = "ppInstallKey")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ppInstallKey(
    algorithm: c_int,
    address: *mut u8,
    key_index: c_int,
    mode: c_int,
    sequence: *const u8,
    _sequence_length: usize,
    material: *mut u8,
    material_length: usize,
    hardware_index: c_int,
) -> c_int {
    trace_entry!(ppInstallKey);
    if hardware_index <= 1 {
        unsafe { ieee80211_set_sta_gtk_index_external(key_index as u8, hardware_index as u8) };
    }
    if mode != 2 {
        unsafe {
            ic_del_key(hardware_index);
            let no_pmf = u32::from(ic_u16(0x204) == 0);
            let spp = u32::from(ieee80211_get_spp_external(0, address) != 0);
            ic_set_key(
                0,
                algorithm as u8,
                key_index as u8,
                address,
                hardware_index as u8,
                material,
                material_length as u8,
                no_pmf,
                spp,
            );
        }
        if mode == 0 {
            return 0;
        }
    }
    unsafe { ppClearRxFragment() };
    let key = unsafe { osi_wifi_malloc(material_length.wrapping_add(168)) };
    if key.is_null() {
        return 0x101;
    }
    unsafe {
        wifi_init_key_external(key);
        let _ = ieee80211_set_key_external(hardware_index as u8 as u32, key.cast());
        ptr::write_unaligned(key.add(164).cast::<u32>(), material_length as u32);
        memcpy(key.add(168).cast(), material.cast(), material_length);
    }
    let cipher = match algorithm {
        1 | 5 => &raw const wep,
        2 => &raw const tkip,
        3 => &raw const ccmp,
        4 => &raw const sms4,
        9 => &raw const gcmp,
        _ => ptr::null(),
    };
    if !cipher.is_null() {
        unsafe { ptr::write_unaligned(key.add(160).cast::<*const u8>(), cipher) };
    }
    if algorithm == 4 {
        let mut destination = unsafe { key.add(8) };
        let end = unsafe { key.add(152) };
        while destination != end {
            unsafe { memcpy(destination.cast(), sequence.cast(), 8) };
            destination = unsafe { destination.add(8) };
        }
    }
    unsafe {
        ptr::write(key, hardware_index as u8);
        ptr::write(key.add(1), (hardware_index as u16 >> 8) as u8);
        memcpy(key.add(152).cast(), sequence.cast(), 8);
    }
    0
}

#[cfg(port_name = "esp_wifi_set_ap_key_internal")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn esp_wifi_set_ap_key_internal(
    algorithm: c_int,
    address: *const u8,
    key_index: c_int,
    material: *mut u8,
    material_length: usize,
) -> c_int {
    trace_entry!(esp_wifi_set_ap_key_internal);
    let is_wep = (algorithm as u32) & !4 == 1;
    let hardware_index = if unsafe { ptr::read(address) } & 1 != 0 {
        let index = key_index.wrapping_add(1) as u8;
        unsafe { ieee80211_set_gtk_external(address, index) };
        index
    } else if is_wep {
        key_index.wrapping_add(8) as u8
    } else {
        unsafe { ieee80211_get_ptk_external(address) }
    };
    if algorithm == 0 {
        unsafe { ic_del_key(c_int::from(hardware_index)) };
        let slot = unsafe { (&raw mut g_ic).cast::<u8>().add(0x140 + usize::from(hardware_index) * 4) };
        let old = unsafe { ptr::read_unaligned(slot.cast::<*mut c_void>()) };
        if !old.is_null() {
            unsafe {
                osi_free(old);
                ptr::write_unaligned(slot.cast::<*mut c_void>(), ptr::null_mut());
            }
        }
        unsafe { ic_del_ptk_and_gtk_alg(1) };
        return 0;
    }
    let mut hardware_key = mem::MaybeUninit::<[u8; 32]>::uninit();
    let hardware_key = hardware_key.as_mut_ptr().cast::<u8>();
    if algorithm == 2 {
        unsafe {
            memcpy(hardware_key.cast(), material.cast(), 16);
            memcpy(hardware_key.add(16).cast(), material.add(24).cast(), 8);
            memcpy(hardware_key.add(24).cast(), material.add(16).cast(), 8);
        }
    } else {
        unsafe { memcpy(hardware_key.cast(), material.cast(), material_length) };
    }
    unsafe {
        let spp = u32::from(ieee80211_get_spp_external(1, address) != 0);
        ic_set_key(
            1,
            algorithm as u8,
            key_index as u8,
            address,
            hardware_index,
            hardware_key,
            material_length as u8,
            1,
            spp,
        );
        ppClearRxFragment();
    }
    let entry = unsafe { osi_wifi_malloc(material_length.wrapping_add(168)) };
    if entry.is_null() {
        return 0x101;
    }
    unsafe { wifi_init_key_external(entry) };
    let cipher = if algorithm == 2 {
        unsafe {
            ptr::write_unaligned(entry.add(152).cast::<u32>(), 1);
            ptr::write_unaligned(entry.add(156).cast::<u32>(), 0);
        }
        &raw const tkip
    } else if algorithm == 3 {
        &raw const ccmp
    } else if algorithm == 9 {
        &raw const gcmp
    } else if is_wep {
        &raw const wep
    } else {
        ptr::null()
    };
    if !cipher.is_null() {
        unsafe { ptr::write_unaligned(entry.add(160).cast::<*const u8>(), cipher) };
    }
    unsafe {
        ptr::write_unaligned(entry.cast::<u16>(), u16::from(hardware_index));
        ptr::write_unaligned(entry.add(164).cast::<u32>(), material_length as u32);
        memcpy(entry.add(168).cast(), material.cast(), material_length);
        let _ = ieee80211_set_key_external(u32::from(hardware_index), entry.cast());
    }
    0
}

#[cfg(port_name = "wifi_set_rx_policy")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_set_rx_policy(policy: u32) -> c_int {
    trace_entry!(wifi_set_rx_policy);
    match policy {
        0 => unsafe {
            ic_set_mac(0, (&raw const g_ic).cast::<u8>().add(0x20e));
            ic_set_mac(1, (&raw const g_ic).cast::<u8>().add(0x208));
            ic_set_rx_policy(0, 0, 0, 0);
            ic_set_rx_policy(1, 0, 0, 0);
            ic_set_rx_policy_ubssid_check(0, 0);
        },
        1 => unsafe {
            ic_set_mac(0, (&raw const g_ic).cast::<u8>().add(0x20e));
            set_local_bssid_policy();
        },
        2 => unsafe {
            ic_set_rx_policy(0, 0, 0, 0);
            ic_set_rx_policy_ubssid_check(0, 0);
        },
        3 => unsafe {
            ic_set_rx_policy(0, 2, 1, 1);
            ic_set_rx_policy_ubssid_check(0, 0);
        },
        4 => {
            let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
            if unsafe { ps_read(sta, 0x98) } == 5 {
                unsafe { set_peer_bssid_policy() };
            } else {
                unsafe { set_station_rx_policy() };
            }
        }
        5 => unsafe { set_station_rx_policy() },
        6 => unsafe { set_peer_bssid_policy() },
        7 => unsafe { set_local_bssid_policy() },
        8 => unsafe {
            let ap_mac = (&raw const g_ic).cast::<u8>().add(0x208);
            ic_set_mac(1, ap_mac);
            ic_set_bssid(1, ap_mac);
            ic_set_rx_policy(1, 0, 1, 1);
        },
        9 => unsafe { ic_set_rx_policy(1, 0, 0, 0) },
        13 => unsafe {
            let offchan = &raw mut g_offchan_ctx;
            ptr::write_volatile(offchan.add(0x1a), ic_u8(0x2b0));
            if ptr::read_volatile(offchan.add(0x19)) != 0 {
                let interface = u32::from(ptr::read_volatile(offchan.add(8)));
                ic_set_rx_policy(interface, 2, 2, 1);
                ic_set_rx_policy_ubssid_check(interface, 0);
            }
        },
        _ => return 0,
    }
    unsafe { ic_write_u8(0x2b0, policy as u8) };
    1
}

#[inline(always)]
unsafe fn set_station_rx_policy() {
    unsafe {
        ic_set_rx_policy(0, 0, 1, 1);
        ic_set_rx_policy_ubssid_check(0, 0);
    }
}

#[inline(always)]
unsafe fn set_local_bssid_policy() {
    unsafe {
        ic_set_bssid(0, (&raw const g_ic).cast::<u8>().add(0x20e));
        set_station_rx_policy();
    }
}

#[inline(always)]
unsafe fn set_peer_bssid_policy() {
    unsafe {
        let manager = ic_pointer(0).cast::<u8>();
        let bss = ps_pointer(manager, 0xfe0);
        ic_set_bssid(0, bss.add(4));
        ic_set_rx_policy(0, if ic_u32(0x74) != 0 { 2 } else { 1 }, 1, 1);
        ic_set_rx_policy_ubssid_check(0, 1);
    }
}

#[cfg(port_name = "ieee80211_amsdu_negotiate")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_amsdu_negotiate(node: *mut u8, capable: u8, required: u8) {
    trace_entry!(ieee80211_amsdu_negotiate);
    let owner = unsafe { ps_pointer(node, 0) };
    let mode = unsafe { ps_read(owner, 0x138) };
    let local = match mode {
        0 => unsafe { ic_u16(0x270) },
        1 => unsafe { ic_u16(0x272) },
        _ => 0,
    };
    let flags = unsafe { ps_read(node, 0x0c) };
    let cleared = flags & !0x0008_0000;
    let peer = (u16::from(capable) << 10) | (u16::from(required) << 11);
    let mut result = 0;
    let mut enable = false;
    unsafe { ps_write(node, 0x0c, cleared) };
    if local == 0x0400 || local == 0x0c00 {
        if local == 0x0400 && peer == 0 {
            enable = true;
        } else if peer & 0xf7ff == 0x0400 {
            enable = true;
            result = 1;
        }
    } else if local == 0 && peer & 0xf800 == 0 {
        enable = true;
    }
    if enable {
        unsafe { ps_write(node, 0x0c, cleared | 0x0008_0000) };
    }
    unsafe { ptr::write_volatile(node.add(0x2f7), result) };
}

#[cfg(port_name = "ieee80211_is_ht_cipher")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_is_ht_cipher() -> c_int {
    trace_entry!(ieee80211_is_ht_cipher);
    c_int::from(!matches!(unsafe { ic_u8(0x1fe) }, 1 | 7 | 8))
}

#[cfg(port_name = "ieee80211_is_lr_only")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_is_lr_only(node: *const u8) -> c_int {
    trace_entry!(ieee80211_is_lr_only);
    c_int::from(!node.is_null() && unsafe { ptr::read(node.add(0x83)) } != 0)
}

#[inline(always)]
unsafe fn rate_element_contains(element: *const u8, rate: u8) -> bool {
    if element.is_null() {
        return false;
    }
    let count = unsafe { ptr::read(element.add(1)) };
    for index in 0..count {
        if (unsafe { ptr::read(element.add(2 + usize::from(index))) } ^ rate) & 0x7f == 0 {
            return true;
        }
    }
    false
}

#[cfg(port_name = "ieee80211_is_support_rate")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_is_support_rate(
    rates: *const u8,
    extended_rates: *const u8,
    rate: u8,
) -> c_int {
    trace_entry!(ieee80211_is_support_rate);
    c_int::from(
        unsafe { rate_element_contains(rates, rate) }
            || unsafe { rate_element_contains(extended_rates, rate) },
    )
}

#[cfg(port_name = "ieee80211_setup_phy_mode")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_setup_phy_mode(node: *mut u8, ht: u32) {
    trace_entry!(ieee80211_setup_phy_mode);
    let vap = if node.is_null() {
        ptr::null_mut()
    } else {
        unsafe { ps_pointer(node, 0) }
    };
    if vap.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_input.c".as_ptr(),
                307u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    if unsafe { ieee80211_is_lr_only_external(node) } != 0 {
        unsafe { ptr::write_volatile(node.add(0x32), 4) };
        return;
    }
    let configured = unsafe { ptr::read_volatile(vap.add(0x154)) };
    let mut mode = 3u8;
    if ht == 0 {
        let count = unsafe { ptr::read_volatile(node.add(0x73)) };
        if count > 4 {
            mode = 2;
        } else {
            mode = 1;
            for index in 0..count {
                let rate =
                    unsafe { ptr::read_volatile(node.add(0x74 + usize::from(index))) } & 0x7f;
                if !matches!(rate, 2 | 4 | 11 | 22) {
                    mode = 2;
                    break;
                }
            }
        }
    }
    unsafe {
        ptr::write_volatile(node.add(0x31), mode);
        ptr::write_volatile(node.add(0x32), configured.min(mode));
        if configured == 4 {
            ptr::write_volatile(node.add(0x32), 4);
        }
    }
}

#[cfg(port_name = "ieee80211_setup_rates")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_setup_rates(
    node: *mut u8,
    rates: *const u8,
    extended_rates: *const u8,
) -> c_int {
    trace_entry!(ieee80211_setup_rates);
    let vap = unsafe { ps_pointer(node, 0) };
    unsafe { memset(node.add(0x73).cast(), 0, 16) };
    let mut count_b = 0u8;
    let mut count_g = 0u8;
    let mut max_b = 0u8;
    let mut max_g = 0u8;
    let vap_count = unsafe { ptr::read(vap.add(0x155)) };
    for index in 0..vap_count {
        let rate = unsafe { ptr::read(vap.add(0x156 + usize::from(index))) };
        if unsafe { ieee80211_is_support_rate_external(rates, extended_rates, rate) } == 0 {
            continue;
        }
        let old = unsafe { ptr::read(node.add(0x73)) };
        let new = old.wrapping_add(1);
        unsafe {
            ptr::write(node.add(0x73), new);
            ptr::write(node.add(0x74 + usize::from(old)), rate);
        }
        let selected = unsafe { ptr::read(node.add(0x73 + usize::from(new))) };
        if selected & 0x80 != 0 {
            max_b = max_b.max(selected & 0x7f);
            count_b = count_b.wrapping_add(1);
        } else {
            max_g = max_g.max(selected);
            count_g = count_g.wrapping_add(1);
        }
    }
    unsafe {
        ptr::write(node.add(0x2ec), max_b);
        ptr::write(node.add(0x2ed), max_g);
        if count_b != 4 {
            ptr::write(node.add(0x2f0), 1);
        }
        if count_g == 1 || max_g != 108 {
            ptr::write(node.add(0x2f1), 1);
        }
    }
    0
}

#[cfg(port_name = "ieee80211_set_max_rate")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_set_max_rate(node: *mut u8) {
    trace_entry!(ieee80211_set_max_rate);
    let old_phy = unsafe { ptr::read(node.add(0x32)) };
    if old_phy == 4 {
        return;
    }
    let old_rate = unsafe { ptr::read(node.add(0x2ef)) };
    let mut rate = unsafe { ptr::read(node.add(0x2ee)) };
    let max_g = unsafe { ptr::read(node.add(0x2ed)) };
    if rate < max_g {
        rate = max_g;
        unsafe { ptr::write(node.add(0x32), 2) };
    }
    let max_b = unsafe { ptr::read(node.add(0x2ec)) };
    if rate < max_b {
        rate = max_b;
        unsafe { ptr::write(node.add(0x32), 1) };
    }
    unsafe { ptr::write(node.add(0x2ef), rate) };
    let phy = unsafe { ptr::read(node.add(0x32)) };
    let signal = match phy {
        1 => unsafe { ptr::read(node.add(0x2f0)) },
        2 | 5 => unsafe { ptr::read(node.add(0x2f1)) },
        _ => unsafe { ptr::read(node.add(0x2f2)) },
    };
    let old_signal = unsafe { ptr::read(node.add(0x2f3)) };
    if unsafe { ptr::read(node.add(0x0a)) } & 4 != 0 && (rate != old_rate || signal != old_signal) {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"set max rate: from <rate=%d, phy=%d, sig=%d> to <rate=%d, phy=%d sig=%d>"
                    .as_ptr()
                    .cast(),
                u32::from(old_rate),
                u32::from(old_phy),
                u32::from(old_signal),
                u32::from(rate),
                u32::from(phy),
                u32::from(signal),
            );
            wifi_log(
                1,
                8,
                4,
                c"sig_b=%d, sig_g=%d, sig_n=%d, max_b=%d, max_g=%d, max_n=%d"
                    .as_ptr()
                    .cast(),
                u32::from(ptr::read(node.add(0x2f0))),
                u32::from(ptr::read(node.add(0x2f1))),
                u32::from(ptr::read(node.add(0x2f2))),
                u32::from(max_b),
                u32::from(max_g),
                u32::from(ptr::read(node.add(0x2ee))),
            );
            ptr::write(node.add(0x2f3), signal);
            let vap = ps_pointer(node, 0);
            if !vap.is_null()
                && ps_pointer(vap, 0xe4) == node
                && ptr::read_unaligned(vap.add(0x98).cast::<u32>()) == 5
            {
                wifi_log(1, 8, 4, c"update trc".as_ptr().cast());
                ic_set_sta(1, node);
            }
        }
    } else {
        unsafe { ptr::write(node.add(0x2f3), signal) };
    }
    unsafe {
        ptr::write_unaligned(node.add(0x2ec).cast::<u16>(), 0);
        ptr::write(node.add(0x2ee), 0);
        ptr::write_unaligned(node.add(0x2f0).cast::<u16>(), 0);
        ptr::write(node.add(0x2f2), 0);
    }
}

#[cfg(port_name = "ieee80211_setup_basic_htrates")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_setup_basic_htrates(node: *mut u8, mut element: *const u8) {
    trace_entry!(ieee80211_setup_basic_htrates);
    if unsafe { ptr::read(element) } == 221 {
        element = unsafe { element.add(4) };
    }
    let count = unsafe { ptr::read(node.add(0x163)) };
    if count == 0 {
        unsafe {
            wifi_log(
                1,
                32,
                2,
                c"mcs set is empty!".as_ptr().cast(),
                u32::from(ptr::read(element)),
            )
        };
        return;
    }
    for mcs in 0usize..127 {
        if unsafe { ptr::read(element.add(8 + mcs / 8)) } & (1 << (mcs & 7)) == 0 {
            continue;
        }
        for index in 0..usize::from(count) {
            let slot = unsafe { node.add(0x164 + index) };
            let rate = unsafe { ptr::read(slot) };
            if usize::from(rate & 0x7f) == mcs {
                unsafe { ptr::write(slot, rate | 0x80) };
            }
        }
    }
}

#[cfg(port_name = "ieee80211_setup_htrates")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_setup_htrates(node: *mut u8, mut element: *const u8) -> c_int {
    trace_entry!(ieee80211_setup_htrates);
    let vap = unsafe { ps_pointer(node, 0) };
    let streams = unsafe { ptr::read(vap.add(0x153)) };
    let caps = unsafe { ptr::read_unaligned(vap.add(0x14c).cast::<u32>()) };
    let extended = if caps & (1 << 23) == 0 {
        0
    } else if streams <= 2 {
        38
    } else if streams == 3 {
        52
    } else {
        76
    };
    unsafe { memset(node.add(0x163).cast(), 0, 128) };
    if element.is_null() {
        return 0;
    }
    if unsafe { ptr::read(element) } == 221 {
        element = unsafe { element.add(4) };
    }
    for mcs in 0u8..127 {
        if unsafe { ptr::read(element.add(5 + usize::from(mcs / 8))) } & (1 << (mcs & 7)) == 0 {
            continue;
        }
        let count = unsafe { ptr::read(node.add(0x163)) };
        if count == 127 {
            break;
        }
        let allowed = if mcs < 32 {
            mcs < streams.saturating_mul(8)
        } else if mcs == 32 {
            caps & (1 << 24) != 0
        } else {
            mcs <= extended
        };
        if allowed {
            unsafe {
                ptr::write(node.add(0x163), count.wrapping_add(1));
                ptr::write(node.add(0x164 + usize::from(count)), mcs);
            }
        }
    }
    0
}

#[cfg(port_name = "ieee80211_phy_type_get")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_phy_type_get(node: *const u8) -> c_int {
    trace_entry!(ieee80211_phy_type_get);
    let phy = unsafe { ptr::read(node.add(0x32)) };
    if phy == 4 {
        return 6;
    }
    if phy != 3 {
        return c_int::from(phy != 1);
    }
    let secondary = unsafe { ptr::read(node.add(0xac)) };
    let primary = unsafe { ptr::read(node.add(0xab)) };
    let flags = unsafe { ptr::read_unaligned(node.add(0x0c).cast::<u32>()) };
    if matches!(secondary, 1 | 2) {
        let first = if secondary == 1 { 1 } else { 5 };
        if primary.wrapping_sub(first) <= 8 {
            return 4 + ((flags >> 16) & 1) as c_int;
        }
    }
    2 + ((flags >> 15) & 1) as c_int
}

#[cfg(port_name = "ieee80211_setup_ratetable")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_setup_ratetable(
    vap: *mut u8,
    mode: u32,
    selector: u32,
) -> c_int {
    trace_entry!(ieee80211_setup_ratetable);
    const CCK_B: [u8; 64] = [
        0, 0, 0, 0, 0x7c, 0x15, 0, 0, 4, 2, 0x8b, 1, 0xdf, 0, 0x7f, 0, 0, 0, 0, 0, 0xf8, 0x2a, 0,
        0, 4, 3, 0x96, 1, 0xd5, 0, 0x75, 0, 0, 0, 0, 0, 0xe8, 3, 0, 0, 0, 0, 0x82, 0, 0x3a, 1,
        0x3a, 1, 0, 0, 0, 0, 0xd0, 7, 0, 0, 4, 1, 0x84, 1, 2, 1, 0xa2, 0,
    ];
    const CCK_G: [u8; 64] = [
        0, 0, 0, 0, 0x7c, 0x15, 0, 0, 4, 2, 0x8b, 2, 0xdf, 0, 0x7f, 0, 0, 0, 0, 0, 0xf8, 0x2a, 0,
        0, 4, 3, 0x96, 3, 0xd5, 0, 0x75, 0, 0, 0, 0, 0, 0xe8, 3, 0, 0, 0, 0, 0x82, 0, 0x3a, 1,
        0x3a, 1, 0, 0, 0, 0, 0xd0, 7, 0, 0, 4, 1, 0x84, 1, 2, 1, 0xa2, 0,
    ];
    const OFDM: [u8; 128] = [
        1, 0, 0, 0, 0x70, 0x17, 0, 0, 0, 0x0b, 0x0c, 4, 0x3c, 0, 0x3c, 0, 1, 0, 0, 0, 0xe0, 0x2e,
        0, 0, 0, 0x0a, 0x18, 6, 0x30, 0, 0x30, 0, 1, 0, 0, 0, 0xc0, 0x5d, 0, 0, 0, 9, 0x30, 8,
        0x2c, 0, 0x2c, 0, 1, 0, 0, 0, 0x80, 0xbb, 0, 0, 0, 8, 0x60, 8, 0x2c, 0, 0x2c, 0, 1, 0, 0,
        0, 0xf0, 0xd2, 0, 0, 0, 0x0c, 0x6c, 8, 0x2c, 0, 0x2c, 0, 1, 0, 0, 0, 0x28, 0x23, 0, 0, 0,
        0x0f, 0x12, 4, 0x3c, 0, 0x3c, 0, 1, 0, 0, 0, 0x50, 0x46, 0, 0, 0, 0x0e, 0x24, 6, 0x30, 0,
        0x30, 0, 1, 0, 0, 0, 0xa0, 0x8c, 0, 0, 0, 0x0d, 0x48, 8, 0x2c, 0, 0x2c, 0,
    ];
    let table = unsafe { osi_wifi_zalloc(212) };
    if table.is_null() {
        unsafe { wifi_log(1, 0x4000, 1, c"setup rate: out of memory!".as_ptr().cast()) };
        return 257;
    }
    if vap.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_phy.c".as_ptr(),
                415u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    unsafe {
        ptr::write(vap.add(0x196), 2);
        ptr::write(vap.add(0x197), 32);
        ptr::write(vap.add(0x198), 33);
        memset(table.cast(), 0, 212);
    }
    let mut mask;
    if selector == 1 {
        unsafe { ptr::write(table, 4) };
        for (index, value) in CCK_B.iter().enumerate() {
            unsafe { ptr::write(table.add(0x14 + index), *value) };
        }
        mask = 0x00f;
    } else {
        if selector == 4 {
            unsafe { ptr::write(vap.add(405), 1) };
        }
        unsafe { ptr::write(table, 12) };
        if mode == 2 {
            for (index, value) in OFDM.iter().enumerate() {
                unsafe { ptr::write(table.add(0x54 + index), *value) };
            }
            mask = 0xff0;
        } else {
            for (index, value) in CCK_G.iter().enumerate() {
                unsafe { ptr::write(table.add(0x14 + index), *value) };
            }
            for (index, value) in OFDM.iter().enumerate() {
                unsafe { ptr::write(table.add(0x54 + index), *value) };
            }
            mask = 0xfff;
        }
    }
    let configured = unsafe { ptr::read_unaligned(vap.add(0x1a0).cast::<u32>()) };
    if configured != 0 {
        mask &= configured;
    }
    unsafe { ptr::write(vap.add(0x155), 0) };
    while mask != 0 {
        let bit = mask.trailing_zeros();
        let count = unsafe { ptr::read(vap.add(0x155)) };
        unsafe {
            ptr::write(vap.add(0x155), count.wrapping_add(1));
            ptr::write(
                vap.add(0x156 + usize::from(count)),
                ptr::read(table.add(((bit + 1) * 16 + 14) as usize)),
            );
        }
        mask &= !(1 << bit);
    }
    if unsafe { ptr::read_unaligned((&raw const g_ic).cast::<u8>().add(20).cast::<*mut u8>()) } == vap {
        unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(532), 1) };
    }
    unsafe { osi_free(table.cast()) };
    0
}

#[cfg(port_name = "ieee80211_setup_rateset")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_setup_rateset() -> c_int {
    trace_entry!(ieee80211_setup_rateset);
    0
}

#[cfg(port_name = "scan_set_home_chan_dwell_time")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_set_home_chan_dwell_time(duration: u8) {
    trace_entry!(scan_set_home_chan_dwell_time);
    unsafe { ptr::write(scan_base().add(0x118), duration) };
}

#[cfg(port_name = "scan_add_ssid.isra.0")]
core::arch::global_asm!(
    ".globl scan_add_ssid",
    ".set scan_add_ssid, scan_add_ssid.isra.0",
);

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
#[repr(C)]
#[derive(Clone, Copy)]
struct ScanWpaData {
    proto: u32,
    pairwise: u32,
    group: u32,
    key_mgmt: u32,
    capabilities: u16,
    reserved: [u8; 18],
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
unsafe fn sad_element(parsed: *const u8, offset: usize) -> *const u8 {
    unsafe { ptr::read_unaligned(parsed.add(offset).cast::<*const u8>()) }
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
unsafe fn sad_u32(entry: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_unaligned(entry.add(offset).cast::<u32>()) }
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
unsafe fn sad_put_u32(entry: *mut u8, offset: usize, value: u32) {
    unsafe { ptr::write_unaligned(entry.add(offset).cast::<u32>(), value) };
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
unsafe fn sad_log(level: u32, severity: u32) {
    unsafe {
        wifi_log(
            1,
            level,
            severity,
            c"scan security classification".as_ptr().cast(),
        )
    };
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
unsafe fn sad_parse_security(ie: *const u8, scan_only: bool, data: *mut ScanWpaData) -> c_int {
    let table = unsafe { ic_pointer(0x1b4).cast::<u8>() };
    if table.is_null() {
        unsafe { sad_log(8, 1) };
        return -1;
    }
    let mut raw = unsafe { ptr::read_unaligned(table.add(60).cast::<u32>()) };
    if raw == 0 {
        unsafe { sad_log(8, 1) };
        return -1;
    }
    if scan_only {
        let alternate = unsafe { ptr::read_unaligned(table.add(108).cast::<u32>()) };
        if alternate != 0 {
            raw = alternate;
        }
    }
    let parse: unsafe extern "C" fn(*const u8, usize, *mut ScanWpaData) -> c_int =
        unsafe { mem::transmute(raw as usize) };
    if unsafe { parse(ie, usize::from(ptr::read(ie.add(1))).wrapping_add(2), data) } != 0 {
        unsafe { sad_log(8, 1) };
        return -1;
    }
    0
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
fn sad_scan_only(km: u32, proto: u32, akm: u32, caps: u32) -> u8 {
    let mut mode = if km & 0x20000 != 0 {
        10
    } else if km & 0x80 != 0 {
        if proto == 2 {
            if akm == 0x80 && caps & 0x40 != 0 {
                14
            } else if caps & 0x80 != 0 {
                15
            } else {
                5
            }
        } else {
            5
        }
    } else if km & 1 != 0 {
        if proto & 2 != 0 { 5 } else { 16 }
    } else if km & 0x0400_0c00 != 0 {
        6 + u8::from(km & 0x142 != 0)
    } else {
        let psk = km & 0x142;
        if proto == 3 && psk != 0 {
            4
        } else if proto != 3 && psk != 0 {
            if proto == 1 { 2 } else { 3 }
        } else if km & 0x400000 != 0 {
            9
        } else if km & 0x800000 != 0 {
            13
        } else if km & 0x1000 != 0 {
            8
        } else {
            17
        }
    };
    if km & 0x800000 != 0 {
        mode = match mode {
            7 => 21,
            6 => 20,
            3 => 19,
            _ => mode,
        };
    }
    mode
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
fn sad_sae_mode(km: u32, mixed: bool) -> u8 {
    match (mixed, km & 0x800000 != 0) {
        (true, true) => 21,
        (true, false) => 7,
        (false, true) => 20,
        (false, false) => 6,
    }
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
unsafe fn sad_enterprise(entry: *mut u8, km: u32, proto: u32, akm: u32, caps: u32) -> i32 {
    let pairwise = unsafe { sad_u32(entry, 0x40) };
    let group = unsafe { sad_u32(entry, 0x44) };
    if km & 0x1000 != 0 {
        return 8;
    }
    if km & 0x20000 != 0 && proto == 2 && caps & 0x40 != 0 && pairwise != 3 && group != 3 {
        return 10;
    }
    if km & 0x81 != 0 {
        if proto == 2 && km & 0x80 != 0 {
            if akm == 0x80 && caps & 0x40 != 0 && pairwise != 3 && group != 3 {
                return 14;
            }
            if caps & 0x80 != 0 {
                if pairwise != 3 {
                    return if group == 3 { 5 } else { 15 };
                }
            } else if pairwise != 3 {
                return 5;
            }
            if caps & 0x40 != 0 {
                unsafe { sad_log(4, 2) };
                return -1;
            }
            unsafe { sad_log(8, 4) };
            return 16;
        }
        if proto != 2 && proto & 2 == 0 {
            return 16;
        }
        if caps & 0x40 != 0 {
            if pairwise != 3 {
                return 5;
            }
            unsafe { sad_log(4, 2) };
            return -1;
        }
        if pairwise != 3 {
            return 5;
        }
        unsafe { sad_log(8, 4) };
        return 16;
    }
    if km & 0x400000 != 0 && caps & 0x40 != 0 && proto & 2 != 0 {
        return 9;
    }
    if km & 0x800000 != 0 && caps & 0x40 != 0 && proto & 2 != 0 {
        return 13;
    }
    unsafe { sad_log(8, 4) };
    -1
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
unsafe fn sad_rsn(entry: *mut u8, km: u32, caps: u32) -> i32 {
    let pairwise = unsafe { sad_u32(entry, 0x40) };
    let group = unsafe { sad_u32(entry, 0x44) };
    let no_tkip = pairwise != 3 && group != 3;
    if km & 0x0400_0c00 != 0 {
        let mfpr = caps & 0x80 != 0;
        if mfpr && no_tkip && km & 0x142 != 0 {
            return i32::from(sad_sae_mode(km, true));
        }
        if caps & 0x40 != 0 && no_tkip {
            return i32::from(sad_sae_mode(km, false));
        }
        if km & 0x142 == 0 {
            unsafe { sad_log(8, 4) };
            return -1;
        }
        if pairwise == 3 {
            unsafe { sad_log(8, 4) };
            return if caps & 0x40 != 0 { -1 } else { 2 };
        }
        unsafe { sad_log(8, 4) };
        return if km & 0x800000 != 0 && mfpr { 19 } else { 3 };
    }
    if km & 0x142 == 0 {
        unsafe { sad_log(8, 4) };
        return -1;
    }
    if pairwise == 3 {
        unsafe { sad_log(8, 4) };
        return if caps & 0x40 != 0 { -1 } else { 2 };
    }
    if km & 0x800000 != 0 && caps & 0x80 != 0 {
        19
    } else {
        3
    }
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
unsafe fn sad_mixed(entry: *mut u8, km: u32, caps: u32, rsn_akm: u32) -> i32 {
    let pairwise = unsafe { sad_u32(entry, 0x40) };
    let group = unsafe { sad_u32(entry, 0x44) };
    if km & 0x0400_0c00 != 0 {
        let no_tkip = pairwise != 3 && group != 3;
        if caps & 0x80 != 0 && no_tkip && rsn_akm & 0x142 != 0 {
            unsafe { sad_log(8, 4) };
            return i32::from(sad_sae_mode(km, true));
        }
        if caps & 0x40 != 0 && no_tkip {
            unsafe { sad_log(8, 4) };
            return i32::from(sad_sae_mode(km, false));
        }
        if km & 0x142 == 0 {
            unsafe { sad_log(8, 4) };
            return -1;
        }
        if pairwise == 3 {
            unsafe { sad_log(8, 4) };
            return 2;
        }
        unsafe { sad_log(8, 4) };
        return 4;
    }
    if km & 0x142 == 0 {
        unsafe { sad_log(8, 4) };
        return -1;
    }
    if pairwise != 3 {
        return 4;
    }
    unsafe { sad_log(8, 4) };
    2
}

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
core::arch::global_asm!(
    ".globl scan_add_ssid_do",
    ".set scan_add_ssid_do, scan_add_ssid_do.constprop.0",
);

#[cfg(port_name = "scan_add_ssid_do.constprop.0")]
#[unsafe(export_name = "scan_add_ssid_do.constprop.0")]
pub unsafe extern "C" fn rust_scan_add_ssid_do(
    entry: *mut u8,
    frame: *const u8,
    parsed: *const u8,
    rssi: c_int,
    rx_info: c_int,
    rx_flag: u32,
) {
    trace_entry!(rust_scan_add_ssid_do);
    let mut wpa = ScanWpaData {
        proto: 0,
        pairwise: 0,
        group: 0,
        key_mgmt: 0,
        capabilities: 0,
        reserved: [0; 18],
    };
    let mut rsn = wpa;
    let mut override_data = wpa;
    unsafe {
        ptr::write(entry.add(0x2e), 17);
        memcpy(entry.add(4).cast(), frame.add(10).cast(), 6);
        memset(entry.add(10).cast(), 0, 32);
    }
    let scan = unsafe { scan_base() };
    let scan_only = !scan.is_null() && unsafe { ptr::read(scan.add(0x44)) } == 3;
    let ssid = unsafe { sad_element(parsed, 36) };
    let ssid_length = if unsafe { scan_check_hidden(ssid) } != 0 {
        unsafe { ptr::write(entry.add(0x2f), 1) };
        0
    } else {
        let length = unsafe { ptr::read(ssid.add(1)) };
        unsafe {
            ptr::write(entry.add(0x2f), 0);
            strncpy(entry.add(10), ssid.add(2), usize::from(length));
        }
        length
    };
    unsafe { ptr::write(entry.add(0x2a), ssid_length) };
    let mut second = 0u8;
    let ht = unsafe { sad_element(parsed, 72) };
    if !ht.is_null() {
        let info = if unsafe { ptr::read(ht) } == 221 {
            unsafe { ht.add(4) }
        } else {
            ht
        };
        let parameter = unsafe { ptr::read(info.add(3)) };
        if parameter & 4 != 0 {
            second = match parameter & 3 {
                1 => 1,
                3 => 2,
                _ => 0,
            };
        }
    }
    unsafe {
        ptr::write(entry.add(0x2c), second);
        ptr::write(entry.add(0x2d), rssi as u8);
        ptr::write_unaligned(entry.add(0x30).cast::<u16>(), rx_info as u16);
        ptr::write(entry.add(0x2b), ptr::read(parsed.add(4)));
        ptr::write_unaligned(
            entry.add(0x32).cast::<u16>(),
            ptr::read_unaligned(parsed.add(114).cast::<u16>()),
        );
    }
    let mut proto = 0u32;
    let mut km = 0u32;
    let mut ie = unsafe { sad_element(parsed, 52) };
    if !ie.is_null() && unsafe { sad_parse_security(ie, scan_only, &raw mut wpa) } == 0 {
        proto = wpa.proto;
        km = wpa.key_mgmt;
        unsafe {
            sad_put_u32(entry, 0x40, wpa.pairwise);
            sad_put_u32(entry, 0x44, wpa.group);
        }
    }
    ie = unsafe { sad_element(parsed, 60) };
    if !ie.is_null() && unsafe { sad_parse_security(ie, scan_only, &raw mut rsn) } == 0 {
        proto |= rsn.proto;
        km |= rsn.key_mgmt;
        unsafe {
            sad_put_u32(entry, 0x40, rsn.pairwise);
            sad_put_u32(entry, 0x44, rsn.group);
        }
    }
    let mut use_override = false;
    ie = unsafe { sad_element(parsed, 152) };
    if !ie.is_null() && unsafe { sad_parse_security(ie, scan_only, &raw mut override_data) } == 0 {
        use_override = true;
        proto |= override_data.proto;
        km |= override_data.key_mgmt;
        unsafe {
            sad_put_u32(entry, 0x40, override_data.pairwise);
            sad_put_u32(entry, 0x44, override_data.group);
        }
    }
    ie = unsafe { sad_element(parsed, 56) };
    if !ie.is_null() {
        let table = unsafe { ic_pointer(0x274).cast::<u8>() };
        if !table.is_null() {
            let raw = unsafe { ptr::read_unaligned(table.add(4).cast::<u32>()) };
            if raw != 0 {
                let parse: unsafe extern "C" fn(*const u8, u32, *mut ScanWpaData) -> c_int =
                    unsafe { mem::transmute(raw as usize) };
                if unsafe {
                    parse(
                        ie,
                        u32::from(ptr::read(ie.add(1)).wrapping_add(2)),
                        &raw mut wpa,
                    )
                } == 0
                {
                    proto |= wpa.proto;
                    km |= wpa.key_mgmt;
                }
            }
        }
    }
    let rsn_akm = rsn.key_mgmt
        | if use_override {
            override_data.key_mgmt
        } else {
            0
        };
    let caps = if use_override {
        u32::from(override_data.capabilities)
    } else {
        u32::from(rsn.capabilities)
    };
    let akm = km & !0x20;
    let open_or_wep = if unsafe { ptr::read(parsed.add(6)) } & 0x10 != 0 {
        1
    } else {
        0
    };
    let mode = if scan_only {
        if akm == 0 {
            i32::from(open_or_wep)
        } else {
            i32::from(sad_scan_only(km, proto, akm, caps))
        }
    } else if akm != 0 && km & 0x0400_0d42 == 0 {
        unsafe { sad_enterprise(entry, km, proto, akm, caps) }
    } else if proto == 0 {
        i32::from(open_or_wep)
    } else if proto == 1 {
        if km & 0x102 != 0 {
            2
        } else {
            unsafe { sad_log(8, 4) };
            -1
        }
    } else if proto == 2 {
        unsafe { sad_rsn(entry, km, caps) }
    } else if proto == 3 {
        unsafe { sad_mixed(entry, km, caps, rsn_akm) }
    } else {
        -1
    };
    if mode != -1 {
        unsafe { ptr::write(entry.add(0x2e), mode as u8) };
    }
    if !unsafe { sad_element(parsed, 80) }.is_null() {
        unsafe { ptr::write(entry.add(0x48), 1) };
    }
    let phy = if unsafe { ptr::read(parsed.add(148)) } != 0 {
        8
    } else {
        let mut phy = 0u32;
        let rates = unsafe { sad_element(parsed, 40) };
        if !rates.is_null() {
            for index in 0..usize::from(unsafe { ptr::read(rates.add(1)) }) {
                let rate = unsafe { ptr::read(rates.add(index.wrapping_add(2))) };
                if rate == 0x82 {
                    phy |= 1;
                } else if rate & 0x7f == 12 {
                    phy |= 2;
                }
            }
        }
        if !unsafe { sad_element(parsed, 44) }.is_null() {
            phy |= 2;
        }
        if !unsafe { sad_element(parsed, 68) }.is_null() {
            phy |= 4;
        }
        phy
    };
    unsafe {
        sad_put_u32(entry, 0x4c, phy);
        ieee80211_regdomain_update_in_scan_external(entry, sad_element(parsed, 32));
        ptr::write(entry.add(0x5c), rx_flag as u8);
    }
    let table = unsafe { ic_pointer(0x1b4).cast::<u8>() };
    let callback = unsafe { ptr::read_unaligned(table.add(84).cast::<u32>()) };
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    if callback != 0 && unsafe { ptr::read(sta.add(0x140)) } != 5 {
        let ies_length = unsafe { ptr::read_unaligned(parsed.add(20).cast::<u32>()) };
        let receive: unsafe extern "C" fn(u8, *mut u8, usize, *mut u8, i8, u8, u64) -> c_int =
            unsafe { mem::transmute(callback as usize) };
        unsafe {
            let _ = receive(
                5,
                frame.add(24).cast_mut(),
                (ies_length as usize).wrapping_add(12),
                frame.add(10).cast_mut(),
                ptr::read(entry.add(0x2d).cast::<i8>()),
                ptr::read(entry.add(0x2b)),
                0,
            );
        }
    }
}

#[cfg(port_name = "scan_add_ssid.isra.0")]
#[unsafe(export_name = "scan_add_ssid.isra.0")]
pub unsafe extern "C" fn rust_scan_add_ssid(
    frame: *const u8,
    parsed: *const u8,
    rssi: c_int,
    rx_info: c_int,
    rx_flag: u32,
    ftm_responder: u32,
) {
    trace_entry!(rust_scan_add_ssid);
    let entry = unsafe { osi_wifi_zalloc(96) };
    if entry.is_null() {
        return;
    }
    unsafe {
        ptr::write_unaligned(entry.add(0x34).cast::<u32>(), 0);
        ptr::write_unaligned(entry.add(0x38).cast::<u32>(), 0);
    }
    let mesh = unsafe { ptr::read_unaligned(parsed.add(84).cast::<*const u8>()) };
    if unsafe { ic_u32(0x74) } != 0 && !mesh.is_null() {
        let mesh_ps = unsafe { ptr::read_unaligned(parsed.add(108).cast::<*const u8>()) };
        let ps_type = unsafe { ptr::read_volatile(&raw const g_mesh_init_ps_type) };
        if mesh_ps.is_null() == (ps_type == 0) {
            let copy = unsafe { osi_wifi_zalloc(62) };
            unsafe { ptr::write_unaligned(entry.add(0x34).cast::<*mut u8>(), copy) };
            if copy.is_null() {
                unsafe { free_bss_info_external(entry.cast()) };
                return;
            }
            unsafe { memcpy(copy.cast(), mesh.cast(), 62) };
            let assoc = unsafe { ptr::read_unaligned(parsed.add(104).cast::<*const u8>()) };
            if !assoc.is_null() {
                let assoc_copy = unsafe { osi_wifi_zalloc(13) };
                unsafe { ptr::write_unaligned(entry.add(0x38).cast::<*mut u8>(), assoc_copy) };
                if !assoc_copy.is_null() {
                    unsafe { memcpy(assoc_copy.cast(), assoc.cast(), 13) };
                }
            }
        }
    }
    let owe = unsafe { ptr::read_unaligned(parsed.add(128).cast::<*const u8>()) };
    if unsafe { nvs_u8(1045) } != 0 && !owe.is_null() {
        let mut opclass = 0u8;
        let mut channel = 0u8;
        if unsafe { scan_parse_owe_opclass_chan(owe, &raw mut opclass, &raw mut channel) } == 0 {
            unsafe { osi_free(entry.cast()) };
            return;
        }
        unsafe {
            ptr::write(entry.add(0x5f), opclass);
            ptr::write(entry.add(0x5e), channel);
            if channel != 0 {
                scan_add_owe_channel(channel);
            }
        }
    }
    unsafe {
        ptr::write(entry.add(0x3c), ptr::read(parsed.add(112)));
        ptr::write(entry.add(0x5d), ftm_responder as u8);
        scan_add_ssid_do(entry, frame, parsed, rssi, rx_info, rx_flag);
        osi_mutex(0x54, ptr::read(&raw const g_wifi_global_lock));
    }
    let head_slot = unsafe { (&raw mut g_ic).cast::<u8>().add(0x130) };
    let head = unsafe { ptr::read_unaligned(head_slot.cast::<*mut u8>()) };
    let mut previous: *mut u8 = ptr::null_mut();
    let mut current = head;
    let new_rssi = unsafe { ptr::read(entry.add(0x2d).cast::<i8>()) };
    while !current.is_null() && unsafe { ptr::read(current.add(0x2d).cast::<i8>()) } >= new_rssi {
        previous = current;
        current = unsafe { ptr::read_unaligned(current.cast::<*mut u8>()) };
    }
    unsafe {
        if previous.is_null() {
            ptr::write_unaligned(entry.cast::<*mut u8>(), head);
            if head.is_null() {
                ptr::write_unaligned(head_slot.add(4).cast::<*mut u8>(), entry);
            }
            ptr::write_unaligned(head_slot.cast::<*mut u8>(), entry);
        } else {
            ptr::write_unaligned(entry.cast::<*mut u8>(), current);
            if current.is_null() {
                ptr::write_unaligned(head_slot.add(4).cast::<*mut u8>(), entry);
            }
            ptr::write_unaligned(previous.cast::<*mut u8>(), entry);
        }
    }
    let limit = unsafe { ptr::read(scan_base().add(0x11a)) };
    let count = unsafe { ptr::read_volatile(&raw const scannum) };
    let head = unsafe { ptr::read_unaligned(head_slot.cast::<*mut u8>()) };
    let tail = unsafe { ptr::read_unaligned(head_slot.add(4).cast::<*mut u8>()) };
    if limit == 0 || count < u16::from(limit) || head.is_null() || tail.is_null() {
        unsafe { ptr::write_volatile(&raw mut scannum, count.wrapping_add(1)) };
    } else {
        unsafe {
            if head == tail {
                let next = ptr::read_unaligned(head.cast::<*mut u8>());
                ptr::write_unaligned(head_slot.cast::<*mut u8>(), next);
                if next.is_null() {
                    ptr::write_unaligned(head_slot.add(4).cast::<*mut u8>(), head_slot);
                }
            } else {
                let mut prior = head;
                while ptr::read_unaligned(prior.cast::<*mut u8>()) != tail {
                    prior = ptr::read_unaligned(prior.cast::<*mut u8>());
                }
                let next = ptr::read_unaligned(tail.cast::<*mut u8>());
                ptr::write_unaligned(prior.cast::<*mut u8>(), next);
                if next.is_null() {
                    ptr::write_unaligned(head_slot.add(4).cast::<*mut u8>(), prior);
                }
            }
            free_bss_info_external(tail.cast());
        }
    }
    unsafe { osi_mutex(0x58, ptr::read(&raw const g_wifi_global_lock)) };
}

#[cfg(port_name = "scan_set_max_offchan_duration")]
#[unsafe(export_name = "scan_set_max_offchan_duration")]
pub unsafe extern "C" fn rust_scan_set_max_offchan_duration(duration: u32) {
    trace_entry!(rust_scan_set_max_offchan_duration);
    if duration <= 4500 {
        unsafe { ptr::write_volatile(&raw mut s_current_max_scan_duration, duration) };
    }
}

#[cfg(port_name = "free_bss_info")]
#[unsafe(export_name = "free_bss_info")]
pub unsafe extern "C" fn rust_free_bss_info(entry: *mut c_void) {
    trace_entry!(rust_free_bss_info);
    if entry.is_null() {
        unsafe { wifi_log(1, 8, 4, c"bss is NULL".as_ptr().cast()) };
        return;
    }
    let bytes = entry.cast::<u8>();
    for offset in [52usize, 56] {
        let owned = unsafe { ptr::read_unaligned(bytes.add(offset).cast::<*mut c_void>()) };
        if !owned.is_null() {
            unsafe { osi_free(owned) };
        }
    }
    unsafe { osi_free(entry) };
}

#[cfg(port_name = "clear_bss_queue")]
#[unsafe(export_name = "clear_bss_queue")]
pub unsafe extern "C" fn rust_clear_bss_queue() {
    trace_entry!(rust_clear_bss_queue);
    unsafe {
        wifi_log(1, 8, 4, c"clear scan ap list".as_ptr().cast());
        osi_mutex(0x54, ptr::read(&raw const g_wifi_global_lock));
    }
    let head_slot = unsafe { (&raw mut g_ic).cast::<u8>().add(0x130) };
    loop {
        let entry = unsafe { ptr::read_unaligned(head_slot.cast::<*mut u8>()) };
        if entry.is_null() {
            break;
        }
        let next = unsafe { ptr::read_unaligned(entry.cast::<*mut u8>()) };
        unsafe { ptr::write_unaligned(head_slot.cast::<*mut u8>(), next) };
        if next.is_null() {
            unsafe { ptr::write_unaligned(head_slot.add(4).cast::<*mut u8>(), head_slot) };
        }
        unsafe { free_bss_info_external(entry.cast()) };
    }
    unsafe {
        ptr::write_volatile(&raw mut scannum, 0);
        osi_mutex(0x58, ptr::read(&raw const g_wifi_global_lock));
    }
}

#[cfg(port_name = "scan_set_pas_duration")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_set_pas_duration(duration: u32) {
    trace_entry!(scan_set_pas_duration);
    unsafe { ptr::write_unaligned(scan_base().add(0x38).cast::<u32>(), duration) };
}

#[cfg(port_name = "scan_enter_oper_channel")]
#[unsafe(export_name = "scan_enter_oper_channel")]
pub unsafe extern "C" fn rust_scan_enter_oper_channel(argument: *mut c_void) {
    trace_entry!(rust_scan_enter_oper_channel);
    unsafe { ieee80211_timer_process_external(7, 2, argument as usize as u32) };
}

#[cfg(port_name = "scan_inter_channel_timeout")]
#[unsafe(export_name = "scan_inter_channel_timeout")]
pub unsafe extern "C" fn rust_scan_inter_channel_timeout(argument: *mut c_void) {
    trace_entry!(rust_scan_inter_channel_timeout);
    unsafe { ieee80211_timer_process_external(7, 1, argument as usize as u32) };
}

#[cfg(port_name = "cannel_scan_connect_state")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cannel_scan_connect_state() {
    trace_entry!(cannel_scan_connect_state);
    let flags = unsafe { ic_u32(0x1c) };
    if flags & 0x4000 != 0 {
        unsafe { ic_write_u32(0x1c, flags & !0x4000) };
    }
}

#[cfg(port_name = "scan_enter_oper_channel_handler")]
#[unsafe(export_name = "scan_enter_oper_channel_handler")]
pub unsafe extern "C" fn rust_scan_enter_oper_channel_handler(_argument: u32, status: u32) {
    trace_entry!(rust_scan_enter_oper_channel_handler);
    if status == 4 {
        unsafe { wifi_log(1, 8, 4, c"scan is cancelled".as_ptr().cast()) };
    } else {
        unsafe { scan_next_channel() };
    }
}

#[cfg(port_name = "scan_add_bssid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_add_bssid(bssid: *const u8) {
    trace_entry!(scan_add_bssid);
    let scan = unsafe { scan_base() };
    unsafe {
        memcpy(scan.add(0x9c).cast(), bssid.cast(), 6);
        ptr::write(scan.add(0xa2), 1);
    }
}

#[cfg(port_name = "scan_connect_state")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_connect_state(argument: *const u32) {
    trace_entry!(scan_connect_state);
    let saved = unsafe { ptr::read(argument) };
    let result = unsafe { ppCheckTxIdle(1) };
    let flags = unsafe { ic_u32(0x1c) };
    if result == 0 {
        unsafe {
            ic_write_u32(0x1c, flags & !0x4000);
            let _ = scan_start_external(saved, 3, 0, 0);
        }
    } else {
        unsafe { ic_write_u32(0x1c, flags | 0x4000) };
    }
}

#[cfg(port_name = "scan_pm_channel_op_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_pm_channel_op_cb() {
    trace_entry!(scan_pm_channel_op_cb);
    let scan = unsafe { scan_base() };
    if unsafe { ptr::read(scan.add(0x46)) } & 1 == 0 {
        return;
    }
    unsafe {
        osi_timer(0xe4, scan.add(4).cast());
        osi_timer_arm(scan_base().add(4).cast(), 0, false);
    }
}

#[cfg(port_name = "scan_owe_pref_chan")]
#[unsafe(export_name = "scan_owe_pref_chan")]
pub unsafe extern "C" fn rust_scan_owe_pref_chan() -> c_int {
    trace_entry!(rust_scan_owe_pref_chan);
    let owe = unsafe { sta_get_owe_data() };
    if owe.is_null() {
        return 0;
    }
    let first_channel = unsafe { ptr::read(owe.add(84)) };
    let second_channel = unsafe { ptr::read(owe.add(85)) };
    let first = unsafe { chm_get_channel_index_external(first_channel) };
    let second = unsafe { chm_get_channel_index_external(second_channel) };
    if first_channel == 0 || first == 255 || second_channel == 0 || second == 255 {
        return 0;
    }
    match unsafe { ic_u8(0x2a1) } {
        1 => c_int::from(first < 14 && second < 14),
        2 => c_int::from(first >= 14 && second >= 14),
        _ => 1,
    }
}

#[cfg(port_name = "scan_parse_ht2040_coex")]
#[unsafe(export_name = "scan_parse_ht2040_coex")]
pub unsafe extern "C" fn rust_scan_parse_ht2040_coex(parsed: *const u8) -> c_int {
    trace_entry!(rust_scan_parse_ht2040_coex);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    let bss = unsafe { ptr::read_unaligned(sta.add(0xe4).cast::<*mut u8>()) };
    // Retail compares the whole 32-bit state word (`lw`), not its low byte.
    if bss.is_null() || unsafe { ptr::read_unaligned(sta.add(0x98).cast::<u32>()) } != 5 {
        return 0;
    }
    let htcap = unsafe { ptr::read_unaligned(parsed.add(68).cast::<*const u8>()) };
    let channel = unsafe { ptr::read(parsed.add(4)) };
    if htcap.is_null() {
        let old = unsafe { ptr::read_unaligned(bss.add(0x2e0).cast::<u32>()) };
        unsafe {
            ptr::write_unaligned(
                bss.add(0x2e0).cast::<u32>(),
                old | 1u32.rotate_left(channel.into()),
            );
            wifi_log(
                1,
                32,
                3,
                c"rx 11g in channel %d".as_ptr().cast(),
                u32::from(channel),
            );
        }
    } else if unsafe { ptr::read_unaligned(htcap.add(2).cast::<u16>()) } & 0x4000 != 0 {
        unsafe {
            wifi_log(
                1,
                32,
                3,
                c"rx 40M intolerant in chan %d".as_ptr().cast(),
                u32::from(channel),
            );
            let old = ptr::read_unaligned(bss.add(0x2e4).cast::<u32>());
            ptr::write_unaligned(bss.add(0x2e4).cast::<u32>(), old | 4);
        }
    }
    0
}

#[cfg(port_name = "wifi_sta_set_scan_default_params")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_sta_set_scan_default_params(params: *mut u8) -> c_int {
    trace_entry!(wifi_sta_set_scan_default_params);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    if unsafe { ptr::read((&raw const gScanStruct).add(0x46)) } & 1 != 0 {
        unsafe { wifi_log(1, 4, 1, c"sta is scanning, return error".as_ptr().cast()) };
        return 0x103;
    }
    if !sta.is_null() && unsafe { ptr::read(sta.add(0x140)) } == 1 {
        unsafe { wifi_log(1, 4, 1, c"sta is connecting, return error".as_ptr().cast()) };
        return 0x103;
    }
    let result = unsafe { scan_set_default_params_external(params) };
    let app = &raw const app_scan_params;
    unsafe {
        wifi_log(
            1,
            8,
            4,
            c"Set scan defaults in ms : min,max,passive,chan_dwell,max_offchan :(%u,%u,%u,%u,%u)"
                .as_ptr()
                .cast(),
            ptr::read_unaligned(app.cast::<u32>()),
            ptr::read_unaligned(app.add(4).cast::<u32>()),
            ptr::read_unaligned(app.add(8).cast::<u32>()),
            u32::from(ptr::read(app.add(12))),
            u32::from(ptr::read_unaligned(app.add(14).cast::<u16>())),
        );
    }
    result
}

#[cfg(port_name = "scan_set_default_params")]
#[unsafe(export_name = "scan_set_default_params")]
pub unsafe extern "C" fn rust_scan_set_default_params(params: *mut u8) -> c_int {
    trace_entry!(rust_scan_set_default_params);
    let mut active_max = unsafe { ptr::read_unaligned(params.add(4).cast::<u32>()) };
    if active_max == 0 {
        active_max = 120;
        unsafe { ptr::write_unaligned(params.add(4).cast::<u32>(), active_max) };
    } else if active_max > 1500 {
        return 0x102;
    }
    let active_min = unsafe { ptr::read_unaligned(params.cast::<u32>()) };
    if active_min != 0 && active_min > active_max {
        return 0x102;
    }
    let mut passive = unsafe { ptr::read_unaligned(params.add(8).cast::<u32>()) };
    if passive == 0 {
        passive = 360;
        unsafe { ptr::write_unaligned(params.add(8).cast::<u32>(), passive) };
    } else if passive > 1500 {
        return 0x102;
    }
    let mut dwell = unsafe { ptr::read(params.add(12)) };
    if dwell == 0 {
        dwell = 30;
        unsafe { ptr::write(params.add(12), dwell) };
    } else if dwell.wrapping_sub(30) > 120 {
        return 0x102;
    }
    let offchan = unsafe { ptr::read_unaligned(params.add(14).cast::<u16>()) };
    if offchan > 4500 {
        return 0x102;
    }
    let app = &raw mut app_scan_params;
    unsafe {
        ptr::write_unaligned(app.cast::<u32>(), active_min);
        ptr::write_unaligned(app.add(4).cast::<u32>(), active_max);
        ptr::write_unaligned(app.add(8).cast::<u32>(), passive);
        ptr::write(app.add(12), dwell);
        ptr::write_unaligned(app.add(14).cast::<u16>(), offchan);
        scan_set_max_offchan_duration_external(u32::from(offchan));
        scan_set_global_scan_times();
    }
    0
}

#[cfg(port_name = "scan_set_global_scan_times.constprop.0")]
core::arch::global_asm!(
    ".globl scan_set_global_scan_times",
    ".set scan_set_global_scan_times, scan_set_global_scan_times.constprop.0",
);

#[cfg(port_name = "scan_set_global_scan_times.constprop.0")]
#[unsafe(export_name = "scan_set_global_scan_times.constprop.0")]
pub unsafe extern "C" fn rust_scan_set_global_scan_times() {
    trace_entry!(rust_scan_set_global_scan_times);
    let app = &raw const app_scan_params;
    let scan = unsafe { scan_base() };
    unsafe {
        ptr::write_unaligned(
            scan.add(0x30).cast::<u32>(),
            ptr::read_unaligned(app.add(4).cast::<u32>()),
        );
        ptr::write_unaligned(
            scan.add(0x34).cast::<u32>(),
            ptr::read_unaligned(app.cast::<u32>()),
        );
        ptr::write_unaligned(
            scan.add(0x38).cast::<u32>(),
            ptr::read_unaligned(app.add(8).cast::<u32>()),
        );
        ptr::write(scan.add(0x118), ptr::read(app.add(12)));
    }
}

#[cfg(port_name = "scan_parse_owe_opclass_chan.constprop.0.isra.0")]
core::arch::global_asm!(
    ".globl scan_parse_owe_opclass_chan",
    ".set scan_parse_owe_opclass_chan, scan_parse_owe_opclass_chan.constprop.0.isra.0",
);

#[cfg(port_name = "scan_parse_owe_opclass_chan.constprop.0.isra.0")]
#[unsafe(export_name = "scan_parse_owe_opclass_chan.constprop.0.isra.0")]
pub unsafe extern "C" fn rust_scan_parse_owe_opclass_chan(
    ie: *const u8,
    opclass: *mut u8,
    channel: *mut u8,
) -> c_int {
    trace_entry!(rust_scan_parse_owe_opclass_chan);
    if unsafe { nvs_u8(1045) } == 0 || ie.is_null() {
        return 0;
    }
    let length = c_int::from(unsafe { ptr::read(ie.add(1)) });
    if length <= 10 {
        return 0;
    }
    let ssid_length = c_int::from(unsafe { ptr::read(ie.add(12)) });
    if length <= ssid_length + 10 {
        return 0;
    }
    let remaining = length - ssid_length - 11;
    if remaining == 1 {
        return 0;
    }
    let (parsed_opclass, parsed_channel) = if remaining == 2 {
        unsafe {
            (
                ptr::read(ie.add(13 + ssid_length as usize)),
                ptr::read(ie.add(14 + ssid_length as usize)),
            )
        }
    } else {
        (0, 0)
    };
    unsafe {
        ptr::write(opclass, parsed_opclass);
        ptr::write(channel, parsed_channel);
    }
    1
}

#[cfg(port_name = "scan_op_start")]
#[unsafe(export_name = "scan_op_start")]
pub unsafe extern "C" fn rust_scan_op_start(operation: *const u8, argument: u32) {
    trace_entry!(rust_scan_op_start);
    let scan = unsafe { scan_base() };
    let state = (unsafe { ptr::read(scan.add(0x46)) } & !8) | 2;
    unsafe {
        ptr::write(scan.add(0x46), state);
        wifi_log(
            1,
            8,
            5,
            c"scan operation: state=0x%x, chan<%d,%d>, arg=%p, status=%d"
                .as_ptr()
                .cast(),
            u32::from(state),
            u32::from(ptr::read(operation)),
            u32::from(ptr::read(operation.add(1))),
            operation,
            argument,
        );
    }
    let channel = unsafe { ptr::read(operation) };
    let info = unsafe { chm_get_chan_info_external(channel) };
    if info.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_scan.c".as_ptr(),
                611u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let flags = unsafe { ic_u8(0x2f5) };
    if flags & 2 != 0 {
        unsafe { ic_write_u8(0x2f5, flags | 4) };
    }
    let kind = unsafe { ptr::read_unaligned(scan_base().cast::<u32>()) };
    unsafe { ptr::write(scan_base().add(0x9a), ((kind >> 13) & 1) as u8) };
    let channel_flags = unsafe { ptr::read_unaligned(info.add(8).cast::<u32>()) };
    if kind & 0x4000 != 0
        || channel_flags & 0x200 != 0
        || unsafe { ieee80211_regdomain_is_active_scan_external(u32::from(channel)) } == 0
    {
        unsafe { wifi_log(1, 8, 5, c"passive scan, listen only".as_ptr().cast()) };
        return;
    }
    unsafe {
        let _ = scan_send_probe_external();
    }
}

#[cfg(port_name = "scan_start_handler")]
#[unsafe(export_name = "scan_start_handler")]
pub unsafe extern "C" fn rust_scan_start_handler(_argument: u32, status: u32) {
    trace_entry!(rust_scan_start_handler);
    if status == 4 {
        unsafe { wifi_log(1, 8, 4, c"scan is cancelled".as_ptr().cast()) };
        return;
    }
    let scan = unsafe { scan_base() };
    if unsafe { ptr::read(scan.add(0x46)) } & 1 == 0 {
        unsafe { wifi_log(1, 8, 4, c"scan is already cancelled".as_ptr().cast()) };
        return;
    }
    unsafe {
        wifi_log(1, 12, 4, c"filter: set rx policy=%d".as_ptr().cast(), 3u32);
        wifi_set_rx_policy_external(3);
    }
    let kind = unsafe { ptr::read_unaligned(scan.cast::<u32>()) };
    if kind & 0x1000 == 0 {
        let index = if kind & (0x40000 | 0x100) != 0 {
            0
        } else {
            unsafe { chm_get_channel_index_external(ptr::read(scan.add(0x9b))) as u8 }
        };
        unsafe { ptr::write(scan.add(0x45), index) };
    }
    unsafe { clear_bss_queue_external() };
    let scan = unsafe { scan_base() };
    let now = unsafe { ptr::read_volatile(0x6003_5000usize as *const u32) };
    unsafe {
        wifi_log(
            1,
            8,
            4,
            c"start scan: type=0x%x, priority=%d, cb=%p, arg=%p, ss_state=0x%x, time=%d, index=%d"
                .as_ptr()
                .cast(),
            ptr::read_unaligned(scan.cast::<u32>()),
            u32::from(ptr::read(scan.add(0x44))),
            ptr::read_unaligned(scan.add(0x3c).cast::<u32>()),
            ptr::read_unaligned(scan.add(0x40).cast::<u32>()),
            u32::from(ptr::read(scan.add(0x46))),
            now,
            u32::from(ptr::read(scan.add(0x45))),
        );
    }
    let manager = unsafe { ic_pointer(0).cast::<u32>() };
    let state = unsafe { ptr::read_unaligned(manager) };
    if state & 2 != 0 {
        unsafe { scan_inter_channel_timeout_process_external(0) };
    } else {
        unsafe {
            wifi_log(
                1,
                8,
                2,
                c"scan not start, cnx_state=%d".as_ptr().cast(),
                state,
            )
        };
    }
}

#[cfg(port_name = "scan_bitmap_to_channel_list")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_bitmap_to_channel_list(
    mut bitmap_2g: u32,
    mut bitmap_5g: u32,
) -> c_int {
    trace_entry!(scan_bitmap_to_channel_list);
    match unsafe { ic_u8(0x2a1) } {
        1 => {
            if bitmap_2g == 0 {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        2,
                        c"2G channel bitmap is 0 in 2G band,  channel bitmap does not take effect"
                            .as_ptr()
                            .cast(),
                    )
                };
                return -1;
            }
            if bitmap_5g != 0 {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        2,
                        c"In 2G band, 5G channel bitmap does not take effect"
                            .as_ptr()
                            .cast(),
                    )
                };
                bitmap_5g = 0;
            }
        }
        2 => {
            if bitmap_5g == 0 {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        2,
                        c"5G channel bitmap is 0 in 5G band,  channel bitmap does not take effect"
                            .as_ptr()
                            .cast(),
                    )
                };
                return -1;
            }
            if bitmap_2g != 0 {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        2,
                        c"In 5G band, 2G channel bitmap does not take effect"
                            .as_ptr()
                            .cast(),
                    )
                };
                bitmap_2g = 0;
            }
        }
        _ => {
            if bitmap_2g == 0 {
                bitmap_2g = 0x7ffe;
            }
            if bitmap_5g == 0 {
                bitmap_5g = 0x1fff_fffe;
            }
            if bitmap_2g & 1 != 0 {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        2,
                        c"skip all 2G channels in bandmode Auto when scanning"
                            .as_ptr()
                            .cast(),
                    )
                };
                bitmap_2g = 0;
            }
            if bitmap_5g & 1 != 0 {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        2,
                        c"skip all 5G channels in bandmode Auto when scanning"
                            .as_ptr()
                            .cast(),
                    )
                };
                bitmap_5g = 0;
            }
        }
    }
    if bitmap_2g & 0xffff_8001 != 0 {
        unsafe {
            wifi_log(
                1,
                4,
                1,
                c"2g bitmap contains only invalid channels= 0x%x"
                    .as_ptr()
                    .cast(),
                bitmap_2g,
            )
        };
        return -1;
    }
    if bitmap_5g & 0xe000_0001 != 0 {
        unsafe {
            wifi_log(
                1,
                4,
                1,
                c"5g bitmap contains only invalid channels= 0x%lx"
                    .as_ptr()
                    .cast(),
                bitmap_5g,
            )
        };
        return -1;
    }
    let scan = unsafe { scan_base() };
    let channels = unsafe { ptr::read_unaligned(scan.add(0x4c).cast::<*mut u8>()) };
    let mut count = 0usize;
    for bit in 1..=14u32 {
        if bitmap_2g & (1 << bit) != 0 {
            unsafe { ptr::write(channels.add(count), bit as u8) };
            count = count.wrapping_add(1);
        }
    }
    for bit in 1..=28u32 {
        if bitmap_5g & (1 << bit) != 0 {
            let mut channel = 36 + 4 * (bit - 1);
            if bit >= 21 {
                channel = channel.wrapping_add(33);
            } else if bit >= 9 {
                channel = channel.wrapping_add(32);
            }
            unsafe { ptr::write(channels.add(count), channel as u8) };
            count = count.wrapping_add(1);
        }
    }
    unsafe { ptr::write(scan.add(0x48), count as u8) };
    0
}

#[cfg(port_name = "scan_done")]
#[unsafe(export_name = "scan_done")]
pub unsafe extern "C" fn rust_scan_done(reason: u32, status: u32) {
    trace_entry!(rust_scan_done);
    let scan = unsafe { scan_base() };
    let callback = unsafe { ptr::read_unaligned(scan.add(0x3c).cast::<u32>()) };
    if unsafe { ic_pointer(0x10) }.is_null() {
        unsafe { wifi_log(1, 8, 4, c"sta is null".as_ptr().cast()) };
        return;
    }
    unsafe {
        if pm_offchan_is_waiting() != 0 {
            pm_offchan_execute_ready_cb(4);
        }
        chm_return_home_channel_external();
        scan_flush_all_tx_buf_external(1);
        chm_release_lock_external();
    }
    let scan = unsafe { scan_base() };
    let state = unsafe { ptr::read(scan.add(0x46)) };
    unsafe {
        ptr::write(scan.add(0x47), 0);
        ptr::write_unaligned(scan.cast::<u32>(), 0);
        ptr::write(scan.add(0x46), state & !(1 | 4));
        ptr::write(scan.add(0x44), 2);
        ic_write_u8(0x2f6, 0);
        ptr::write(scan.add(0xa3), 0);
        ptr::write(scan.add(0x11a), 0);
        ptr::write(scan.add(0x119), 0);
        osi_timer(0xe4, scan.add(4).cast());
        osi_timer(0xe4, scan_base().add(0x18).cast());
        ptr::write_unaligned(scan_base().add(0x3c).cast::<u32>(), 0);
        wifi_log(1, 12, 4, c"filter: set rx policy=%d".as_ptr().cast(), 4u32);
        wifi_set_rx_policy_external(4);
        let _ = scan_build_chan_list_external(256, 20);
        scan_set_global_scan_times();
        osi_mutex(0x54, ptr::read(&raw const g_wifi_global_lock));
        let id = ptr::read_unaligned(scan_base().add(0x114).cast::<u32>());
        ptr::write_unaligned(scan_base().add(0x114).cast::<u32>(), id | 128);
        osi_mutex(0x58, ptr::read(&raw const g_wifi_global_lock));
        scan_reset_offchan_duration_external();
    }
    let now = unsafe { ptr::read_volatile(0x6003_5000usize as *const u32) };
    let scan = unsafe { scan_base() };
    unsafe {
        wifi_log(
            1,
            8,
            5,
            c"scan_done: arg=%p, status=%d, cur_time=%d, scan_id=%d, scan state=%x"
                .as_ptr()
                .cast(),
            reason,
            status,
            now,
            ptr::read_unaligned(scan.add(0x114).cast::<u32>()),
            u32::from(ptr::read(scan.add(0x46))),
        );
        if ic_u32(0x74) == 0 {
            pm_on_channel();
        }
        wifi_gpio_debug(15, 1);
    }
    if callback != 0 {
        let mut argument = unsafe { ptr::read_unaligned(scan_base().add(0x40).cast::<u32>()) };
        let queue = unsafe { (&raw const g_ic).cast::<u8>().add(0x130) as usize as u32 };
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"call scan_done cb, arg=%p".as_ptr().cast(),
                argument,
            )
        };
        if argument == queue {
            argument = unsafe { ptr::read_unaligned(argument as usize as *const u32) };
        }
        let done: unsafe extern "C" fn(u32, u32) = unsafe { mem::transmute(callback as usize) };
        unsafe {
            done(argument, status);
            clear_bss_queue_external();
            if ptr::read_volatile(&raw const connect_scan_flag) == 1 && status == 0 {
                ptr::write_volatile(&raw mut connect_scan_flag, 0);
            }
        }
    } else {
        #[repr(C)]
        struct ScanDoneEvent {
            status: u32,
            number: u8,
            scan_id: u8,
        }
        let mut event = mem::MaybeUninit::<ScanDoneEvent>::uninit();
        let event_pointer = event.as_mut_ptr();
        unsafe {
            wifi_scan_restore_random_mac();
            wifi_log(
                1,
                8,
                4,
                c"Send scan done event: status=%d, apnum=%d".as_ptr().cast(),
                status,
                u32::from(ptr::read_volatile(&raw const scannum)),
            );
            ptr::addr_of_mut!((*event_pointer).status).write(status);
            ptr::addr_of_mut!((*event_pointer).number)
                .write(ptr::read_volatile(&raw const scannum) as u8);
            ptr::addr_of_mut!((*event_pointer).scan_id).write(ptr::read(scan_base().add(0x114)));
            let _ = wifi_event_post_external(1, event_pointer.cast(), 8);
        }
    }
}

#[cfg(port_name = "scan_next_channel")]
#[unsafe(export_name = "scan_next_channel")]
pub unsafe extern "C" fn rust_scan_next_channel() {
    trace_entry!(rust_scan_next_channel);
    let mut preferred = unsafe { ptr::read(scan_base().add(0x9b)) };
    if preferred == 255 {
        preferred = 0;
    }
    let channel = loop {
        let scan = unsafe { scan_base() };
        let index = unsafe { ptr::read(scan.add(0x45)) };
        if index >= unsafe { ptr::read(scan.add(0x48)) } {
            break 255;
        }
        let list = unsafe { ptr::read_unaligned(scan.add(0x4c).cast::<*mut u8>()) };
        let channel = unsafe { ptr::read(list.add(index as usize)) };
        let mut accept =
            unsafe { ieee80211_regdomain_chan_in_range_external(u32::from(channel)) } != 0;
        let info = if accept {
            unsafe { chm_get_chan_info_external(channel) }
        } else {
            ptr::null_mut()
        };
        if accept && info.is_null() {
            unsafe {
                wifi_log(
                    1,
                    2048,
                    1,
                    c"%s %d\n".as_ptr().cast(),
                    c"ieee80211_scan.c".as_ptr(),
                    1463u32,
                )
            };
            loop {
                core::hint::spin_loop();
            }
        }
        let kind = unsafe { ptr::read_unaligned(scan.cast::<u32>()) };
        if accept {
            accept = unsafe { ptr::read_unaligned(info.add(8).cast::<u32>()) } & 3 == 3;
        }
        if accept && kind & 0x800 != 0 {
            accept = unsafe { ptr::read(chm_get_home_channel_external()) } != channel;
        }
        if accept && kind & 0x8000 != 0 {
            accept = channel == preferred;
        }
        if accept && kind & 0x10000 != 0 {
            accept = unsafe { ptr::read_unaligned(info.add(8).cast::<u32>()) } & 0x200 == 0;
        }
        unsafe { ptr::write(scan.add(0x45), index.wrapping_add(1)) };
        if accept {
            break channel;
        }
    };
    if channel == 255 {
        unsafe { scan_done(0, 0) };
        return;
    }
    let mut channel_argument = [0u32; 1];
    channel_argument[0] = u32::from(channel);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    if sta.is_null() {
        unsafe { wifi_log(1, 8, 2, c"scan: sta is null".as_ptr().cast()) };
        return;
    }
    let scan = unsafe { scan_base() };
    let kind = unsafe { ptr::read_unaligned(scan.cast::<u32>()) };
    let passive = unsafe { ptr::read_unaligned(scan.add(0x38).cast::<u32>()) };
    let (mut minimum, mut maximum) = if kind & 0x4000 != 0
        || unsafe { ieee80211_regdomain_is_active_scan_external(u32::from(channel)) } == 0
    {
        (passive, passive)
    } else {
        unsafe {
            (
                ptr::read_unaligned(scan.add(0x34).cast::<u32>()),
                ptr::read_unaligned(scan.add(0x30).cast::<u32>()),
            )
        }
    };
    if unsafe { ptr::read(sta.add(0x140)) } == 5 && passive == maximum {
        let active_max = unsafe { ptr::read_unaligned(scan.add(0x30).cast::<u32>()) };
        if active_max < maximum {
            unsafe {
                wifi_log(
                    1,
                    8,
                    4,
                    c"reduce passive scan %d -> %d (connected)".as_ptr().cast(),
                    maximum,
                    120u32,
                )
            };
            maximum = 120;
            minimum = unsafe { ptr::read_unaligned(scan.add(0x34).cast::<u32>()) };
        }
    }
    let state = unsafe { ptr::read(scan.add(0x46)) } | 8;
    unsafe {
        ptr::write(scan.add(0x46), state);
        ptr::write((&raw mut s_ch).cast::<u8>(), channel);
        ptr::write((&raw mut s_ch).cast::<u8>().add(1), 0);
        wifi_log(
            1,
            8,
            4,
            c"perform scan: ss_state=0x%x, chan<%d,%d>, dur<%d,%d>"
                .as_ptr()
                .cast(),
            u32::from(state),
            u32::from(channel),
            0u32,
            minimum,
            maximum,
        );
        wifi_gpio_debug(14, 2);
        pm_on_coex_schm_status_config(1);
    }
    let mut duration = maximum;
    let coex: unsafe extern "C" fn() -> u32 = unsafe { mem::transmute(osi_function(0x190)) };
    if unsafe { coex() } != 0 {
        unsafe { pm_on_coex_schm_process_restart() };
        minimum = 0;
        let period: unsafe extern "C" fn() -> u8 = unsafe { mem::transmute(osi_function(0x1bc)) };
        duration = u32::from(unsafe { period() }) * 10;
        if maximum > 120 {
            duration = maximum.wrapping_mul(duration) / 120;
        }
    }
    unsafe {
        ptr::write_volatile(&raw mut s_current_channel_duration, duration);
        let _ = chm_start_op_external(
            channel_argument.as_ptr().cast(),
            minimum,
            duration,
            scan_op_start as *const (),
            scan_op_end as *const (),
            (&raw mut s_ch).cast(),
        );
    }
}

#[cfg(port_name = "scan_op_end")]
#[unsafe(export_name = "scan_op_end")]
pub unsafe extern "C" fn rust_scan_op_end(operation: u32, status: u32) {
    trace_entry!(rust_scan_op_end);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    unsafe {
        wifi_log(
            1,
            8,
            4,
            c"scan end: arg=%p, status=%d, ss_state=0x%x"
                .as_ptr()
                .cast(),
            operation,
            status,
            u32::from(ptr::read(scan_base().add(0x46))),
        )
    };
    let pm_open = unsafe { pm_is_open() };
    unsafe { pm_on_coex_schm_status_config((pm_open as u32) << 2) };
    let coex: unsafe extern "C" fn() -> u32 = unsafe { mem::transmute(osi_function(0x190)) };
    if unsafe { coex() } != 0 && pm_open == 0 {
        unsafe { pm_on_coex_schm_process_restart() };
    }
    let scan = unsafe { scan_base() };
    let state = unsafe { ptr::read(scan.add(0x46)) };
    if state & 8 != 0 {
        unsafe { ptr::write(scan.add(0x46), state & !8) };
    } else if state & 2 != 0 {
        unsafe { ptr::write(scan.add(0x46), state & !2) };
    }
    if unsafe { nvs_u8(860) } == 0 && unsafe { ptr::read(scan.add(0x47)) } == 0 {
        let mut finish = false;
        if unsafe { ptr::read(scan.add(0x46)) } & 4 != 0 {
            finish = !(unsafe { nvs_u8(1045) } != 0 && matches!(unsafe { nvs_u8(863) }, 0 | 9));
        }
        let owe = unsafe { sta_get_owe_data() };
        if !owe.is_null() {
            let owe_done = unsafe { ic_u8(0x2f5) } & 4 != 0
                && unsafe { check_bss_queue(owe.add(78)) } != 0
                && !unsafe { cnx_rc_search(owe.add(72)) }.is_null();
            let matched = unsafe { ic_u8(0x2f6) } == 0
                && unsafe { ptr::read(scan_base().add(0x46)) } & 4 != 0;
            if owe_done || matched {
                unsafe { ic_write_u8(0x2f5, 0) };
                finish = true;
            }
        }
        if finish {
            unsafe {
                wifi_log(
                    1,
                    8,
                    4,
                    c"find first mathched ssid, scan done".as_ptr().cast(),
                );
                scan_done(0, 0);
            }
            return;
        }
    }
    let scan = unsafe { scan_base() };
    if status != 0 {
        unsafe {
            osi_timer(0xe4, scan.add(4).cast());
            ptr::write(scan.add(0x46), ptr::read(scan.add(0x46)) & !4);
            wifi_log(
                1,
                8,
                4,
                c"stop scan timer and scan, ss_state=0x%x".as_ptr().cast(),
                u32::from(ptr::read(scan.add(0x46))),
            );
            scan_done(0, 1);
        }
        return;
    }
    let kind = unsafe { ptr::read_unaligned(scan.cast::<u32>()) };
    if kind & (0x40000 | 0x100) == 0 {
        unsafe {
            if kind & 0x200 == 0 {
                osi_timer(0xe4, scan.add(4).cast());
            }
            wifi_log(1, 8, 5, c"hint scan, stop scan".as_ptr().cast());
            scan_done(0, 0);
        }
        return;
    }
    unsafe { osi_timer(0xe4, scan.add(4).cast()) };
    let cumulative = unsafe { ptr::read_volatile(&raw const s_current_scan_duration) }
        .wrapping_add(unsafe { ptr::read_volatile(&raw const s_current_channel_duration) });
    unsafe { ptr::write_volatile(&raw mut s_current_scan_duration, cumulative) };
    let return_home = unsafe { pm_is_force_return_home_chan() } != 0
        || cumulative >= unsafe { ptr::read_volatile(&raw const s_max_scan_duration) };
    let mut go_home = true;
    if unsafe { ic_pointer(0x14) }.is_null() {
        if unsafe { coex() } != 0
            && unsafe { pm_is_force_return_home_chan() } == 0
            && unsafe { ptr::read(scan_base().add(0x119)) } == 0
        {
            go_home = false;
        } else if sta.is_null() || unsafe { ptr::read_unaligned(sta.add(0xe4).cast::<u32>()) } == 0
        {
            go_home = false;
        }
    }
    let scan = unsafe { scan_base() };
    let dwell = if unsafe { ptr::read_unaligned(scan.cast::<u32>()) } & 0x4000 != 0 {
        unsafe { ptr::read_unaligned(scan.add(0x38).cast::<u32>()) }
    } else {
        unsafe { ptr::read_unaligned(scan.add(0x30).cast::<u32>()) }
    };
    if dwell <= 30 || !return_home {
        go_home = false;
    }
    if !go_home {
        unsafe {
            sta_reset_beacon_timeout();
            scan_next_channel();
        }
        return;
    }
    let mut home_delay = u32::from(unsafe { ptr::read(scan.add(0x118)) });
    if unsafe { coex() } != 0 && pm_open != 0 {
        let get_time: unsafe extern "C" fn() -> i64 =
            unsafe { mem::transmute(osi_function(0x108)) };
        let now = unsafe { get_time() } as u64;
        if unsafe { pm_is_force_return_home_chan() } != 0 {
            unsafe {
                pm_coex_customized_wifi_time_slice(now as u32, (now >> 32) as u32, 50_000, 0)
            };
            home_delay = 50;
        } else if unsafe { ptr::read(scan_base().add(0x119)) } != 0
            || !unsafe { ic_pointer(0x14) }.is_null()
        {
            unsafe { pm_coex_update_wifi_time_slice_state(now as u32, (now >> 32) as u32, 1) };
        }
    }
    unsafe {
        ptr::write_volatile(&raw mut s_current_scan_duration, 0);
        chm_return_home_channel_external();
        wifi_log(1, 8, 5, c"start scan timer".as_ptr().cast());
        pm_on_channel();
        osi_timer_arm(scan_base().add(0x18).cast(), home_delay, false);
        scan_flush_all_tx_buf_external(1);
    }
}

#[cfg(port_name = "scan_pm_offchan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_pm_offchan(callback: *const ()) -> c_int {
    trace_entry!(scan_pm_offchan);
    let call: unsafe extern "C" fn(u32, u32) = unsafe { mem::transmute(callback) };
    if unsafe { ic_u32(0x74) } != 0 {
        unsafe { call(0, 0) };
        return 0;
    }
    let result = unsafe { pm_offchan_ready_or_defer(callback, 0) };
    if result == 0 {
        unsafe { call(0, 0) };
    } else if result == 2 {
        unsafe {
            wifi_log(
                1,
                8,
                2,
                c"scan: failed to change power status".as_ptr().cast(),
            )
        };
        return -1;
    }
    0
}

#[cfg(port_name = "scan_remove_bssid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_remove_bssid() {
    trace_entry!(scan_remove_bssid);
    unsafe { ptr::write_volatile(scan_base().add(0xa2), 0) };
}

#[cfg(port_name = "scan_remove_probe_ssid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_remove_probe_ssid(index: u32) {
    trace_entry!(scan_remove_probe_ssid);
    if index > 2 {
        return;
    }
    let scan = unsafe { scan_base() };
    unsafe {
        ptr::write_volatile(scan.add(0x98 + index as usize), 0);
        ptr::write_volatile(scan.add(0x50 + index as usize * 36).cast::<u32>(), 0);
    }
}

#[cfg(port_name = "scan_reset_cipher_and_akm")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_reset_cipher_and_akm() {
    trace_entry!(scan_reset_cipher_and_akm);
    unsafe {
        ic_write_u16(0x290, 0);
        ic_write_u16(0x1fc, 257);
        ic_write_u8(0x1fe, 0);
        ic_write_u8(0x200, 0);
        ic_write_u16(0x204, 0);
        ic_write_u8(0x206, 0);
    }
}

#[cfg(port_name = "scan_reset_default_app_params")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_reset_default_app_params() {
    trace_entry!(scan_reset_default_app_params);
    let params = &raw mut app_scan_params;
    unsafe {
        ptr::write_unaligned(params.cast::<u32>(), 0);
        ptr::write_unaligned(params.add(4).cast::<u32>(), 120);
        ptr::write_unaligned(params.add(8).cast::<u32>(), 360);
        ptr::write(params.add(12), 30);
        ptr::write_unaligned(params.add(14).cast::<u16>(), 0);
        ptr::write_volatile(&raw mut s_current_max_scan_duration, 0);
        scan_set_global_scan_times();
        wifi_log(
            1,
            8,
            4,
            c"Reset scan defaults in ms : min,max,passive,chan_dwell,max_offchan :(%u,%u,%u,%u,%u)"
                .as_ptr()
                .cast(),
            0u32,
            120u32,
            360u32,
            30u32,
            0u32,
        );
    }
}

#[cfg(port_name = "scan_reset_offchan_duration")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_reset_offchan_duration() {
    trace_entry!(scan_reset_offchan_duration);
    unsafe {
        ptr::write_volatile(&raw mut s_current_scan_duration, 0);
        let duration = ptr::read_volatile(&raw const s_current_max_scan_duration);
        ptr::write_volatile(
            &raw mut s_max_scan_duration,
            if duration != 0 { duration } else { 120 },
        );
        ptr::write_volatile(&raw mut s_current_channel_duration, 0);
    }
}

#[cfg(port_name = "scan_set_current_scan_times")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_set_current_scan_times(times: *const u32, home: u8) {
    trace_entry!(scan_set_current_scan_times);
    let requested_max = unsafe { ptr::read(times.add(1)) };
    let requested_min = unsafe { ptr::read(times) };
    let params = &raw const app_scan_params;
    let mut max_time = unsafe { ptr::read_unaligned(params.add(4).cast::<u32>()) };
    let passive = unsafe { ptr::read(times.add(2)) };
    let mut min_time = unsafe { ptr::read_unaligned(params.cast::<u32>()) };
    if requested_max != 0 {
        max_time = requested_max.min(1500);
    }
    if requested_min != 0 {
        if requested_min < max_time {
            min_time = requested_min;
        } else if requested_min > 1500 && requested_max == 1500 {
            min_time = 1500;
        }
    }
    let scan = unsafe { scan_base() };
    unsafe {
        ptr::write_unaligned(scan.add(0x30).cast::<u32>(), max_time);
        ptr::write_unaligned(scan.add(0x34).cast::<u32>(), min_time);
        if passive != 0 {
            ptr::write_unaligned(scan.add(0x38).cast::<u32>(), passive.min(1500));
        }
        if home >= 30 {
            ptr::write(scan.add(0x118), home.min(150));
        }
    }
}

#[cfg(port_name = "scan_set_desChan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_set_desChan(channel: u8) {
    trace_entry!(scan_set_desChan);
    unsafe { ptr::write_volatile(scan_base().add(0x9b), channel) };
}

#[cfg(all(port_name = "scan_check_hidden", rust_trace))]
static mut SCAN_CHECK_HIDDEN_CALLS: u32 = 0;

#[cfg(port_name = "scan_check_hidden")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_check_hidden(element: *const u8) -> c_int {
    trace_entry!(scan_check_hidden);
    #[cfg(rust_trace)]
    {
        let calls = &raw mut SCAN_CHECK_HIDDEN_CALLS;
        unsafe { ptr::write_volatile(calls, ptr::read_volatile(calls).wrapping_add(1)) };
    }
    let length = usize::from(unsafe { ptr::read(element.add(1)) });
    for index in 0..length {
        if unsafe { ptr::read(element.add(2 + index)) } != 0 {
            return 0;
        }
    }
    1
}

#[cfg(all(port_name = "scan_check_hidden", rust_trace))]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_check_hidden_call_count() -> u32 {
    unsafe { ptr::read_volatile(&raw const SCAN_CHECK_HIDDEN_CALLS) }
}

#[cfg(port_name = "scan_get_apnum")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_get_apnum() -> u16 {
    trace_entry!(scan_get_apnum);
    unsafe { ptr::read_volatile(&raw const scannum) }
}

#[cfg(all(port_name = "check_bss_queue", rust_trace))]
static mut CHECK_BSS_QUEUE_CALLS: u32 = 0;

#[cfg(port_name = "check_bss_queue")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn check_bss_queue(bssid: *const u8) -> c_int {
    trace_entry!(check_bss_queue);
    #[cfg(rust_trace)]
    {
        let calls = &raw mut CHECK_BSS_QUEUE_CALLS;
        unsafe { ptr::write_volatile(calls, ptr::read_volatile(calls).wrapping_add(1)) };
    }
    let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
    unsafe { osi_mutex(0x54, lock) };
    let mut entry = unsafe { ptr::read_unaligned((&raw const g_ic).cast::<u8>().add(0x130).cast::<*mut u8>()) };
    while !entry.is_null() {
        let mut equal = true;
        for index in 0..6 {
            if unsafe { ptr::read(entry.add(4 + index)) != ptr::read(bssid.add(index)) } {
                equal = false;
                break;
            }
        }
        if equal {
            unsafe { osi_mutex(0x58, lock) };
            return 1;
        }
        entry = unsafe { ptr::read_unaligned(entry.cast::<*mut u8>()) };
    }
    unsafe { osi_mutex(0x58, lock) };
    0
}

#[cfg(all(port_name = "check_bss_queue", rust_trace))]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn check_bss_queue_call_count() -> u32 {
    unsafe { ptr::read_volatile(&raw const CHECK_BSS_QUEUE_CALLS) }
}

#[cfg(port_name = "scan_set_scan_id")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_set_scan_id(scan_id: u32) {
    trace_entry!(scan_set_scan_id);
    unsafe {
        osi_mutex(0x54, ptr::read(&raw const g_wifi_global_lock));
        ptr::write_volatile(scan_base().add(0x114).cast::<u32>(), scan_id);
        osi_mutex(0x58, ptr::read(&raw const g_wifi_global_lock));
        wifi_log(
            1,
            8,
            5,
            c"set_scan_id=%d".as_ptr().cast(),
            ptr::read_volatile(scan_base().add(0x114).cast::<u32>()),
        );
    }
}

#[cfg(port_name = "scan_update_scan_history")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_update_scan_history(
    ssid: *const u8,
    channel: u8,
    length: u32,
    info: u8,
) -> c_int {
    trace_entry!(scan_update_scan_history);
    let scan = unsafe { scan_base() };
    if ssid.is_null() || unsafe { ptr::read(scan.add(0x46)) } & 1 == 0 {
        return 0;
    }
    if length > 31 {
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"len=%d invalid, discard add ssid=%s, channel=%d"
                    .as_ptr()
                    .cast(),
                length,
                ssid,
                u32::from(channel),
            )
        };
        return 0;
    }
    let mut slot = 0u8;
    let mut oldest = 0u8;
    let mut matched = false;
    let count = unsafe { ptr::read(scan.add(0x110)) };
    for index in 0..count {
        let entry = unsafe { scan.add(0xa4 + usize::from(index) * 36) };
        let age = unsafe { ptr::read(entry.add(0x21)) }.wrapping_add(1);
        unsafe { ptr::write(entry.add(0x21), age) };
        if unsafe { strncmp(ssid, entry, 32) } == 0 {
            unsafe {
                ptr::write(entry.add(0x21), 0);
                ptr::write(entry.add(0x22), channel);
                ptr::write(entry.add(0x23), info);
                wifi_log(
                    1,
                    8,
                    5,
                    c"update scan history ssid=%s, channel=%d".as_ptr().cast(),
                    ssid,
                    u32::from(channel),
                );
            }
            matched = true;
        } else if !matched && age > oldest {
            oldest = age;
            slot = index;
        }
    }
    if matched {
        return 1;
    }
    if count < 3 {
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"scan histroy table is not full yet, add".as_ptr().cast(),
            )
        };
        slot = count;
        unsafe { ptr::write(scan.add(0x110), slot.wrapping_add(1)) };
    }
    let entry = unsafe { scan.add(0xa4 + usize::from(slot) * 36) };
    unsafe {
        memcpy(entry.cast(), ssid.cast(), length as usize);
        ptr::write(entry.add(length.wrapping_add(1) as usize), 0);
        ptr::write(entry.add(0x22), channel);
        ptr::write(entry.add(0x21), 0);
        ptr::write(entry.add(0x23), info);
        wifi_log(
            1,
            8,
            5,
            c"add ssid=%s, chan=%d to scan history".as_ptr().cast(),
            ssid,
            u32::from(channel),
        );
    }
    1
}

#[cfg(port_name = "rsn_cipher")]
unsafe fn rsn_config_word() -> u32 {
    let base = &raw const g_wifi_menuconfig;
    unsafe { ptr::read_volatile(base.add(64).cast::<u32>()) }
}

#[cfg(port_name = "rsn_cipher")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rsn_cipher(selector: *const u8, output: *mut u8) -> u32 {
    trace_entry!(rsn_cipher);
    let suite = u32::from(unsafe { ptr::read(selector) })
        | (u32::from(unsafe { ptr::read(selector.add(1)) }) << 8)
        | (u32::from(unsafe { ptr::read(selector.add(2)) }) << 16)
        | (u32::from(unsafe { ptr::read(selector.add(3)) }) << 24);

    match suite {
        0x00ac_0f00 => 0,
        0x01ac_0f00 => {
            unsafe { ptr::write(output, 5) };
            6
        }
        0x02ac_0f00 => 1,
        0x03ac_0f00 => 2,
        0x04ac_0f00 => 3,
        0x05ac_0f00 => {
            unsafe { ptr::write(output, 13) };
            6
        }
        0x06ac_0f00 => 9,
        0x08ac_0f00 if unsafe { rsn_config_word() } & (1 << 4) != 0 => 11,
        0x08ac_0f00 | 0x09ac_0f00 => {
            if unsafe { rsn_config_word() } & (1 << 4) != 0 {
                12
            } else {
                2
            }
        }
        0x0bac_0f00 if unsafe { rsn_config_word() } & (1 << 5) != 0 => 13,
        0x0bac_0f00 | 0x0cac_0f00 => {
            if unsafe { rsn_config_word() } & (1 << 5) != 0 {
                14
            } else {
                32
            }
        }
        _ => 32,
    }
}

#[cfg(port_name = "ieee80211_phy_deinit")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_phy_deinit() -> c_int {
    trace_entry!(ieee80211_phy_deinit);
    unsafe {
        esp_wifi_vnd_lora_disable(0);
        esp_wifi_vnd_lora_disable(1);
    }
    0
}

#[cfg(port_name = "ieee80211_phy_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_phy_init(interface: *mut u8, selector: u32, mode: u32) -> c_int {
    trace_entry!(ieee80211_phy_init);
    if interface.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_phy.c".as_ptr(),
                202,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let result = unsafe { ieee80211_setup_ratetable(interface, selector, mode) };
    if result != 0 {
        return result;
    }
    let ifx = (unsafe { ic_pointer(0x10) } as *mut u8 != interface) as c_int;
    unsafe { ic_trc_update_ifx_phy_mode(ifx, if mode == 4 { 6 } else { 0 }) };
    let flags = unsafe { interface.add(0xa4).cast::<u32>() };
    let mut value = unsafe { ptr::read_volatile(flags) };
    if mode == 2 || mode == 3 {
        value |= 0x2000;
    } else {
        value &= !0x2000;
    }
    unsafe { ptr::write_volatile(flags, value) };
    if selector == 1 {
        let nvs = unsafe { nvs_base() };
        if unsafe { ptr::read(nvs.add(0x4a1)) != 0 || ptr::read(nvs.add(0x53d)) != 0 } {
            unsafe { wDev_enable_low_rate() };
        } else {
            unsafe { wDev_disable_low_rate() };
        }
        let offset = if ifx == 0 { 0x4a1 } else { 0x53d };
        if unsafe { ptr::read(nvs_base().add(offset)) } != 0 {
            unsafe { esp_wifi_vnd_lora_enable(ifx) };
        } else {
            unsafe { esp_wifi_vnd_lora_disable(ifx) };
        }
    }
    result
}

#[cfg(port_name = "ieee80211_phy_mode_show")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_phy_mode_show(phy: *const u8, output: *mut u8) {
    trace_entry!(ieee80211_phy_mode_show);
    let lr = unsafe { ptr::read(phy.add(0x28a)) } != 0;
    let mode = match unsafe { ptr::read(phy.add(0x32)) } {
        1 => {
            if lr {
                c"lrb"
            } else {
                c"b"
            }
        }
        2 => {
            if lr {
                c"lrbg"
            } else {
                c"bg"
            }
        }
        3 => {
            if lr {
                c"lrbgn"
            } else {
                c"bgn"
            }
        }
        4 => c"lr",
        _ => return,
    };
    unsafe { strcpy(output, mode.as_ptr().cast()) };
}

#[cfg(port_name = "ieee80211_mlme_connect_bss")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_mlme_connect_bss(bss: *mut u8, auth: u32, reconnect: u32) {
    trace_entry!(ieee80211_mlme_connect_bss);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    unsafe {
        ptr::write_unaligned(sta.add(0xe4).cast::<*mut u8>(), bss);
        memcpy(sta.add(0x9c).cast(), bss.add(4).cast(), 6);
        wifi_log(
            1,
            4,
            4,
            c"connect_bss: auth=%d, reconnect=%d".as_ptr().cast(),
            reconnect as c_int,
            auth as c_int,
        );
        if reconnect != 0 {
            ieee80211_sta_new_state((&raw mut g_ic).cast::<u8>(), 2, 176);
        } else {
            ieee80211_sta_new_state((&raw mut g_ic).cast::<u8>(), 3, auth << 5);
        }
    }
}

#[cfg(port_name = "ieee80211_proto_attach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_proto_attach(ic: *mut u8) {
    trace_entry!(ieee80211_proto_attach);
    unsafe {
        ptr::write_volatile(ic.add(12).cast::<u32>(), 1);
        let flags = ic.add(28).cast::<u32>();
        ptr::write_volatile(flags, ptr::read_volatile(flags) | 0x40000);
        ic_register_tx_cb(ieee80211_tx_mgt_cb as *const (), 2, 0);
    }
}

#[cfg(port_name = "ieee80211_set_shortslottime")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_set_shortslottime(ic: *mut u8, enabled: c_int) {
    trace_entry!(ieee80211_set_shortslottime);
    let slot = unsafe { ic.add(28).cast::<u32>() };
    let mut flags = unsafe { ptr::read_unaligned(slot) };
    if enabled != 0 {
        flags |= 0x400;
    } else {
        flags &= !0x400;
    }
    unsafe { ptr::write_unaligned(slot, flags) };
}

#[cfg(port_name = "ieee80211_wme_updateparams")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_wme_updateparams(_argument: *mut c_void, params: *const u8) {
    trace_entry!(ieee80211_wme_updateparams);
    for ac in 0..4u8 {
        let p = unsafe { params.add(3 + usize::from(ac) * 7) };
        let aifs = unsafe { ptr::read(p) };
        if aifs != 0 {
            let cw_min = unsafe { ptr::read(p.add(1)) };
            let cw_max = unsafe { ptr::read(p.add(2)) };
            if cw_max >= cw_min {
                unsafe {
                    ic_set_ac_param(ac, aifs, cw_min, cw_max, u16::from(ptr::read(p.add(3))))
                };
            }
        }
    }
    if unsafe { ptr::read_volatile(&raw const g_wifi_improve_contention_ability) } != 0 {
        unsafe { ic_set_ac_param(2, 2, 2, 3, 1504) };
    }
}

unsafe fn action_slot(category: c_int, action: c_int, send: bool) -> Option<*mut *const ()> {
    let index = action as u32;
    let base = unsafe {
        match (send, category) {
            (false, 3) if index < 3 => (&raw mut ba_recv_action).cast::<*const ()>(),
            (false, 4) if index < 34 => (&raw mut public_recv_action).cast::<*const ()>(),
            (false, 7) if index == 0 => (&raw mut ht_recv_action).cast::<*const ()>(),
            (false, 8) if index < 2 => (&raw mut sa_query_recv_action).cast::<*const ()>(),
            (false, 127) if index == 0 => (&raw mut vendor_recv_action).cast::<*const ()>(),
            (true, 3) if index < 3 => (&raw mut ba_send_action).cast::<*const ()>(),
            (true, 4) if index < 34 => (&raw mut public_send_action).cast::<*const ()>(),
            (true, 7) if index == 0 => (&raw mut ht_send_action).cast::<*const ()>(),
            (true, 8) if index < 2 => (&raw mut sa_query_send_action).cast::<*const ()>(),
            (true, 127) if index == 0 => (&raw mut vendor_send_action).cast::<*const ()>(),
            _ => return None,
        }
    };
    Some(unsafe { base.add(index as usize) })
}

#[cfg(port_name = "ieee80211_recv_action_register")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_recv_action_register(
    category: c_int,
    action: c_int,
    callback: *const (),
) -> c_int {
    trace_entry!(ieee80211_recv_action_register);
    let Some(slot) = (unsafe { action_slot(category, action, false) }) else {
        return -1;
    };
    unsafe { ptr::write(slot, callback) };
    0
}

#[cfg(port_name = "ieee80211_send_action_register")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_send_action_register(
    category: c_int,
    action: c_int,
    callback: *const (),
) -> c_int {
    trace_entry!(ieee80211_send_action_register);
    let Some(slot) = (unsafe { action_slot(category, action, true) }) else {
        return -1;
    };
    unsafe { ptr::write(slot, callback) };
    0
}

#[cfg(port_name = "ieee80211_send_action")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_send_action(
    node: *mut u8,
    category: c_int,
    action: c_int,
    argument: *mut c_void,
) -> c_int {
    trace_entry!(ieee80211_send_action);
    let slot = unsafe { action_slot(category, action, true) };
    if let Some(slot) = slot {
        let callback = unsafe { ptr::read(slot) };
        if node.is_null() || callback.is_null() {
            return 1;
        }
        let callback: unsafe extern "C" fn(*mut u8, c_int, c_int, *mut c_void) -> c_int =
            unsafe { mem::transmute(callback) };
        return unsafe { callback(node, category, action, argument) };
    }
    if node.is_null() {
        1
    } else {
        unsafe { send_inval(node, category, action, argument) }
    }
}

#[cfg(port_name = "offchan_in_progress")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn offchan_in_progress() -> c_int {
    trace_entry!(offchan_in_progress);
    let ctx = &raw const g_offchan_ctx;
    (unsafe { ptr::read(ctx) | ptr::read(ctx.add(1)) } != 0) as c_int
}

#[cfg(port_name = "offchan_send_action_tx_status")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn offchan_send_action_tx_status(ifx: u32, status: u32) {
    trace_entry!(offchan_send_action_tx_status);
    let ctx = &raw const g_offchan_ctx;
    if unsafe { ptr::read(ctx) } == 0 {
        return;
    }
    let mut event = mem::MaybeUninit::<[u8; 16]>::uninit();
    let event = event.as_mut_ptr().cast::<u8>();
    unsafe {
        ptr::write_unaligned(event.cast::<u32>(), (ifx != 0) as u32);
        ptr::write_unaligned(
            event.add(4).cast::<u32>(),
            ptr::read_unaligned(ctx.add(4).cast()),
        );
        ptr::write_unaligned(event.add(8).cast::<u32>(), status);
        ptr::write(event.add(12), ptr::read(ctx.add(12)));
        ptr::write(event.add(13), ptr::read(ctx.add(2)));
        wifi_event_post_external(19, event.cast(), 16);
    }
}

#[cfg(port_name = "ieee80211_getmgtframe")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_getmgtframe(
    output: *mut *mut u8,
    headroom: u32,
    payload_len: u16,
) -> *mut u8 {
    trace_entry!(ieee80211_getmgtframe);
    let rounded = unsafe { roundup2(headroom.wrapping_add(u32::from(payload_len)), 4) };
    let class = if rounded > 256 {
        4
    } else if rounded > 64 {
        2
    } else {
        3
    };
    let packet = unsafe { ic_ebuf_alloc(0, class, rounded) };
    if !packet.is_null() {
        let desc = unsafe { ptr::read_unaligned(packet.add(4).cast::<*mut u8>()) };
        let base = unsafe { ptr::read_unaligned(desc.add(4).cast::<*mut u8>()) };
        unsafe {
            ptr::write(output, base.wrapping_add(headroom as usize));
            ptr::write_unaligned(packet.add(0x16).cast::<u16>(), payload_len);
        }
    }
    packet
}

#[cfg(port_name = "ieee80211_getbcnframe")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_getbcnframe(
    output: *mut *mut u8,
    offset: u32,
    length: u16,
) -> *mut u8 {
    trace_entry!(ieee80211_getbcnframe);
    let index = unsafe { ptr::read_volatile(&raw const g_beacon_idx) } as usize;
    let mut packet = unsafe { ptr::read((&raw const g_beacon_eb).cast::<*mut u8>().add(index)) };
    if packet.is_null() {
        let configured =
            unsafe { ptr::read_unaligned((&raw const g_wifi_menuconfig).add(56).cast::<i32>()) };
        let capacity = configured.max(752);
        unsafe {
            wifi_log(
                1,
                1,
                3,
                c"Init max length of beacon: %d/%d".as_ptr().cast(),
                configured,
                capacity,
            )
        };
        packet = unsafe { ic_ebuf_alloc(0, 4, capacity as u32) };
        if packet.is_null() {
            unsafe {
                wifi_log(
                    1,
                    64,
                    2,
                    c"alloc eb len=%d type=%d fail\n".as_ptr().cast(),
                    752,
                    4,
                )
            };
            return ptr::null_mut();
        }
    }
    let desc = unsafe { ptr::read_unaligned(packet.add(4).cast::<*mut u8>()) };
    let base = unsafe { ptr::read_unaligned(desc.add(4).cast::<*mut u8>()) };
    unsafe {
        ptr::write(output, base.add(offset as usize));
        ptr::write_unaligned(packet.add(0x16).cast::<u16>(), length);
    }
    packet
}

#[cfg(port_name = "ieee80211_action_vendor_spec_attach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_action_vendor_spec_attach() {
    trace_entry!(ieee80211_action_vendor_spec_attach);
    unsafe {
        let _ = ieee80211_recv_action_register_external(
            127,
            0,
            ieee80211_recv_action_vendor_spec as *const (),
        );
        ic_write_u32(0x1c8, 0);
        ic_write_u32(0x1cc, 0);
        ic_write_u8(0x1d0, 0);
    }
}

#[cfg(port_name = "ieee80211_crypto_attach")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_crypto_attach() {
    trace_entry!(ieee80211_crypto_attach);
}

#[cfg(port_name = "ieee80211_rfid_locp_recv_reset")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_rfid_locp_recv_reset() {
    trace_entry!(ieee80211_rfid_locp_recv_reset);
    unsafe { ic_write_pointer(0x1c4, ptr::null_mut()) };
}

#[cfg(port_name = "ieee80211_timer_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_timer_process(
    event: u32,
    kind: u32,
    argument: *mut c_void,
) -> c_int {
    trace_entry!(ieee80211_timer_process);
    let lock = unsafe { wifi_api_lock_external() };
    if lock != 0 {
        unsafe {
            wifi_log(
                1,
                0x10000,
                1,
                c"timeout but fail to get lock, type=%d".as_ptr().cast(),
                kind as c_int,
            )
        };
        return lock;
    }
    if unsafe { wifi_get_init_state_external() } != 3 {
        unsafe {
            wifi_api_unlock_external();
            wifi_log(
                1,
                0x10000,
                1,
                c"timeout when WiFi un-init, type=%d".as_ptr().cast(),
                kind as c_int,
            );
        }
        return 0x3001;
    }
    let message = unsafe { osi_wifi_malloc(8) };
    if message.is_null() {
        unsafe {
            wifi_api_unlock_external();
            wifi_log(
                6,
                0x10000,
                1,
                c"fail to alloc timer, type=%d".as_ptr().cast(),
                kind as c_int,
            );
        }
        return -1;
    }
    unsafe {
        ptr::write(message, kind as u8);
        ptr::write_unaligned(message.add(4).cast::<*mut c_void>(), argument);
    }
    let result = unsafe { pp_post(event, message.cast()) };
    unsafe { wifi_api_unlock_external() };
    if result == 0 {
        return 0;
    }
    unsafe {
        osi_free(message.cast());
        wifi_log(
            6,
            0x10000,
            1,
            c"fail to post timer, type=%d".as_ptr().cast(),
            kind as c_int,
        );
    }
    -1
}

#[cfg(port_name = "scan_start")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_start(
    kind: u32,
    priority: u8,
    done_callback: u32,
    done_argument: u32,
) -> c_int {
    trace_entry!(scan_start);
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    let scan = unsafe { scan_base() };
    if unsafe { ptr::read(sta.add(0x140)) == 1 && ptr::read(scan.add(0x46)) & 1 != 0 } {
        unsafe { ptr::write_volatile(&raw mut connect_scan_flag, 1) };
    }
    unsafe {
        osi_timer(0xe4, sta.add(4).cast());
        osi_timer(0xe8, sta.add(4).cast());
        ptr::write_unaligned((&raw mut passive_scan_send_probereq).cast::<u32>(), 0);
        ptr::write_unaligned(
            (&raw mut passive_scan_send_probereq)
                .cast::<u8>()
                .add(4)
                .cast::<u32>(),
            0,
        );
    }
    if unsafe { chm_acquire_lock(u32::from(priority), scan_done as *const (), ptr::null_mut()) }
        == 3
    {
        unsafe {
            wifi_log(
                1,
                8,
                2,
                c"scan: failed to lock the channel, priority=%d"
                    .as_ptr()
                    .cast(),
                u32::from(priority),
            )
        };
        return -1;
    }
    unsafe {
        wifi_gpio_debug(15, 0);
        ptr::write(scan.add(0x44), priority);
        ptr::write_unaligned(scan.add(0x3c).cast::<u32>(), done_callback);
        ptr::write_unaligned(scan.add(0x40).cast::<u32>(), done_argument);
        ptr::write_unaligned(scan.cast::<u32>(), kind);
        ptr::write(scan.add(0x46), 1);
    }
    let result = unsafe { scan_pm_offchan_external(scan_start_handler as *const ()) };
    if result != 0 {
        unsafe {
            wifi_log(
                1,
                8,
                2,
                c"scan: completing via scan_done(FAIL) after pm refused off-channel"
                    .as_ptr()
                    .cast(),
            );
            scan_done(0, 1);
        }
    }
    result
}

#[cfg(port_name = "scan_send_probe")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_send_probe() -> c_int {
    trace_entry!(scan_send_probe);
    let mut mac = [0u8; 6];
    let mut result = unsafe { wifi_get_macaddr(0, mac.as_mut_ptr()) };
    let scan = unsafe { scan_base() };
    let (index, mode) = loop {
        let index = unsafe { ptr::read(scan.add(0x9a)) };
        if index > 1 {
            return result;
        }
        let mode = unsafe { ptr::read(scan.add(0x98 + usize::from(index))) };
        if mode != 0 {
            break (index, mode);
        }
        unsafe { ptr::write(scan.add(0x9a), index + 1) };
    };
    let peer = if unsafe { ptr::read(scan.add(0xa2)) } != 0 {
        unsafe { scan.add(0x9c) }
    } else {
        (&raw const ieee80211_ethbroadcast).cast::<u8>()
    };
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    let node = unsafe { ptr::read_unaligned(sta.add(0xe8).cast::<*mut u8>()) };
    if mode == 2 {
        unsafe { wifi_log(1, 8, 5, c"scan any ssid".as_ptr().cast()) };
        result = unsafe {
            ieee80211_send_probereq(node, mac.as_ptr(), peer, peer, ptr::null(), 0, 1, 0)
        };
        if unsafe { ic_u32(0x2a8) } != 0 {
            result = unsafe {
                ieee80211_send_probereq(node, mac.as_ptr(), peer, peer, ptr::null(), 0, 1, 1)
            };
        }
    } else if mode == 1 {
        let entry = unsafe { scan.add(usize::from(index) * 36) };
        let ssid = unsafe { entry.add(0x54) };
        let length = unsafe { ptr::read_unaligned(entry.add(0x50).cast::<u32>()) };
        if length != 0 {
            unsafe { wifi_log(1, 8, 5, c"scan specific ssid=%s".as_ptr().cast(), ssid) };
            result = unsafe {
                ieee80211_send_probereq(node, mac.as_ptr(), peer, peer, ssid, length as u8, 1, 0)
            };
            if unsafe { ic_u32(0x2a8) } != 0 {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        5,
                        c"scan specific ssid=%s via LR".as_ptr().cast(),
                        ssid,
                    )
                };
                result = unsafe {
                    ieee80211_send_probereq(
                        node,
                        mac.as_ptr(),
                        peer,
                        peer,
                        ssid,
                        length as u8,
                        1,
                        1,
                    )
                };
            }
        }
    }
    unsafe { ptr::write(scan.add(0x9a), ptr::read(scan.add(0x9a)).wrapping_add(1)) };
    result
}

#[cfg(port_name = "ieee80211_decap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_decap(
    packet: *mut u8,
    header: *const u8,
    frame_len: u32,
    header_len: u32,
) -> *mut u8 {
    trace_entry!(ieee80211_decap);
    let mut saved = [0u8; 36];
    let qos = if unsafe { ptr::read(header) } & 0xf0 == 0x80 {
        let offset = if unsafe { ptr::read(header.add(1)) } & 3 == 3 {
            30
        } else {
            24
        };
        unsafe { ptr::read(header.add(offset)) }
    } else {
        0
    };
    if frame_len < header_len.wrapping_add(14) {
        unsafe { ic_ebuf_recycle_rx(packet) };
        return ptr::null_mut();
    }
    unsafe {
        memcpy(
            saved.as_mut_ptr().cast(),
            header.cast(),
            header_len as usize,
        )
    };
    let flags = unsafe { ptr::read_unaligned(packet.add(0x1c).cast::<u32>()) };
    let desc = unsafe { ptr::read_unaligned(packet.add(4).cast::<*mut u8>()) };
    unsafe { ptr::write_unaligned(packet.add(0x1c).cast::<u32>(), flags & 0xfffe_ffff) };
    let payload = unsafe { ptr::read_unaligned(desc.add(4).cast::<*mut u8>()) };
    let snap = unsafe {
        ptr::read(payload) == 0xaa
            && ptr::read(payload.add(1)) == 0xaa
            && ptr::read(payload.add(2)) == 3
            && ptr::read(payload.add(3)) == 0
            && ptr::read(payload.add(4)) == 0
            && ptr::read(payload.add(5)) == 0
    };
    let kind = if snap {
        unsafe { u16::from(ptr::read(payload.add(7))) << 8 | u16::from(ptr::read(payload.add(6))) }
    } else {
        0
    };
    let strip_snap = snap && kind != 0xf380 && kind != 0x3781;
    let mut ethernet;
    let length = unsafe { ptr::read_unaligned(packet.add(0x16).cast::<u16>()) };
    if strip_snap {
        if qos & 0x80 != 0 {
            unsafe {
                wifi_log(
                    1,
                    32,
                    2,
                    c"invalid LLC/SNAP header, drop pkt!".as_ptr().cast(),
                );
                ic_ebuf_recycle_rx(packet);
            }
            return ptr::null_mut();
        }
        ethernet = unsafe { payload.sub(6) };
        unsafe {
            ptr::write_unaligned(desc.add(4).cast::<*mut u8>(), ethernet);
            ptr::write_unaligned(packet.add(0x16).cast::<u16>(), length.wrapping_add(6));
            ptr::write(payload.add(6), kind as u8);
            ptr::write(payload.add(7), (kind >> 8) as u8);
        }
    } else {
        let mesh = unsafe { ic_u32(0x74) };
        let vendor = unsafe {
            mesh != 0
                && ptr::read(payload.add(3)) == 0x18
                && ptr::read(payload.add(4)) == 0xfe
                && ptr::read(payload.add(5)) == 0x34
                && (u16::from(ptr::read(payload.add(7))) << 8
                    | u16::from(ptr::read(payload.add(6))))
                    == 0xeeee
        };
        if vendor {
            ethernet = unsafe { payload.sub(6) };
            unsafe {
                ptr::write_unaligned(desc.add(4).cast::<*mut u8>(), ethernet);
                ptr::write_unaligned(packet.add(0x16).cast::<u16>(), length.wrapping_add(6));
                ptr::write(payload.add(6), 0xee);
                ptr::write(payload.add(7), 0xee);
                let value = ptr::read_unaligned(packet.add(0x1c).cast::<u32>()) | 0x10000;
                ptr::write_unaligned(packet.add(0x1c).cast::<u32>(), value);
            }
        } else {
            ethernet = unsafe { payload.sub(14) };
            unsafe {
                ptr::write_unaligned(desc.add(4).cast::<*mut u8>(), ethernet);
                ptr::write_unaligned(packet.add(0x16).cast::<u16>(), length.wrapping_add(14));
            }
        }
    }
    let direction = saved[1] & 3;
    let (destination, source) = match direction {
        0 => (4usize, 10usize),
        1 => (16, 10),
        2 => (4, 16),
        _ => return packet,
    };
    unsafe {
        ethernet = memcpy(ethernet.cast(), saved.as_ptr().add(destination).cast(), 6).cast();
        memcpy(ethernet.add(6).cast(), saved.as_ptr().add(source).cast(), 6);
    }
    packet
}

#[cfg(port_name = "ieee80211_ccmp_decrypt")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ccmp_decrypt(packet: *mut u8, key: *mut u8) -> c_int {
    trace_entry!(ieee80211_ccmp_decrypt);
    if key.is_null() {
        return -1;
    }
    let header_len = unsafe { ptr::read_unaligned(packet.add(0x14).cast::<u16>()) };
    let length = unsafe { ptr::read_unaligned(packet.add(0x16).cast::<u16>()) };
    if u32::from(header_len) + u32::from(length) <= 31 {
        return 0x104;
    }
    let desc = unsafe { ptr::read_unaligned(packet.add(4).cast::<*mut u8>()) };
    let frame = unsafe { ptr::read_unaligned(desc.add(4).cast::<*mut u8>()) };
    let ccmp_header = unsafe { frame.add(24) };
    let flags = unsafe { ptr::read(ccmp_header.add(3)) };
    let error = if flags & 0x20 == 0 {
        Some(c"Expected CCMP frame from %02x:%02x:%02x:%02x:%02x:%02x did not have ExtIV bit set to 1")
    } else if flags & 0x1f != 0 || unsafe { ptr::read(ccmp_header.add(2)) } != 0 {
        Some(c"CCMP mgmt frame from %02x:%02x:%02x:%02x:%02x:%02x used non-zero reserved bit")
    } else {
        None
    };
    if let Some(message) = error {
        unsafe {
            wifi_log(
                1,
                32,
                1,
                message.as_ptr().cast(),
                u32::from(ptr::read(frame.add(10))),
                u32::from(ptr::read(frame.add(11))),
                u32::from(ptr::read(frame.add(12))),
                u32::from(ptr::read(frame.add(13))),
                u32::from(ptr::read(frame.add(14))),
                u32::from(ptr::read(frame.add(15))),
            )
        };
        return -1;
    }
    let tid = unsafe { ieee80211_gettid(frame) } as usize;
    let pn_lo = unsafe {
        u32::from(ptr::read(ccmp_header))
            | u32::from(ptr::read(ccmp_header.add(1))) << 8
            | u32::from(ptr::read(ccmp_header.add(4))) << 16
            | u32::from(ptr::read(ccmp_header.add(5))) << 24
    };
    let pn_hi = unsafe {
        u32::from(ptr::read(ccmp_header.add(6))) | u32::from(ptr::read(ccmp_header.add(7))) << 8
    };
    let replay = unsafe { key.add(8 + tid * 8) };
    let replay_lo = unsafe { ptr::read_unaligned(replay.cast::<u32>()) };
    let replay_hi = unsafe { ptr::read_unaligned(replay.add(4).cast::<u32>()) };
    let pn = (u64::from(pn_hi) << 32) | u64::from(pn_lo);
    let rsc = (u64::from(replay_hi) << 32) | u64::from(replay_lo);
    if rsc != u64::MAX && (pn == rsc || pn.wrapping_sub(rsc) & (1 << 47) != 0) {
        unsafe {
            wifi_log(
                1,
                32,
                1,
                c"CCMP replay detected: A1=%02x:%02x:%02x:%02x:%02x:%02x A2=%02x:%02x:%02x:%02x:%02x:%02x PN=%llu, RSC=%llu seq=%u".as_ptr().cast(),
                u32::from(ptr::read(frame.add(4))), u32::from(ptr::read(frame.add(5))),
                u32::from(ptr::read(frame.add(6))), u32::from(ptr::read(frame.add(7))),
                u32::from(ptr::read(frame.add(8))), u32::from(ptr::read(frame.add(9))),
                u32::from(ptr::read(frame.add(10))), u32::from(ptr::read(frame.add(11))),
                u32::from(ptr::read(frame.add(12))), u32::from(ptr::read(frame.add(13))),
                u32::from(ptr::read(frame.add(14))), u32::from(ptr::read(frame.add(15))),
                pn, rsc, u32::from(ptr::read_unaligned(frame.add(22).cast::<u16>())),
            )
        };
        return -1;
    }
    let cipher = unsafe { ptr::read_unaligned(key.add(0xa0).cast::<*const u8>()) };
    let cipher_header = unsafe { ptr::read_unaligned(cipher.add(4).cast::<u32>()) };
    let cipher_trailer = unsafe { ptr::read_unaligned(cipher.add(8).cast::<u32>()) };
    unsafe {
        ptr::write_unaligned(
            desc.add(4).cast::<*mut u8>(),
            frame.add(24usize.wrapping_add(cipher_header as usize)),
        );
        ptr::write_unaligned(
            packet.add(0x16).cast::<u16>(),
            length.wrapping_sub(cipher_header.wrapping_add(cipher_trailer) as u16),
        );
        ptr::write_unaligned(replay.cast::<u32>(), pn_lo);
        ptr::write_unaligned(replay.add(4).cast::<u32>(), pn_hi);
    }
    0
}

#[cfg(port_name = "offchan_roc_req")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn offchan_roc_req(request: *mut u8, trigger: u8) -> c_int {
    trace_entry!(offchan_roc_req);
    let kind = unsafe { ptr::read_unaligned(request.add(4).cast::<u32>()) };
    if kind != 1 && kind != 2 {
        if kind == 0 {
            let cancel = unsafe { ptr::read_unaligned(chm_base().add(0x1c).cast::<*const ()>()) };
            if cancel == roc_op_end as *const () {
                unsafe { chm_cancel_op_external() };
            }
            return 0;
        }
        unsafe { wifi_log(1, 2, 1, c"Unknown ROC action".as_ptr().cast()) };
        return -1;
    }
    let channel = unsafe { ptr::read(request.add(8)) };
    let secondary = unsafe { ptr::read_unaligned(request.add(12).cast::<u32>()) };
    if unsafe { wifi_check_chan_param_external(channel, secondary) } == 0 {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"ROC channel validation failed: primary=%d second=%d"
                    .as_ptr()
                    .cast(),
                u32::from(channel),
                secondary,
            )
        };
        return 0x102;
    }
    let wait = unsafe { ptr::read_unaligned(request.add(0x10).cast::<u32>()) };
    if wait == 0 {
        unsafe { wifi_log(1, 2, 1, c"ROC wait_time_ms cannot be zero".as_ptr().cast()) };
        return 0x102;
    }
    let allow_broadcast = unsafe { ptr::read(request.add(0x20)) };
    if allow_broadcast != 0 && unsafe { nvs_u8(0) } == 3 {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"allow_broadcast flag is not supported with AP+STA mode"
                    .as_ptr()
                    .cast(),
            )
        };
        return 0x102;
    }
    let ifx = unsafe { ptr::read_unaligned(request.cast::<u32>()) };
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    if kind != 2 && ifx == 0 && !sta.is_null() && unsafe { ptr::read(sta.add(0x140)) } == 1 {
        unsafe {
            wifi_log(
                1,
                4,
                1,
                c"Do not go offchannel when sta is connecting, return error"
                    .as_ptr()
                    .cast(),
            )
        };
        return -1;
    }
    if unsafe { chm_acquire_lock(3, roc_op_end as *const (), ptr::null_mut()) } != 0 {
        unsafe { wifi_log(1, 2, 1, c"fail to get chan lock".as_ptr().cast()) };
        return -1;
    }
    let session = unsafe { osi_wifi_zalloc(16) };
    if session.is_null() {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"failed to allocate memory during roc".as_ptr().cast(),
            );
            chm_release_lock_external();
        }
        return 0x101;
    }
    let id = unsafe { ptr::read_volatile(&raw const g_offchan_current_op_id) }.wrapping_add(1);
    let done_callback = unsafe { ptr::read_unaligned(request.add(0x1c).cast::<u32>()) };
    unsafe {
        ptr::write_volatile(&raw mut g_offchan_current_op_id, id);
        ptr::write(request.add(0x18), id);
        wifi_log(
            1,
            2,
            4,
            c"Listen on channel %d for %d mSec with id %d and done_cb as %d"
                .as_ptr()
                .cast(),
            u32::from(channel),
            wait,
            u32::from(id),
            done_callback,
        );
        memset((&raw mut g_offchan_ctx).cast(), 0, 28);
    }
    let ctx = &raw mut g_offchan_ctx;
    let rx_callback = unsafe { ptr::read_unaligned(request.add(0x14).cast::<u32>()) };
    unsafe {
        ptr::write_unaligned(ctx.add(8).cast::<u32>(), ifx);
        ptr::write_unaligned(ctx.add(4).cast::<u32>(), rx_callback);
        ptr::write(ctx.add(12), id);
        ptr::write_unaligned(ctx.add(0x10).cast::<u32>(), done_callback);
        ptr::write(ctx.add(0x18), trigger);
        ptr::write(ctx.add(0x19), allow_broadcast);
        ptr::write_unaligned(ctx.add(0x14).cast::<u32>(), secondary);
        ptr::write(ctx.add(2), channel);
        ptr::write(session, channel);
        ptr::write_unaligned(session.add(4).cast::<u32>(), wait);
        ptr::write_unaligned(session.add(8).cast::<u32>(), rx_callback);
        ptr::write_unaligned(session.add(12).cast::<u32>(), secondary);
    }
    let current = unsafe { chm_get_current_channel_external() };
    let same = unsafe { ptr::read(current) == channel };
    unsafe {
        ptr::write(ctx.add(0x1b), same as u8);
        pm_wake_up();
    }
    let result = if same {
        0
    } else {
        unsafe { pm_offchan_ready_or_defer(roc_sess_handler as *const (), session as u32) }
    };
    if result == 0 {
        unsafe { roc_sess_handler(session, 0) };
        return 0;
    }
    if result != 2 {
        return 0;
    }
    unsafe {
        osi_free(session.cast());
        chm_release_lock_external();
        pm_wake_done();
        memset(ctx.cast(), 0, 28);
        wifi_log(1, 2, 1, c"fail to go offchannel".as_ptr().cast());
    }
    -1
}

#[cfg(port_name = "scan_prefer_chan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_prefer_chan(ssid: *const u8) -> u8 {
    trace_entry!(scan_prefer_chan);
    let mut saved_ssid = [0u8; 33];
    let home = unsafe { chm_get_home_channel_beacon() };
    if ssid.is_null() {
        unsafe { wifi_log(1, 8, 5, c"ssid %p is NULL".as_ptr().cast(), 0u32) };
        return unsafe { ptr::read(home) };
    }
    let sta = unsafe { ic_pointer(0x10).cast::<u8>() };
    let nvs = unsafe { nvs_base() };
    if !sta.is_null() {
        let bss = unsafe { ptr::read_unaligned(sta.add(0xe4).cast::<*mut u8>()) };
        if !bss.is_null() && unsafe { strncmp(ssid, nvs.add(8), 32) } == 0 {
            let channel = unsafe { ptr::read(bss.add(0xab)) };
            unsafe {
                wifi_log(
                    1,
                    8,
                    5,
                    c"ssid=%s mathch eap, scan %d channel firstly"
                        .as_ptr()
                        .cast(),
                    ssid,
                    u32::from(channel),
                )
            };
            return channel;
        }
    }
    let scan = unsafe { scan_base() };
    let history_count = unsafe { ptr::read(scan.add(0x110)) };
    for index in 0..history_count {
        let entry = unsafe { scan.add(0xa4 + usize::from(index) * 36) };
        let channel = unsafe { ptr::read(entry.add(0x22)) };
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"history=%d, ssid=%s, channel=%d".as_ptr().cast(),
                u32::from(index),
                entry,
                u32::from(channel),
            )
        };
        let length = unsafe { strlen(entry) };
        if unsafe { strncmp(ssid, entry, length) } == 0 {
            unsafe {
                wifi_log(
                    1,
                    8,
                    5,
                    c"ssid=%s match history %d, channel=%d".as_ptr().cast(),
                    ssid,
                    u32::from(index),
                    u32::from(channel),
                )
            };
            return channel;
        }
    }
    let saved_count = unsafe { ptr::read(nvs.add(0x9e)) };
    for index in 0..saved_count {
        let entry = unsafe { nvs.add(0xa0 + usize::from(index) * 140) };
        unsafe { memset(saved_ssid.as_mut_ptr().cast(), 0, 33) };
        let kind = unsafe { ptr::read_unaligned(entry.cast::<u32>()) };
        if kind.wrapping_add(1) > 1 {
            unsafe { memcpy(saved_ssid.as_mut_ptr().cast(), entry.add(4).cast(), 32) };
        }
        let channel = unsafe { ptr::read(entry.add(139)) };
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"nvs=%d, ssid=%s, channel=%d".as_ptr().cast(),
                u32::from(index),
                entry.add(4),
                u32::from(channel),
            )
        };
        let length = unsafe { strlen(saved_ssid.as_ptr()) };
        if unsafe { strncmp(ssid, saved_ssid.as_ptr(), length) } != 0 {
            continue;
        }
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"ssid=%s match nvs %d, channel=%d".as_ptr().cast(),
                ssid,
                u32::from(index),
                u32::from(channel),
            )
        };
        if unsafe { nvs_u8(0x415) } != 0 && unsafe { ptr::read(scan.add(0x99)) } == 0 {
            let owe = unsafe { sta_get_owe_data() };
            if !owe.is_null() {
                let mut owe_ssid = [0u8; 33];
                unsafe { memcpy(owe_ssid.as_mut_ptr().cast(), owe.add(0x28).cast(), 32) };
                let owe_length = unsafe { strlen(owe_ssid.as_ptr()) };
                if owe_length == length
                    && unsafe { strncmp(owe_ssid.as_ptr(), saved_ssid.as_ptr(), owe_length) } == 0
                    && unsafe { scan_owe_pref_chan() } != 0
                {
                    unsafe { ic_write_u8(0x2f5, ic_u8(0x2f5) | 1) };
                    return unsafe { ptr::read(owe.add(0x54)) };
                }
            }
        }
        return channel;
    }
    unsafe {
        wifi_log(
            1,
            8,
            5,
            c"ssid=%s no mathch, scan 1 firstly".as_ptr().cast(),
            ssid,
        )
    };
    1
}

#[cfg(port_name = "ieee80211_parse_rsn")]
const RSN_CAP_MFPR: u32 = 0x0040;
#[cfg(port_name = "ieee80211_parse_rsn")]
const RSN_CAP_MFPC: u32 = 0x0080;
#[cfg(port_name = "ieee80211_parse_rsn")]
const RSN_CAP_SPP_AMSDU_CAPABLE: u32 = 0x0400;
#[cfg(port_name = "ieee80211_parse_rsn")]
const RSN_CAP_SPP_AMSDU_REQUIRED: u32 = 0x0800;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_8021X: u32 = 0x00010;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_PSK: u32 = 0x00020;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_PSK_SHA256: u32 = 0x00100;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_SAE: u32 = 0x00200;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_8021X_SHA256: u32 = 0x00400;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_8021X_SUITE_B_192: u32 = 0x02000;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_FT_PSK: u32 = 0x04000;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_OWE: u32 = 0x08000;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_SAE_EXT_KEY: u32 = 0x10000;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_DPP: u32 = 0x20000;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AKM_FT_SAE: u32 = 0x40000;
#[cfg(port_name = "ieee80211_parse_rsn")]
const AUTHMODE_INVALID: u8 = 19;

#[cfg(port_name = "ieee80211_parse_rsn")]
#[inline(always)]
unsafe fn rsn_load_le16(p: *const u8) -> u32 {
    u32::from(unsafe { ptr::read(p) }) | (u32::from(unsafe { ptr::read(p.add(1)) }) << 8)
}

#[cfg(port_name = "ieee80211_parse_rsn")]
#[inline(always)]
unsafe fn rsn_load_le32(p: *const u8) -> u32 {
    unsafe { rsn_load_le16(p) | (rsn_load_le16(p.add(2)) << 16) }
}

#[cfg(port_name = "ieee80211_parse_rsn")]
#[inline(always)]
unsafe fn rsn_store_profile_u32(profile: *mut u8, offset: usize, value: u32) {
    unsafe { ptr::write_unaligned(profile.add(offset).cast(), value) };
}

#[cfg(port_name = "ieee80211_parse_rsn")]
#[inline(always)]
unsafe fn rsn_profile_u32(profile: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_unaligned(profile.add(offset).cast()) }
}

#[cfg(port_name = "ieee80211_parse_rsn")]
#[inline(always)]
fn rsn_akm_mask(selector: u32) -> u32 {
    match selector {
        0x01ac_0f00 => AKM_8021X,
        0x02ac_0f00 => AKM_PSK,
        0x04ac_0f00 => AKM_FT_PSK,
        0x05ac_0f00 => AKM_8021X_SHA256,
        0x06ac_0f00 => AKM_PSK_SHA256,
        0x08ac_0f00 => AKM_SAE,
        0x09ac_0f00 => AKM_FT_SAE,
        0x0cac_0f00 => AKM_8021X_SUITE_B_192,
        0x12ac_0f00 => AKM_OWE,
        0x18ac_0f00 => AKM_SAE_EXT_KEY,
        0x029a_6f50 => AKM_DPP,
        _ => 0,
    }
}

#[cfg(port_name = "ieee80211_parse_rsn")]
#[inline(always)]
fn rsn_legacy_pmf_cipher(cipher: u8) -> bool {
    cipher == 3 || cipher == 11 || cipher == 12
}

#[cfg(port_name = "ieee80211_parse_rsn")]
#[inline(always)]
unsafe fn rsn_incompatible(profile: *mut u8) -> c_int {
    unsafe { ptr::write(profile.add(136), 1) };
    0
}

#[cfg(port_name = "ieee80211_parse_rsn")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_parse_rsn(profile: *mut u8, ie: *const u8) -> c_int {
    trace_entry!(ieee80211_parse_rsn);
    if ie.is_null() {
        return 0;
    }

    unsafe {
        ic_write_u8(0x200, 3);
        ic_write_u8(0x1fe, 3);
        ic_write_u16(0x1fc, 0x0403);
        ic_write_u8(0x206, 9);
    }
    let pmf_enabled = u32::from(unsafe { nvs_u8(0x360) });
    let pmf_required = if unsafe { nvs_u8(0x361) } != 0 {
        1
    } else {
        u32::from(unsafe { ic_u8(0x293) })
    };
    let mut remaining = c_int::from(unsafe { ptr::read(ie.add(1)) });
    if remaining == 1 {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"rsn: %s truncated".as_ptr().cast(),
                c"version".as_ptr(),
            )
        };
        return 0;
    }
    let mut p = unsafe { ie.add(2) };
    if unsafe { is_rsne_override_oui(ie) } != 0 {
        p = unsafe { ie.add(6) };
        remaining -= 4;
    }
    if unsafe { rsn_load_le16(p) } != 1 {
        unsafe { wifi_log(1, 8, 4, c"rsn: invalid version".as_ptr().cast()) };
        return 0;
    }

    let mut caps = 0u32;
    let mut default_pairwise = true;
    let mut default_akm = true;
    let mut akm = 0u32;
    let mut cipher_arg = 0u8;
    let mut no_capabilities = false;

    if remaining == 2 {
        unsafe { wifi_log(1, 8, 4, c"rsn: end version".as_ptr().cast()) };
        no_capabilities = true;
    } else {
        if (remaining - 3) as u32 <= 2 {
            unsafe {
                wifi_log(
                    1,
                    8,
                    4,
                    c"rsn: %s truncated".as_ptr().cast(),
                    c"group cipher suite".as_ptr(),
                )
            };
            return 0;
        }
        let cipher = unsafe { rsn_cipher_external(p.add(2), &raw mut cipher_arg) };
        if cipher & !32 == 0 {
            return unsafe { rsn_incompatible(profile) };
        }
        unsafe { ic_write_u8(0x200, cipher as u8) };
        if remaining == 6 {
            unsafe { wifi_log(1, 8, 4, c"rsn: end gcipher".as_ptr().cast()) };
            no_capabilities = true;
        } else {
            if remaining == 7 {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        4,
                        c"rsn: %s truncated".as_ptr().cast(),
                        c"pairwise cipher suite count".as_ptr(),
                    )
                };
                return 0;
            }
            let count = unsafe { rsn_load_le16(p.add(6)) };
            p = unsafe { p.add(8) };
            remaining -= 8;
            if count != 0 {
                if remaining > 0 && remaining < 4 {
                    unsafe {
                        wifi_log(
                            1,
                            8,
                            4,
                            c"rsn: %s truncated".as_ptr().cast(),
                            c"pairwise cipher suite".as_ptr(),
                        )
                    };
                    return 0;
                }
                unsafe { ic_write_u8(0x1fe, 32) };
                for _ in 0..count {
                    if remaining <= 0 {
                        break;
                    }
                    let cipher = unsafe { rsn_cipher_external(p, &raw mut cipher_arg) };
                    if cipher != 32 && unsafe { ieee80211_better_rsn_pairwise_cipher(cipher) } != 0
                    {
                        unsafe { ic_write_u8(0x1fe, cipher as u8) };
                    }
                    p = unsafe { p.add(4) };
                    remaining -= 4;
                }
                default_pairwise = false;
            } else if remaining == 0 {
                unsafe { wifi_log(1, 8, 4, c"rsn: end pcipher counter".as_ptr().cast()) };
                no_capabilities = true;
            }

            if !no_capabilities {
                if unsafe { ic_u8(0x1fe) } == 32 {
                    unsafe { wifi_log(1, 8, 4, c"invalid pcipher".as_ptr().cast()) };
                    return unsafe { rsn_incompatible(profile) };
                }
                if remaining == 0 {
                    unsafe { wifi_log(1, 8, 4, c"rsn: end pcipher".as_ptr().cast()) };
                    no_capabilities = true;
                } else {
                    if remaining == 1 {
                        unsafe {
                            wifi_log(
                                1,
                                8,
                                4,
                                c"rsn: %s truncated".as_ptr().cast(),
                                c"AKM suite count".as_ptr(),
                            )
                        };
                        return 0;
                    }
                    let count = unsafe { rsn_load_le16(p) };
                    p = unsafe { p.add(2) };
                    remaining -= 2;
                    if count != 0 {
                        if remaining > 0 && remaining < 4 {
                            unsafe {
                                wifi_log(
                                    1,
                                    8,
                                    4,
                                    c"rsn: %s truncated".as_ptr().cast(),
                                    c"AKM suite".as_ptr(),
                                )
                            };
                            return 0;
                        }
                        unsafe { ic_write_u8(0x1fd, AUTHMODE_INVALID) };
                        for _ in 0..count {
                            if remaining <= 0 {
                                break;
                            }
                            akm |= rsn_akm_mask(unsafe { rsn_load_le32(p) });
                            p = unsafe { p.add(4) };
                            remaining -= 4;
                        }
                        default_akm = false;
                    } else if remaining == 0 {
                        unsafe { wifi_log(1, 8, 4, c"rsn: end pcipher counter".as_ptr().cast()) };
                        no_capabilities = true;
                    }
                    // Retail stores the AKM mask only when the AKM list was parsed: an AKM count of 0
                    // with nothing after it goes straight to the no-capabilities path.
                    if !no_capabilities {
                        unsafe { rsn_store_profile_u32(profile, 140, akm) };
                    }
                    if !no_capabilities {
                        if remaining == 0 {
                            no_capabilities = true;
                        } else {
                            if remaining == 1 {
                                unsafe {
                                    wifi_log(
                                        1,
                                        8,
                                        4,
                                        c"rsn: %s truncated".as_ptr().cast(),
                                        c"Cap".as_ptr(),
                                    )
                                };
                                return 0;
                            }
                            caps = unsafe { rsn_load_le16(p) };
                            if remaining != 2 {
                                if remaining == 3 {
                                    unsafe {
                                        wifi_log(
                                            1,
                                            8,
                                            4,
                                            c"rsn: %s truncated".as_ptr().cast(),
                                            c"PMKID count".as_ptr(),
                                        )
                                    };
                                    return 0;
                                }
                                let pmkid_bytes =
                                    (16 * unsafe { rsn_load_le16(p.add(2)) }) as c_int;
                                remaining -= 4;
                                if remaining > 0 && remaining < pmkid_bytes {
                                    unsafe {
                                        wifi_log(
                                            1,
                                            8,
                                            4,
                                            c"rsn: %s truncated".as_ptr().cast(),
                                            c"PMKID list".as_ptr(),
                                        )
                                    };
                                    return 0;
                                }
                                remaining -= pmkid_bytes;
                                if remaining != 0 {
                                    if pmf_enabled == 0 {
                                        if caps & RSN_CAP_MFPR != 0 {
                                            return unsafe { rsn_incompatible(profile) };
                                        }
                                    } else {
                                        if (remaining - 1) as u32 <= 2 {
                                            unsafe {
                                                wifi_log(
                                                    1,
                                                    8,
                                                    4,
                                                    c"rsn: %s truncated".as_ptr().cast(),
                                                    c"Group Mgmt cipher suite".as_ptr(),
                                                )
                                            };
                                            return 0;
                                        }
                                        let cipher = unsafe {
                                            rsn_cipher_external(
                                                p.add(4 + pmkid_bytes as usize),
                                                &raw mut cipher_arg,
                                            )
                                        };
                                        if cipher != 9 && cipher != 13 && cipher != 14 {
                                            unsafe {
                                                wifi_log(
                                                    1,
                                                    32,
                                                    2,
                                                    c"Unsupported Group Mgmt cipher %d"
                                                        .as_ptr()
                                                        .cast(),
                                                    cipher as c_int,
                                                )
                                            };
                                            return unsafe { rsn_incompatible(profile) };
                                        }
                                        unsafe { ic_write_u8(0x206, cipher as u8) };
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if no_capabilities {
        if pmf_enabled != 0 && pmf_required != 0 {
            unsafe {
                wifi_log(
                    1,
                    32,
                    3,
                    c"AP not PMF Capable when STA requires, reject profile"
                        .as_ptr()
                        .cast(),
                )
            };
            return unsafe { rsn_incompatible(profile) };
        }
        caps = 0;
    } else if pmf_enabled == 0 {
        if caps & RSN_CAP_MFPR != 0 {
            return unsafe { rsn_incompatible(profile) };
        }
    } else if caps & RSN_CAP_MFPC == 0 {
        if pmf_required != 0 {
            unsafe {
                wifi_log(
                    1,
                    32,
                    3,
                    c"AP not PMF Capable when STA requires, reject profile"
                        .as_ptr()
                        .cast(),
                )
            };
            return unsafe { rsn_incompatible(profile) };
        }
    } else if rsn_legacy_pmf_cipher(unsafe { ic_u8(0x1fe) }) {
        unsafe { ic_write_u16(0x204, 1) };
    } else if caps & RSN_CAP_MFPR != 0 {
        let suffix = if unsafe { rsn_profile_u32(profile, 52) } != 0 {
            c", will try fallback with WPA IE".as_ptr()
        } else {
            c"".as_ptr()
        };
        unsafe {
            wifi_log(
                1,
                32,
                2,
                c"PMF required but TKIP-only pairwise in RSN IE%s"
                    .as_ptr()
                    .cast(),
                suffix,
            )
        };
        return 0;
    } else if !rsn_legacy_pmf_cipher(unsafe { ic_u8(0x200) })
        && (matches!(akm, AKM_OWE | AKM_SAE_EXT_KEY | AKM_SAE | AKM_FT_SAE)
            || akm == AKM_FT_SAE | AKM_SAE_EXT_KEY | AKM_SAE)
    {
        unsafe {
            wifi_log(
                1,
                32,
                2,
                c"Rejecting PMF incapable ciphers for OWE/WPA3-Personal only auth mode"
                    .as_ptr()
                    .cast(),
            )
        };
        return 0;
    } else {
        unsafe {
            wifi_log(
                1,
                32,
                2,
                c"Pairwise cipher must be AES-CCM/GCM for PMF %d,  Disable PMF for this connection."
                    .as_ptr()
                    .cast(),
                c_int::from(ic_u8(0x1fe)),
            );
            ic_write_u16(0x204, 0);
        }
    }

    if caps & RSN_CAP_SPP_AMSDU_CAPABLE != 0 {
        unsafe { ptr::write(profile.add(125), 1) };
    }
    if caps & RSN_CAP_SPP_AMSDU_REQUIRED != 0 {
        unsafe { ptr::write(profile.add(126), 1) };
    }

    let wpa2_cb = unsafe { ic_u32(0x1b8) } != 0;
    let pmf_config = unsafe { ic_u16(0x204) } != 0;

    if unsafe { sta_is_wifi_ent_enabled() } != 0
        && akm & AKM_8021X_SUITE_B_192 != 0
        && wpa2_cb
        && pmf_config
        && caps & RSN_CAP_MFPR != 0
    {
        unsafe {
            ic_write_u8(0x1fd, 0x0d);
            ptr::write(profile.add(124), 10);
        }
    } else if akm & AKM_DPP != 0
        && pmf_enabled != 0
        && caps & RSN_CAP_MFPC != 0
        && unsafe { ic_u8(0x2f4) } != 0
    {
        unsafe {
            ic_write_u8(0x1fd, 0x11);
            ptr::write(profile.add(124), 13);
        }
    } else if akm & (AKM_FT_SAE | AKM_SAE_EXT_KEY | AKM_SAE) != 0 {
        let mut rejected: Option<(*const u8, u32)> = None;
        if unsafe { sta_is_wpa3_enabled() } == 0 || !pmf_config || unsafe { ic_u8(0x200) } == 1 {
            if akm & AKM_PSK_SHA256 != 0 {
                unsafe {
                    wifi_log(
                        1,
                        4,
                        4,
                        c"AP does not fulfill WPA3 requirements. Using auth WPA2_AUTH_PSK_SHA256"
                            .as_ptr()
                            .cast(),
                    );
                    ic_write_u8(0x1fd, 8);
                    ptr::write(profile.add(124), 3);
                }
            } else if akm & AKM_PSK != 0 {
                unsafe {
                    wifi_log(
                        1,
                        4,
                        4,
                        c"AP does not fulfill WPA3 requirements. Using auth WPA2_AUTH_PSK"
                            .as_ptr()
                            .cast(),
                    );
                    ic_write_u8(0x1fd, 5);
                    ptr::write(profile.add(124), 3);
                }
            } else {
                rejected = Some((
                    c"AP does not fulfill WPA3 requirements Invalid AP configuration".as_ptr(),
                    4,
                ));
            }
        } else if caps & RSN_CAP_MFPC != 0 && akm & (AKM_FT_PSK | AKM_PSK_SHA256 | AKM_PSK) != 0 {
            // Retail leaves the selection once SAE-EXT-KEY, or FT-SAE with 802.11r, is chosen; only
            // the other paths fall through to plain SAE.
            let mut chosen = false;
            if akm & AKM_SAE_EXT_KEY != 0 {
                unsafe {
                    ic_write_u16(0x1fc, 0x1006);
                    ptr::write(profile.add(124), 7);
                }
                chosen = true;
            } else if akm & AKM_FT_SAE != 0 {
                if unsafe { nvs_u8(0x414) } != 0 && unsafe { sta_is_11r_enabled() } != 0 {
                    unsafe {
                        ic_write_u16(0x1fc, 0x1206);
                        ptr::write(profile.add(124), 7);
                    }
                    chosen = true;
                } else if akm & AKM_SAE == 0 {
                    if akm & (AKM_PSK_SHA256 | AKM_PSK) != 0 {
                        unsafe {
                            ic_write_u8(0x1fd, if akm & AKM_PSK_SHA256 != 0 { 8 } else { 5 });
                            wifi_log(
                                1,
                                4,
                                2,
                                c"FT-SAE present but FT disabled, falling back to WPA2-PSK"
                                    .as_ptr()
                                    .cast(),
                            );
                            ptr::write(profile.add(124), 3);
                        }
                    } else {
                        rejected = Some((
                            c"Only FT AKMs present but FT disabled, cannot connect".as_ptr(),
                            2,
                        ));
                    }
                }
            }
            if !chosen && rejected.is_none() && akm & AKM_SAE != 0 {
                unsafe {
                    ic_write_u16(0x1fc, 0x0906);
                    ptr::write(profile.add(124), 7);
                }
            }
        } else if caps & RSN_CAP_MFPR != 0 {
            if akm & AKM_SAE_EXT_KEY != 0 {
                unsafe { ic_write_u8(0x1fd, 0x10) };
            } else if akm & AKM_FT_SAE != 0 {
                if unsafe { nvs_u8(0x414) } != 0 && unsafe { sta_is_11r_enabled() } != 0 {
                    unsafe { ic_write_u8(0x1fd, 0x12) };
                } else if akm & AKM_SAE != 0 {
                    unsafe { ic_write_u8(0x1fd, 9) };
                } else {
                    rejected = Some((
                        c"FT-SAE present but FT disabled, cannot use WPA3-only profile".as_ptr(),
                        2,
                    ));
                }
            } else if akm & AKM_SAE != 0 {
                unsafe { ic_write_u8(0x1fd, 9) };
            }
            if rejected.is_none() {
                unsafe {
                    ic_write_u8(0x1fc, 6);
                    ptr::write(profile.add(124), 6);
                }
            }
        } else {
            rejected = Some((
                c"WPA3 AP does not have PMF-required capability in RSNE".as_ptr(),
                4,
            ));
        }
        if let Some((message, level)) = rejected {
            unsafe {
                wifi_log(1, 4, level, message.cast());
                ic_write_u8(0x1fd, AUTHMODE_INVALID);
            }
            return unsafe { rsn_incompatible(profile) };
        }
    } else if akm & AKM_OWE != 0 && pmf_enabled != 0 {
        if caps & RSN_CAP_MFPR == 0 {
            unsafe {
                wifi_log(
                    1,
                    4,
                    4,
                    c"Rejecting OWE AP as it does not advertise PMF-required RSN capability"
                        .as_ptr()
                        .cast(),
                );
                ic_write_u8(0x1fd, AUTHMODE_INVALID);
            }
            return unsafe { rsn_incompatible(profile) };
        }
        unsafe {
            ic_write_u16(0x1fc, 0x0f09);
            ptr::write(profile.add(124), 9);
        }
    } else if unsafe { sta_is_wifi_ent_enabled() } != 0
        && wpa2_cb
        && akm & (AKM_8021X_SHA256 | AKM_8021X) != 0
    {
        if !pmf_config || unsafe { ic_u8(0x200) } == 1 {
            unsafe {
                ic_write_u8(0x1fd, if akm & AKM_8021X_SHA256 != 0 { 0x0a } else { 4 });
                ptr::write(profile.add(124), 5);
            }
        } else if akm & AKM_8021X_SHA256 == 0 {
            unsafe {
                ic_write_u8(0x1fd, 4);
                ptr::write(profile.add(124), 5);
            }
        } else if unsafe { rsn_profile_u32(profile, 52) } != 0 {
            unsafe {
                ic_write_u8(0x1fd, 0x0a);
                ptr::write(profile.add(124), 5);
            }
        } else {
            let mode = if akm == AKM_8021X_SHA256 && caps & RSN_CAP_MFPR != 0 {
                14
            } else if caps & RSN_CAP_MFPC != 0 {
                15
            } else {
                5
            };
            unsafe {
                ptr::write(profile.add(124), mode);
                ic_write_u8(0x1fd, 0x0a);
            }
        }
    } else if akm & AKM_FT_PSK != 0 {
        if unsafe { nvs_u8(0x414) } != 0 && unsafe { sta_is_11r_enabled() } != 0 {
            unsafe {
                ic_write_u16(0x1fc, 0x0e08);
                ptr::write(profile.add(124), 3);
            }
        } else if akm & AKM_PSK_SHA256 != 0 {
            unsafe {
                wifi_log(
                    1,
                    4,
                    2,
                    c"FT-PSK present but FT disabled, falling back to WPA2-PSK"
                        .as_ptr()
                        .cast(),
                );
                ic_write_u8(0x1fd, 8);
                ptr::write(profile.add(124), 3);
            }
        } else if akm & AKM_PSK != 0 {
            unsafe {
                wifi_log(
                    1,
                    4,
                    2,
                    c"FT-PSK present but FT disabled, falling back to WPA2-PSK"
                        .as_ptr()
                        .cast(),
                );
                ic_write_u8(0x1fd, 5);
                ptr::write(profile.add(124), 3);
            }
        } else {
            unsafe {
                wifi_log(
                    1,
                    4,
                    2,
                    c"FT-PSK present but FT disabled, cannot connect"
                        .as_ptr()
                        .cast(),
                );
                ic_write_u8(0x1fd, AUTHMODE_INVALID);
            }
            return unsafe { rsn_incompatible(profile) };
        }
    } else if akm & AKM_PSK_SHA256 != 0 {
        unsafe {
            ic_write_u8(0x1fd, 8);
            ptr::write(profile.add(124), 3);
        }
    } else if akm & AKM_PSK != 0 {
        unsafe {
            ic_write_u8(0x1fd, 5);
            ptr::write(profile.add(124), 3);
        }
    } else if akm & AKM_DPP != 0 && pmf_enabled != 0 {
        if caps & RSN_CAP_MFPR == 0 {
            unsafe {
                wifi_log(
                    1,
                    4,
                    4,
                    c"Rejecting DPP AP as it does not advertise PMF-required RSN capability"
                        .as_ptr()
                        .cast(),
                );
                ic_write_u8(0x1fd, AUTHMODE_INVALID);
            }
            return unsafe { rsn_incompatible(profile) };
        }
        if unsafe { ic_u8(0x2f4) } != 0 {
            unsafe {
                ic_write_u8(0x1fd, 0x11);
                ptr::write(profile.add(124), 13);
            }
        } else {
            unsafe {
                wifi_log(
                    1,
                    4,
                    4,
                    c"DPP-only AP but no DPP credentials".as_ptr().cast(),
                );
                ic_write_u8(0x1fd, AUTHMODE_INVALID);
            }
            return unsafe { rsn_incompatible(profile) };
        }
    }

    let authmode = unsafe { ic_u8(0x1fd) };
    if wpa2_cb {
        if authmode != 4 && authmode != 0x0a && authmode != 0x0d {
            unsafe {
                wifi_log(
                    1,
                    8,
                    4,
                    c"AKM mismatch: AP is not Enterprise".as_ptr().cast(),
                )
            };
            return unsafe { rsn_incompatible(profile) };
        }
    } else if authmode == AUTHMODE_INVALID {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                if akm & (AKM_8021X_SUITE_B_192 | AKM_8021X_SHA256 | AKM_8021X) != 0 {
                    c"AKM mismatch: AP is Enterprise".as_ptr().cast()
                } else {
                    c"invalid akm".as_ptr().cast()
                },
            )
        };
        return unsafe { rsn_incompatible(profile) };
    }

    if authmode == 0x0f {
        if unsafe { nvs_u8(0x415) } == 0 {
            unsafe {
                ptr::write(profile.add(136), 1);
                wifi_log(
                    1,
                    8,
                    4,
                    c"OWE beacon received but OWE is not enabled"
                        .as_ptr()
                        .cast(),
                );
            }
            return 0;
        }
    } else if authmode == AUTHMODE_INVALID {
        return unsafe { rsn_incompatible(profile) };
    }

    if default_akm || default_pairwise {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"RSNE no completed: akm=%d pairwise=%d".as_ptr().cast(),
                c_int::from(default_akm),
                c_int::from(default_pairwise),
            );
            ic_write_u8(0x203, 0);
        }
    } else {
        unsafe { ic_write_u8(0x203, 1) };
    }

    if unsafe { ic_u8(0x1fe) } == 1 {
        let mode = unsafe { ptr::read(profile.add(124)) };
        if mode == 3 {
            unsafe {
                wifi_log(
                    1,
                    32,
                    2,
                    c"TKIP-only pairwise in RSN IE, downgrading WPA2-PSK to WPA-PSK"
                        .as_ptr()
                        .cast(),
                );
                ptr::write(profile.add(124), 2);
            }
        } else if mode == 5 {
            unsafe {
                wifi_log(
                    1,
                    32,
                    2,
                    c"TKIP-only pairwise in RSN IE, downgrading WPA2-Enterprise to WPA-Enterprise"
                        .as_ptr()
                        .cast(),
                );
                ptr::write(profile.add(124), 16);
            }
        }
    }

    let threshold = u32::from(unsafe { ic_u8(0x293) });
    if threshold == 0 {
        return 1;
    }
    if wpa2_cb && (akm == AKM_8021X || caps & RSN_CAP_MFPR == 0) {
        unsafe {
            wifi_log(1, 4, 4, c"Received WPA3-Enterprise disable transition bit, required authmode is greater than WPA2".as_ptr().cast());
            ptr::write(&raw mut g_authmode_threshold_failure, 1);
        }
        return 0;
    }
    let mode = unsafe { ptr::read(profile.add(124)) };
    if mode == 6 || mode == 7 {
        return threshold as c_int;
    }
    unsafe {
        wifi_log(1, 4, 4, c"Received WPA3-Personal disable transition bit, required authmode is greater than WPA2".as_ptr().cast());
        ptr::write(&raw mut g_authmode_threshold_failure, 1);
    }
    0
}

#[cfg(port_name = "ieee80211_parse_beacon")]
#[inline(always)]
unsafe fn beacon_load_u16(p: *const u8) -> u16 {
    u16::from(unsafe { ptr::read(p) }) | (u16::from(unsafe { ptr::read(p.add(1)) }) << 8)
}

#[cfg(port_name = "ieee80211_parse_beacon")]
#[inline(always)]
unsafe fn beacon_load_u32(p: *const u8) -> u32 {
    u32::from(unsafe { ptr::read(p) })
        | (u32::from(unsafe { ptr::read(p.add(1)) }) << 8)
        | (u32::from(unsafe { ptr::read(p.add(2)) }) << 16)
        | (u32::from(unsafe { ptr::read(p.add(3)) }) << 24)
}

#[cfg(port_name = "ieee80211_parse_beacon")]
#[inline(always)]
unsafe fn beacon_store_u16(p: *mut u8, value: u16) {
    unsafe {
        ptr::write(p, value as u8);
        ptr::write(p.add(1), (value >> 8) as u8);
    }
}

#[cfg(port_name = "ieee80211_parse_beacon")]
#[inline(always)]
unsafe fn beacon_store_u32(p: *mut u8, value: u32) {
    unsafe { ptr::write_unaligned(p.cast(), value) };
}

#[cfg(port_name = "ieee80211_parse_beacon")]
#[inline(always)]
unsafe fn parse_beacon_pointer(p: *const u8) -> *mut u8 {
    unsafe { beacon_load_u32(p) as usize as *mut u8 }
}

#[cfg(port_name = "ieee80211_parse_beacon")]
#[inline(always)]
unsafe fn beacon_store_pointer(p: *mut u8, value: *const u8) {
    unsafe { beacon_store_u32(p, value as usize as u32) };
}

#[cfg(port_name = "ieee80211_parse_beacon")]
#[inline(always)]
unsafe fn beacon_override_enabled() -> bool {
    unsafe { nvs_u8(0x4a8) == 0 && nvs_u8(0x360) != 0 }
}

#[cfg(port_name = "ieee80211_parse_beacon")]
unsafe fn beacon_parse_vendor(
    context: *mut u8,
    output: *mut u8,
    ie: *mut u8,
    sender: *const u8,
    doubled: u32,
    argument: c_int,
) {
    let mut length = u32::from(unsafe { ptr::read(ie.add(1)) });
    if length > 3 && unsafe { beacon_load_u32(ie.add(2)) } == 0x01f2_5000 {
        unsafe { beacon_store_pointer(output.add(52), ie) };
        return;
    }
    if unsafe { is_rsne_override_oui(ie) } != 0 && unsafe { beacon_override_enabled() } {
        unsafe { beacon_store_pointer(output.add(152), ie) };
        return;
    }
    if length > 3 {
        let kind = unsafe { beacon_load_u32(ie.add(2)) };
        if kind == 0x2b9a_6f50 && unsafe { beacon_override_enabled() } {
            unsafe { beacon_store_pointer(output.add(156), ie) };
            return;
        }
        if length > 5 && kind == 0x02f2_5000 && unsafe { ptr::read(ie.add(6)) } <= 1 {
            unsafe { beacon_store_pointer(output.add(64), ie) };
            return;
        }
        if kind == 0x04f2_5000 {
            unsafe { beacon_store_pointer(output.add(80), ie) };
            return;
        }
        if kind == 0x1c9a_6f50 {
            unsafe { beacon_store_pointer(output.add(128), ie) };
            return;
        }
    }

    if unsafe { ic_u32(0x2a8) } != 0
        && length > 3
        && unsafe { beacon_load_u32(ie.add(2)) } == 0x0734_fe18
    {
        unsafe {
            ptr::write(output.add(112), 1);
            memcpy(output.add(148).cast(), ie.add(7).cast(), 4);
        }
        return;
    }

    if unsafe { ic_u32(0x74) } != 0 {
        let raw = unsafe { beacon_load_u32((&raw const esp_mesh_quick_funcs).add(8)) };
        let matches: unsafe extern "C" fn(*const u8, *const u8) -> c_int =
            unsafe { mem::transmute(raw as usize) };
        if unsafe { matches(ie, sender) } == 0 {
            const SLOTS: [usize; 8] = [76, 84, 88, 92, 96, 100, 80, 104];
            const OFFSETS: [usize; 8] = [84, 36, 88, 92, 96, 100, 104, 108];
            for index in 0..SLOTS.len() {
                let raw =
                    unsafe { beacon_load_u32((&raw const esp_mesh_quick_funcs).add(SLOTS[index])) };
                let test: unsafe extern "C" fn(*const u8) -> c_int =
                    unsafe { mem::transmute(raw as usize) };
                if unsafe { test(ie) } != 0 {
                    let value = if index == 1 { unsafe { ie.add(7) } } else { ie };
                    unsafe { beacon_store_pointer(output.add(OFFSETS[index]), value) };
                    break;
                }
            }
            return;
        }
    }

    length = u32::from(unsafe { ptr::read(ie.add(1)) });
    if length > 3 {
        let kind = unsafe { beacon_load_u32(ie.add(2)) };
        if kind == 0x0334_fe18 {
            return;
        }
        if kind == 0xdd34_fe18 {
            let raw = unsafe { ic_u32(0x9c) };
            if raw != 0 {
                let callback: unsafe extern "C" fn(u8, *const u8, *const u8, *const u8, u8, c_int) =
                    unsafe { mem::transmute(raw as usize) };
                unsafe {
                    callback(
                        doubled as u8,
                        sender,
                        ie.add(7),
                        ie.add(10),
                        length.wrapping_sub(8) as u8,
                        argument,
                    )
                };
            }
            return;
        }
    }

    let vap = unsafe { parse_beacon_pointer(context) };
    if unsafe { beacon_load_u32(vap.add(0x144)) } & 0x1000_0000 == 0 {
        if length > 3 && unsafe { beacon_load_u32(ie.add(2)) } & 0x00ff_ffff != 0x0034_fe18 {
            let raw = unsafe { ic_u32(0xc8) };
            if raw != 0 {
                let callback: unsafe extern "C" fn(*mut c_void, u32, *const u8, *const u8, c_int) =
                    unsafe { mem::transmute(raw as usize) };
                unsafe { callback(ic_pointer(0xcc), doubled, sender, ie, argument) };
            }
        }
    } else if length > 3 {
        let kind = unsafe { beacon_load_u32(ie.add(2)) };
        if (kind == 0x334c_9000 && unsafe { parse_beacon_pointer(output.add(68)) }.is_null())
            || (kind == 0x344c_9000 && unsafe { parse_beacon_pointer(output.add(72)) }.is_null())
        {
            unsafe { beacon_store_pointer(output.add(68), ie) };
        }
    }
}

#[cfg(port_name = "ieee80211_parse_beacon")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_parse_beacon(
    context: *mut u8,
    rx: *mut u8,
    output: *mut u8,
    selector: u32,
    argument: c_int,
) -> c_int {
    trace_entry!(ieee80211_parse_beacon);
    if context.is_null() || unsafe { beacon_load_u32(context) } == 0 {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_input.c".as_ptr(),
                663,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }

    let body_length = u32::from(unsafe { beacon_load_u16(rx.add(0x16)) });
    let descriptor = unsafe { parse_beacon_pointer(rx.add(4)) };
    let frame = unsafe { parse_beacon_pointer(descriptor.add(4)) };
    if body_length <= 11 {
        return 1;
    }
    unsafe { memset(output.add(4).cast(), 0, 156) };

    let sender = unsafe { frame.add(10) };
    let mut ie = unsafe { frame.add(36) };
    let mut remaining = body_length as c_int - 12;
    unsafe {
        beacon_store_u32(output.add(144), argument as u32);
        beacon_store_pointer(output.add(28), frame.add(24));
        beacon_store_pointer(output, sender);
        beacon_store_u16(output.add(10), beacon_load_u16(frame.add(32)));
        beacon_store_u16(output.add(6), beacon_load_u16(frame.add(34)));
    }
    let metadata = unsafe { parse_beacon_pointer(rx.add(0x2c)) };
    let mut channel = u32::from(unsafe { ptr::read(metadata.add(8)) });
    unsafe {
        ptr::write(output.add(5), channel as u8);
        ptr::write(output.add(4), channel as u8);
        beacon_store_u32(output.add(20), remaining as u32);
        beacon_store_pointer(output.add(16), ie);
    }

    let mut seen_ssid = false;
    let mut seen_ds = false;
    let doubled = selector.wrapping_shl(1);
    while remaining > 1 {
        let length = u32::from(unsafe { ptr::read(ie.add(1)) });
        if length + 1 >= remaining as u32 {
            return 1;
        }
        match unsafe { ptr::read(ie) } {
            0 => {
                if !seen_ssid {
                    unsafe { beacon_store_pointer(output.add(36), ie) };
                    seen_ssid = true;
                }
            }
            1 => unsafe { beacon_store_pointer(output.add(40), ie) },
            3 => {
                unsafe { ptr::write(output.add(4), ptr::read(ie.add(2))) };
                seen_ds = true;
            }
            5 => unsafe {
                beacon_store_pointer(output.add(24), ie);
                let base = parse_beacon_pointer(parse_beacon_pointer(rx.add(4)).add(4));
                ptr::write(
                    output.add(12),
                    (ie as usize).wrapping_sub(base as usize) as u8,
                );
            },
            7 => unsafe { beacon_store_pointer(output.add(32), ie) },
            37 => unsafe { beacon_store_pointer(output.add(76), ie) },
            42 => {
                if length == 1 {
                    unsafe {
                        beacon_store_u16(output.add(8), 0x100 | u16::from(ptr::read(ie.add(2))))
                    };
                }
            }
            45 => unsafe { beacon_store_pointer(output.add(68), ie) },
            48 => unsafe { beacon_store_pointer(output.add(60), ie) },
            50 => unsafe { beacon_store_pointer(output.add(44), ie) },
            61 => unsafe { beacon_store_pointer(output.add(72), ie) },
            68 => unsafe { beacon_store_pointer(output.add(56), ie) },
            74 => unsafe { beacon_store_pointer(output.add(116), ie) },
            127 => unsafe { beacon_store_pointer(output.add(120), ie) },
            221 => unsafe { beacon_parse_vendor(context, output, ie, sender, doubled, argument) },
            244 => unsafe { beacon_store_pointer(output.add(132), ie) },
            _ => {}
        }
        let step = u32::from(unsafe { ptr::read(ie.add(1)) }) + 2;
        remaining -= step as c_int;
        ie = unsafe { ie.add(step as usize) };
    }

    let rates = unsafe { parse_beacon_pointer(output.add(40)) };
    let mut result = if rates.is_null() {
        2
    } else {
        let rates_length = u32::from(unsafe { ptr::read(rates.add(1)) });
        let extended = unsafe { parse_beacon_pointer(output.add(44)) };
        let mut value = if rates_length >= 16 { 2 } else { 0 };
        if !extended.is_null()
            && c_int::from(unsafe { ptr::read(extended.add(1)) }) > 15 - rates_length as c_int
        {
            value |= 4;
        }
        value
    };
    let ssid = unsafe { parse_beacon_pointer(output.add(36)) };
    if ssid.is_null() || unsafe { ptr::read(ssid.add(1)) } > 32 {
        result |= 8;
    }
    let country = unsafe { parse_beacon_pointer(output.add(32)) };
    if !country.is_null() && unsafe { ptr::read(country.add(1)) } <= 2 {
        unsafe { beacon_store_u32(output.add(32), 0) };
    }
    if unsafe { ic_u32(0x74) } != 0 {
        let csa = unsafe { parse_beacon_pointer(output.add(76)) };
        if !csa.is_null() && unsafe { ptr::read(csa.add(1)) } <= 2 {
            result |= 128;
        }
    }
    let htcap = unsafe { parse_beacon_pointer(output.add(68)) };
    if !htcap.is_null()
        && unsafe { ptr::read(htcap.add(1)) }
            < if unsafe { ptr::read(htcap) } == 221 {
                30
            } else {
                26
            }
    {
        unsafe { beacon_store_u32(output.add(68), 0) };
    }
    let htinfo = unsafe { parse_beacon_pointer(output.add(72)) };
    if htinfo.is_null() {
        if !seen_ds {
            let control = unsafe { parse_beacon_pointer(rx.add(0x2c)) };
            unsafe { ptr::write(output.add(4), ptr::read(control.add(8))) };
        }
    } else {
        if unsafe { ptr::read(htinfo.add(1)) }
            < if unsafe { ptr::read(htinfo) } == 221 {
                26
            } else {
                22
            }
        {
            unsafe { beacon_store_u32(output.add(72), 0) };
        }
        if !seen_ds {
            let mut current = unsafe { parse_beacon_pointer(output.add(72)) };
            if !current.is_null() {
                if unsafe { ptr::read(current) } == 221 {
                    current = unsafe { current.add(4) };
                }
                let candidate = unsafe { ptr::read(current.add(2)) };
                if unsafe { ieee80211_regdomain_chan_in_range_external(u32::from(candidate)) } != 0
                {
                    unsafe { ptr::write(output.add(4), candidate) };
                }
            }
        }
    }
    channel = u32::from(unsafe { ptr::read(output.add(4)) });
    if unsafe { ieee80211_regdomain_chan_in_range_external(channel) } != 0 {
        return result;
    }
    unsafe {
        wifi_log(
            1,
            8,
            4,
            c"illegal channel number in ap ds, drop it , dsss is %d"
                .as_ptr()
                .cast(),
            channel,
        )
    };
    -1
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_u16(p: *const u8) -> u16 {
    u16::from(unsafe { ptr::read(p) }) | (u16::from(unsafe { ptr::read(p.add(1)) }) << 8)
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_u32(p: *const u8) -> u32 {
    u32::from(unsafe { ptr::read(p) })
        | (u32::from(unsafe { ptr::read(p.add(1)) }) << 8)
        | (u32::from(unsafe { ptr::read(p.add(2)) }) << 16)
        | (u32::from(unsafe { ptr::read(p.add(3)) }) << 24)
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_i32(p: *const u8) -> i32 {
    unsafe { spc_u32(p) as i32 }
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_put_u32(p: *mut u8, value: u32) {
    unsafe {
        ptr::write(p, value as u8);
        ptr::write(p.add(1), (value >> 8) as u8);
        ptr::write(p.add(2), (value >> 16) as u8);
        ptr::write(p.add(3), (value >> 24) as u8);
    }
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_ptr(p: *const u8) -> *mut u8 {
    unsafe { spc_u32(p) as usize as *mut u8 }
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_nvs() -> *mut u8 {
    unsafe { ptr::read(&raw const g_wifi_nvs) }
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_vif() -> *mut u8 {
    unsafe { spc_ptr((&raw const g_ic).cast::<u8>().add(0x10)) }
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_set_privacy(enabled: bool) {
    let vif = unsafe { spc_vif() };
    let flags = unsafe { spc_u32(vif.add(0xa4)) };
    unsafe {
        spc_put_u32(
            vif.add(0xa4),
            if enabled { flags | 0x10 } else { flags & !0x10 },
        )
    };
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_parse_rsn(profile: *mut u8, ie: *const u8) -> c_int {
    let result = unsafe { ieee80211_parse_rsn_external(profile, ie) };
    unsafe {
        ptr::write(
            &raw mut g_authmode_incompatible,
            ptr::read(profile.add(136)),
        )
    };
    result
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_rsn_ext_parser() -> Option<unsafe extern "C" fn(*const u8, u32, *mut u8) -> c_int> {
    let table = unsafe { spc_ptr((&raw const g_ic).cast::<u8>().add(0x1b4)) };
    if table.is_null() {
        None
    } else {
        let raw = unsafe { spc_u32(table.add(60)) };
        if raw == 0 {
            None
        } else {
            Some(unsafe { mem::transmute(raw as usize) })
        }
    }
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_wep_parser() -> Option<unsafe extern "C" fn(*const u8, *mut u32) -> *mut u8> {
    let table = unsafe { spc_ptr((&raw const g_ic).cast::<u8>().add(0x1b4)) };
    if table.is_null() {
        None
    } else {
        let raw = unsafe { spc_u32(table.add(56)) };
        if raw == 0 {
            None
        } else {
            Some(unsafe { mem::transmute(raw as usize) })
        }
    }
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_free(p: *mut u8) {
    let table = unsafe { ptr::read(&raw const g_osi_funcs_p) };
    let raw = unsafe { spc_u32(table.add(0xb0)) };
    let free_fn: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(raw as usize) };
    unsafe { free_fn(p.cast()) };
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_misc_has_config() -> bool {
    let misc = unsafe { ptr::read(&raw const g_misc_nvs) };
    if unsafe { spc_u32(misc.add(4)) } == 0 {
        false
    } else {
        let mode = unsafe { spc_u32(misc.add(8)) };
        mode != 0 && mode != 3
    }
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_incompatible() -> c_int {
    unsafe { ptr::write(&raw mut g_authmode_incompatible, 1) };
    0
}

#[cfg(port_name = "scan_profile_check")]
#[inline(always)]
unsafe fn spc_threshold_failure() -> c_int {
    unsafe { ptr::write(&raw mut g_authmode_threshold_failure, 1) };
    0
}

#[cfg(port_name = "scan_profile_check")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_profile_check(
    frame: *const u8,
    profile: *mut u8,
    _unused: u32,
    skip_bssid_check: u32,
) -> c_int {
    trace_entry!(scan_profile_check);
    let mut rsn_ext = [0u8; 36];
    let mut nvs = unsafe { spc_nvs() };
    let reject_wpa = if unsafe { ptr::read(nvs.add(0x361)) } != 0 {
        1
    } else {
        u32::from(unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x293)) })
    };
    if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(24)) } == 2 {
        return 1;
    }

    if unsafe { ptr::read(nvs.add(0x415)) } != 0 {
        let owe = unsafe { sta_get_owe_data() };
        if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x299)) } != 0
            && unsafe { spc_u16(profile.add(6)) } & 0x10 == 0
            && unsafe { spc_u32(profile.add(128)) } == 0
        {
            unsafe {
                wifi_log(
                    1,
                    8,
                    4,
                    c"OWE transition is disabled, reject legacy open bss profile"
                        .as_ptr()
                        .cast(),
                )
            };
            return unsafe { spc_threshold_failure() };
        }
        let owe_len = unsafe { spc_i32(owe) };
        if owe_len > 0 {
            let current = unsafe { spc_nvs() };
            if owe_len as u32 == unsafe { spc_u32(current.add(4)) }
                && unsafe { memcmp(current.add(8).cast(), owe.add(4).cast(), owe_len as usize) }
                    == 0
            {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        1,
                        c"Error : SSID of open and owe bss are same".as_ptr().cast(),
                    )
                };
                return 0;
            }
        }
        let mut opclass = 0u8;
        let mut channel = 0u8;
        if unsafe {
            scan_parse_owe_opclass_chan(
                spc_ptr(profile.add(128)),
                &raw mut opclass,
                &raw mut channel,
            )
        } != 0
        {
            unsafe { scan_add_owe_channel(channel) };
        }
    }

    let ssid = unsafe { spc_ptr(profile.add(36)) };
    if unsafe { scan_check_hidden(ssid) } == 0 {
        let length = unsafe { spc_u32(nvs.add(4)) };
        if length != u32::from(unsafe { ptr::read(ssid.add(1)) })
            || unsafe { memcmp(nvs.add(8).cast(), ssid.add(2).cast(), length as usize) } != 0
        {
            return 0;
        }
    }
    nvs = unsafe { spc_nvs() };
    if unsafe { ptr::read(nvs.add(0x92)) } != 0
        && skip_bssid_check == 0
        && unsafe { memcmp(nvs.add(0x93).cast(), frame.add(16).cast(), 6) } != 0
    {
        return 0;
    }
    let capability = unsafe { spc_u16(profile.add(6)) };
    if capability & 2 != 0 {
        return unsafe { spc_incompatible() };
    }
    let mut vif = unsafe { spc_vif() };
    if unsafe { ptr::read(vif.add(0x140)) } == 5 {
        return 1;
    }
    let state = unsafe { spc_u32(vif.add(0x98)) };
    if (2..=3).contains(&state) || state == 5 {
        return 0;
    }

    unsafe { ptr::write(profile.add(124), 0) };
    if unsafe { spc_u32(profile.add(60)) } != 0
        || unsafe { spc_u32(profile.add(52)) } != 0
        || unsafe { spc_u32(profile.add(152)) } != 0
    {
        let mut alt_ok = 0;
        let mut rsn_ok = 0;
        unsafe { scan_reset_cipher_and_akm_external() };
        vif = unsafe { spc_vif() };
        unsafe { ptr::write(profile.add(124), 5) };
        let flags = unsafe { spc_u32(vif.add(0xa4)) } & !0x10;
        let mut ie = unsafe { spc_ptr(profile.add(152)) };
        unsafe { spc_put_u32(vif.add(0xa4), flags) };
        if !ie.is_null() {
            let current = unsafe { spc_nvs() };
            if unsafe { ptr::read(current.add(0x4a8)) } == 0
                && unsafe { ptr::read(current.add(0x360)) } != 0
            {
                unsafe { spc_put_u32(vif.add(0xa4), flags | 0x10) };
                alt_ok = unsafe { spc_parse_rsn(profile, ie) };
                if alt_ok != 0 {
                    let group = unsafe {
                        ieee80211_cipher_name_external(u32::from(ptr::read(
                            (&raw const g_ic).cast::<u8>().add(0x200),
                        )))
                    };
                    let pairwise = unsafe {
                        ieee80211_cipher_name_external(u32::from(ptr::read(
                            (&raw const g_ic).cast::<u8>().add(0x1fe),
                        )))
                    };
                    unsafe {
                        wifi_log(1, 8, 4, c"rsn override valid: gcipher=%s ucipher=%s akm=%d mac=%02x:%02x:%02x:%02x:%02x:%02x".as_ptr().cast(), group, pairwise, u32::from(ptr::read((&raw const g_ic).cast::<u8>().add(0x1fd))), u32::from(ptr::read(frame.add(10))), u32::from(ptr::read(frame.add(11))), u32::from(ptr::read(frame.add(12))), u32::from(ptr::read(frame.add(13))), u32::from(ptr::read(frame.add(14))), u32::from(ptr::read(frame.add(15))))
                    };
                    ie = unsafe { spc_ptr(profile.add(156)) };
                    if ie.is_null() {
                        alt_ok = 0;
                    } else if let Some(parse_ext) = unsafe { spc_rsn_ext_parser() } {
                        if unsafe {
                            parse_ext(
                                ie,
                                u32::from(ptr::read(ie.add(1))) + 2,
                                rsn_ext.as_mut_ptr(),
                            )
                        } != 0
                        {
                            unsafe { wifi_log(1, 4, 4, c"RSNXE parsing failed".as_ptr().cast()) };
                            alt_ok = 0;
                        }
                    } else {
                        unsafe { wifi_log(1, 8, 1, c"null wpa_parse_wpa_ie".as_ptr().cast()) };
                    }
                }
            }
        }
        ie = unsafe { spc_ptr(profile.add(60)) };
        if !ie.is_null() && alt_ok == 0 {
            unsafe { spc_set_privacy(true) };
            rsn_ok = unsafe { spc_parse_rsn(profile, ie) };
            if rsn_ok != 0 {
                let group = unsafe {
                    ieee80211_cipher_name_external(u32::from(ptr::read(
                        (&raw const g_ic).cast::<u8>().add(0x200),
                    )))
                };
                let pairwise = unsafe {
                    ieee80211_cipher_name_external(u32::from(ptr::read(
                        (&raw const g_ic).cast::<u8>().add(0x1fe),
                    )))
                };
                unsafe {
                    wifi_log(1, 8, 4, c"rsn valid: gcipher=%s ucipher=%s akm=%d mac=%02x:%02x:%02x:%02x:%02x:%02x".as_ptr().cast(), group, pairwise, u32::from(ptr::read((&raw const g_ic).cast::<u8>().add(0x1fd))), u32::from(ptr::read(frame.add(10))), u32::from(ptr::read(frame.add(11))), u32::from(ptr::read(frame.add(12))), u32::from(ptr::read(frame.add(13))), u32::from(ptr::read(frame.add(14))), u32::from(ptr::read(frame.add(15))))
                };
            }
        }
        ie = unsafe { spc_ptr(profile.add(132)) };
        if !ie.is_null() && rsn_ok != 0 {
            if let Some(parse_ext) = unsafe { spc_rsn_ext_parser() } {
                if unsafe {
                    parse_ext(
                        ie,
                        u32::from(ptr::read(ie.add(1))) + 2,
                        rsn_ext.as_mut_ptr(),
                    )
                } != 0
                {
                    unsafe { wifi_log(1, 4, 4, c"RSNXE parsing failed".as_ptr().cast()) };
                    return unsafe { spc_incompatible() };
                }
            } else {
                unsafe { wifi_log(1, 8, 1, c"null wpa_parse_wpa_ie".as_ptr().cast()) };
            }
        }
        let has_wpa = unsafe { spc_u32(profile.add(52)) };
        if has_wpa != 0 && reject_wpa == 0 && unsafe { ptr::read(spc_nvs().add(0x364)) } == 0 {
            if alt_ok == 0 {
                if rsn_ok != 0 {
                    if unsafe { ieee80211_parse_wpa(profile) } != 0 {
                        unsafe { scan_reset_cipher_and_akm_external() };
                        unsafe { spc_parse_rsn(profile, spc_ptr(profile.add(60))) };
                        if unsafe { ptr::read(profile.add(124)) } != 7
                            && unsafe { spc_u32((&raw const g_ic).cast::<u8>().add(0x1b8)) } == 0
                        {
                            unsafe {
                                ptr::write(
                                    profile.add(124),
                                    if ptr::read((&raw const g_ic).cast::<u8>().add(0x1fe)) == 1 {
                                        2
                                    } else {
                                        4
                                    },
                                )
                            };
                        }
                    }
                } else {
                    unsafe { scan_reset_cipher_and_akm_external() };
                    unsafe { spc_set_privacy(true) };
                    if unsafe { ieee80211_parse_wpa(profile) } == 0 {
                        unsafe {
                            ptr::write(
                                &raw mut g_authmode_incompatible,
                                ptr::read(profile.add(136)),
                            )
                        };
                        let group = unsafe {
                            ieee80211_cipher_name_external(u32::from(ptr::read(
                                (&raw const g_ic).cast::<u8>().add(0x200),
                            )))
                        };
                        let pairwise = unsafe {
                            ieee80211_cipher_name_external(u32::from(ptr::read(
                                (&raw const g_ic).cast::<u8>().add(0x1fe),
                            )))
                        };
                        unsafe {
                            wifi_log(1, 8, 4, c"wpa invalid: gcipher=%s ucipher=%s akm=%d mac=%02x:%02x:%02x:%02x:%02x:%02x".as_ptr().cast(), group, pairwise, u32::from(ptr::read((&raw const g_ic).cast::<u8>().add(0x1fd))), u32::from(ptr::read(frame.add(10))), u32::from(ptr::read(frame.add(11))), u32::from(ptr::read(frame.add(12))), u32::from(ptr::read(frame.add(13))), u32::from(ptr::read(frame.add(14))), u32::from(ptr::read(frame.add(15))))
                        };
                        return 0;
                    }
                    unsafe {
                        ptr::write(
                            &raw mut g_authmode_incompatible,
                            ptr::read(profile.add(136)),
                        )
                    };
                }
            }
        } else if alt_ok == 0 && rsn_ok == 0 {
            if has_wpa == 0 || reject_wpa == 0 {
                return 0;
            }
            unsafe {
                wifi_log(
                    1,
                    8,
                    4,
                    c"WPA AP beacon recieved but sta has set PMF required configuration"
                        .as_ptr()
                        .cast(),
                )
            };
            return unsafe { spc_incompatible() };
        }
    } else if unsafe { spc_u32(profile.add(56)) } != 0 {
        unsafe { scan_reset_cipher_and_akm_external() };
        unsafe { ieee80211_parse_wapi(profile) };
        unsafe { spc_set_privacy(true) };
    } else if capability & 0x10 != 0 {
        let password = unsafe { nvs.add(0x2f) };
        let mut key_len = unsafe { strlen(password) as u32 };
        let Some(parse_key) = (unsafe { spc_wep_parser() }) else {
            unsafe { wifi_log(1, 8, 1, c"wpa_config_parse_string is null".as_ptr().cast()) };
            return unsafe { spc_incompatible() };
        };
        let key = unsafe { parse_key(password, &raw mut key_len) };
        if key.is_null() {
            unsafe {
                wifi_log(
                    1,
                    8,
                    2,
                    c"WEP key pasrsing failed%s".as_ptr().cast(),
                    spc_nvs().add(0x2f),
                )
            };
            return unsafe { spc_incompatible() };
        }
        let masked_len = key_len & !8;
        if masked_len != 5 {
            unsafe {
                wifi_log(
                    1,
                    8,
                    4,
                    c"Invalid WEP key %s".as_ptr().cast(),
                    spc_nvs().add(0x2f),
                )
            };
            unsafe { spc_free(key) };
            return unsafe { spc_incompatible() };
        }
        unsafe { scan_reset_cipher_and_akm_external() };
        if key_len == masked_len {
            unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x1fe), 7) };
        } else if key_len == 13 {
            unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x1fe), 8) };
        }
        let destination = unsafe { (&raw mut g_ic).cast::<u8>().add(0x1ec) };
        unsafe {
            spc_put_u32(destination, 0);
            spc_put_u32(destination.add(4), 0);
            spc_put_u32(destination.add(8), 0);
            spc_put_u32(destination.add(12), 0);
            memcpy(destination.cast(), key.cast(), key_len as usize);
            spc_free(key);
            spc_set_privacy(true);
            ptr::write(profile.add(124), 1);
        }
    } else {
        unsafe {
            scan_reset_cipher_and_akm_external();
            spc_set_privacy(false);
            ptr::write(profile.add(124), 0);
        }
    }

    let rates = unsafe { spc_ptr(profile.add(44)) };
    if !rates.is_null() {
        let end = u32::from(unsafe { ptr::read(rates.add(1)) }) + 2;
        nvs = unsafe { spc_nvs() };
        for index in 2..end {
            if unsafe { ptr::read(rates.add(index as usize)) } & 127 == 123
                && unsafe { ptr::read(nvs.add(0x417)) } == 0
                && unsafe { ptr::read(profile.add(124)) } == 6
            {
                unsafe {
                    wifi_log(
                        1,
                        4,
                        1,
                        c"Station SAE H2E disabled, which is required by AP"
                            .as_ptr()
                            .cast(),
                    )
                };
                return unsafe { spc_incompatible() };
            }
        }
    }
    if unsafe { spc_u32(profile.add(132)) } != 0 || unsafe { spc_u32(profile.add(156)) } != 0 {
        if unsafe { spc_rsn_ext_parser() }.is_none() {
            unsafe { wifi_log(1, 8, 1, c"null wpa_parse_wpa_ie".as_ptr().cast()) };
        } else {
            nvs = unsafe { spc_nvs() };
            let h2e = unsafe { ptr::read(nvs.add(0x417)) };
            if h2e != 0 && h2e != 3 && rsn_ext[32] & 32 != 0 {
                unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x290), 1) };
            }
            if unsafe { ptr::read(nvs.add(0x418)) } != 2 && rsn_ext[32] & 64 != 0 {
                unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x291), 1) };
            }
        }
    }
    nvs = unsafe { spc_nvs() };
    if (unsafe { ptr::read(nvs.add(0x418)) } == 1
        || unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x292)) } != 0)
        && unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x291)) } == 0
    {
        unsafe {
            wifi_log(
                1,
                4,
                3,
                c"SAE-PK is mandatory but AP does not support it"
                    .as_ptr()
                    .cast(),
            )
        };
        return unsafe { spc_incompatible() };
    }
    let policy = u32::from(unsafe { ptr::read(nvs.add(0x417)) });
    if policy == 1 && unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x290)) } == 0 {
        unsafe {
            wifi_log(
                1,
                4,
                3,
                c"SAE H2E is configured as mandatory but AP does not support it"
                    .as_ptr()
                    .cast(),
            )
        };
        return unsafe { spc_incompatible() };
    }
    if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1fd)) } == 0x10 {
        let ext_bit = u32::from(rsn_ext[32] & 32);
        let policy_index = policy.wrapping_sub(1) as u8;
        if ext_bit == 0 || policy_index > 1 {
            let akm_bits = unsafe { spc_u32(profile.add(140)) };
            let auth = u32::from(unsafe { ptr::read(profile.add(124)) });
            let status = if ext_bit != 0 { c"STA" } else { c"AP" };
            if akm_bits & 512 != 0 {
                if auth == 6 || auth == 7 {
                    unsafe {
                        wifi_log(
                            1,
                            4,
                            3,
                            c"%s does not have H2E enabled. Using SAE to connect"
                                .as_ptr()
                                .cast(),
                            status.as_ptr(),
                        )
                    };
                    unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x1fd), 9) };
                } else {
                    unsafe {
                        wifi_log(1, 4, 1, c"AP's AKM suite is 'SAE Extended Key' but %s does not have H2E enabled".as_ptr().cast(), status.as_ptr())
                    };
                    if ext_bit != 0 && policy_index > 1 {
                        return unsafe { spc_incompatible() };
                    }
                    return 0;
                }
            } else if auth == 7 {
                if akm_bits & 256 != 0 {
                    unsafe {
                        wifi_log(
                            1,
                            4,
                            3,
                            c"%s does not have H2E enabled. Using WPA2-PSK-SHA256 to connect"
                                .as_ptr()
                                .cast(),
                            status.as_ptr(),
                        )
                    };
                    unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x1fd), 8) };
                } else {
                    unsafe {
                        wifi_log(
                            1,
                            4,
                            3,
                            c"%s does not have H2E enabled. Using WPA2-PSK to connect"
                                .as_ptr()
                                .cast(),
                            status.as_ptr(),
                        )
                    };
                    unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x1fd), 5) };
                }
            } else {
                unsafe {
                    wifi_log(
                        1,
                        4,
                        1,
                        c"AP's AKM suite is 'SAE Extended Key' but %s does not have H2E enabled"
                            .as_ptr()
                            .cast(),
                        status.as_ptr(),
                    )
                };
                if ext_bit != 0 && policy_index > 1 {
                    return unsafe { spc_incompatible() };
                }
                return 0;
            }
        }
    }

    if unsafe { ptr::read(profile.add(124)) } == 9 {
        nvs = unsafe { spc_nvs() };
        if unsafe { ptr::read(nvs.add(0x35f)) } == 9 && unsafe { ptr::read(nvs.add(0x415)) } == 0 {
            unsafe { wifi_log(1, 4, 4, c"Authmode is bad".as_ptr().cast()) };
            return unsafe { spc_incompatible() };
        }
        if unsafe { ptr::read(wifi_sta_get_prof_password_external()) } != 0 {
            unsafe {
                wifi_log(
                    1,
                    8,
                    4,
                    c"Rejecting OWE beacon - password configured but OWE doesn't use passwords"
                        .as_ptr()
                        .cast(),
                )
            };
            return unsafe { spc_incompatible() };
        }
    }
    if unsafe { ptr::read(wifi_sta_get_prof_password_external()) } == 0
        && !unsafe { spc_misc_has_config() }
        && unsafe { spc_u32((&raw const g_ic).cast::<u8>().add(0x1b8)) } == 0
        && unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2f4)) } == 0
    {
        let auth = u32::from(unsafe { ptr::read(profile.add(124)) });
        if auth != 0 && auth & 251 != 9 {
            unsafe {
                wifi_log(
                    1,
                    4,
                    4,
                    c"receive encrypted ap, but password is empty and no DPP credentials"
                        .as_ptr()
                        .cast(),
                )
            };
            return unsafe { spc_incompatible() };
        }
    }
    if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1fd)) } == 0x0f
        && unsafe { ptr::read(wifi_sta_get_prof_password_external()) } != 0
    {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"Ignoring OWE beacon, password is notempty."
                    .as_ptr()
                    .cast(),
            )
        };
        return 0;
    }
    if unsafe { ptr::read(profile.add(124)) } == 13
        && unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2f4)) } == 0
    {
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"DPP AP but DPP credentials not configured".as_ptr().cast(),
            )
        };
        return unsafe { spc_incompatible() };
    }
    let has_password = unsafe { ptr::read(wifi_sta_get_prof_password_external()) } != 0;
    let auth = u32::from(unsafe { ptr::read(profile.add(124)) });
    let enterprise = unsafe { spc_u32((&raw const g_ic).cast::<u8>().add(0x1b8)) } != 0;
    let check_enterprise = if !has_password && !unsafe { spc_misc_has_config() } {
        if enterprise {
            true
        } else {
            if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2f4)) } != 0
                && ((2..=4).contains(&auth) || auth == 6 || auth == 7)
            {
                unsafe {
                    wifi_log(
                        1,
                        4,
                        4,
                        c"PSK AP requires password, but only DPP credentials configured"
                            .as_ptr()
                            .cast(),
                    )
                };
                return unsafe { spc_incompatible() };
            }
            false
        }
    } else {
        enterprise
    };
    if check_enterprise && !matches!(auth, 5 | 10 | 14 | 15 | 16) {
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"Enterprise mode enabled, but AP is open/PSK"
                    .as_ptr()
                    .cast(),
            )
        };
        return unsafe { spc_incompatible() };
    }
    nvs = unsafe { spc_nvs() };
    let threshold = u32::from(unsafe { ptr::read(nvs.add(0x35f)) });
    if auth > 17
        || unsafe { cnx_get_authtype_strength_external(auth) }
            < unsafe { cnx_get_authtype_strength_external(threshold) }
    {
        unsafe {
            wifi_log(
                1,
                4,
                2,
                c"authmode threshold failure, ignore!, (recvd, thresh) : (%d, %d)"
                    .as_ptr()
                    .cast(),
                auth,
                threshold,
            )
        };
        return unsafe { spc_threshold_failure() };
    }
    let rssi = unsafe { spc_i32(profile.add(144)) };
    let minimum_rssi = i32::from(unsafe { ptr::read(nvs.add(0x35e)) } as i8);
    if rssi < minimum_rssi {
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"rssi(%d)is below threshold(%d), ignore!".as_ptr().cast(),
                rssi,
                minimum_rssi,
            )
        };
        unsafe { ptr::write(&raw mut g_rssi_threshold_failure, 1) };
        return 0;
    }
    if unsafe { cnx_check_bssid_in_blacklist(frame.add(16)) } == 0 {
        return 1;
    }
    unsafe {
        wifi_log(
            1,
            4,
            4,
            c"find the %02x:%02x:%02x:%02x:%02x:%02x in blacklist.\n"
                .as_ptr()
                .cast(),
            u32::from(ptr::read(frame.add(16))),
            u32::from(ptr::read(frame.add(17))),
            u32::from(ptr::read(frame.add(18))),
            u32::from(ptr::read(frame.add(19))),
            u32::from(ptr::read(frame.add(20))),
            u32::from(ptr::read(frame.add(21))),
        )
    };
    unsafe {
        ptr::write(&raw mut g_in_blacklist_flag, 1);
        ptr::write(&raw mut g_in_blacklist_scanned_again, 1);
    }
    0
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_u16(p: *const u8) -> u16 {
    u16::from(unsafe { ptr::read(p) }) | (u16::from(unsafe { ptr::read(p.add(1)) }) << 8)
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_u32(p: *const u8) -> u32 {
    u32::from(unsafe { ptr::read(p) })
        | (u32::from(unsafe { ptr::read(p.add(1)) }) << 8)
        | (u32::from(unsafe { ptr::read(p.add(2)) }) << 16)
        | (u32::from(unsafe { ptr::read(p.add(3)) }) << 24)
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_put_u32(p: *mut u8, value: u32) {
    unsafe {
        ptr::write(p, value as u8);
        ptr::write(p.add(1), (value >> 8) as u8);
        ptr::write(p.add(2), (value >> 16) as u8);
        ptr::write(p.add(3), (value >> 24) as u8);
    }
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_ptr(p: *const u8) -> *mut u8 {
    unsafe { spb_u32(p) as usize as *mut u8 }
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_element(parsed: *const u8, offset: usize) -> *mut u8 {
    unsafe { spb_ptr(parsed.add(offset)) }
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_nvs() -> *mut u8 {
    unsafe { ptr::read(&raw const g_wifi_nvs) }
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_scan() -> *mut u8 {
    unsafe { ptr::read(&raw const g_scan) }
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_vif() -> *mut u8 {
    unsafe { spb_ptr((&raw const g_ic).cast::<u8>().add(0x10)) }
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_mac_equal(left: *const u8, right: *const u8) -> bool {
    unsafe { memcmp(left.cast(), right.cast(), 6) == 0 }
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
fn spb_passive_channel_bit(channel: u8) -> u32 {
    if channel.wrapping_sub(1) <= 13 {
        1u32.wrapping_shl(u32::from(channel))
    } else {
        let mut offset = i32::from(channel) - 36;
        if offset as u8 <= 28 && offset & 3 == 0 {
            return 1u32.wrapping_shl((offset / 4 + 1) as u32);
        }
        offset = i32::from(channel) - 100;
        if offset as u8 <= 44 && offset & 3 == 0 {
            return 1u32.wrapping_shl((offset / 4 + 9) as u32);
        }
        offset = i32::from(channel) - 149;
        if channel.wrapping_add(107) <= 28 && offset & 3 == 0 {
            return 1u32.wrapping_shl((offset / 4 + 21) as u32);
        }
        1
    }
}

#[cfg(port_name = "scan_parse_beacon")]
unsafe fn spb_timer_disarm(timer: *mut u8) {
    let table = unsafe { ptr::read(&raw const g_osi_funcs_p) };
    let raw = unsafe { spb_u32(table.add(0xe4)) };
    let callback: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(raw as usize) };
    unsafe { callback(timer.cast()) };
}

#[cfg(port_name = "scan_parse_beacon")]
unsafe fn spb_timer_arm(timer: *mut u8, timeout: u32, repeat: bool) {
    let table = unsafe { ptr::read(&raw const g_osi_funcs_p) };
    let raw = unsafe { spb_u32(table.add(0xe0)) };
    let callback: unsafe extern "C" fn(*mut c_void, u32, bool) =
        unsafe { mem::transmute(raw as usize) };
    unsafe { callback(timer.cast(), timeout, repeat) };
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_open_transition(owe_ie: *const u8, bssid: *const u8, in_range: c_int) -> c_int {
    let owe = unsafe { sta_get_owe_data() };
    let vif = unsafe { spb_vif() };
    let vif_state = unsafe { spb_u32(vif.add(0x98)) };
    let length = unsafe { ptr::read(owe_ie.add(1)) };
    if length <= 10 {
        return 0;
    }
    let ssid_length = unsafe { ptr::read(owe_ie.add(12)) };
    // Retail adds in 32 bits, so a length of 246..255 rejects the element (no u8 wrap; a u32 cannot overflow here).
    if u32::from(ssid_length).wrapping_add(10) >= u32::from(length) {
        return 0;
    }
    if unsafe { ptr::read(vif.add(0x140)) } != 5 {
        let owe_bssid = unsafe { owe_ie.add(6) };
        if unsafe { scan_owe_trans_bssid_valid(owe_bssid, bssid) } == 0 {
            return 0;
        }
        let nvs = unsafe { spb_nvs() };
        if u32::from(ssid_length) == unsafe { spb_u32(nvs.add(4)) }
            && unsafe {
                memcmp(
                    nvs.add(8).cast(),
                    owe_ie.add(13).cast(),
                    ssid_length as usize,
                )
            } == 0
        {
            unsafe {
                wifi_log(
                    1,
                    8,
                    1,
                    c"Error : SSID of open and owe bss are same".as_ptr().cast(),
                )
            };
            return 0;
        }
        if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2f6)) } & 2 != 0 {
            if !unsafe { spb_mac_equal(owe.add(78), bssid) }
                || !unsafe { spb_mac_equal(owe.add(72), owe_bssid) }
            {
                unsafe {
                    wifi_log(1, 8, 4, c"OWE and open transition ap bssid mismatch, not treated as OWE transition beacon".as_ptr().cast())
                };
                return 0;
            }
            unsafe { *(&raw mut g_ic).cast::<u8>().add(0x2f5) |= 4 };
        }
        if vif_state != 0 {
            if !unsafe { spb_mac_equal(owe.add(78), bssid) }
                || !unsafe { spb_mac_equal(owe.add(72), owe_bssid) }
            {
                return 0;
            }
        } else {
            unsafe {
                ptr::write(owe.add(85), ptr::read(chm_get_current_channel_external()));
                let count = u32::from(ssid_length.min(32));
                spb_put_u32(owe, count);
                memset(owe.add(4).cast(), 0, 32);
                memcpy(owe.add(4).cast(), owe_ie.add(13).cast(), count as usize);
                memcpy(owe.add(72).cast(), owe_bssid.cast(), 6);
                memcpy(owe.add(78).cast(), bssid.cast(), 6);
                let rc = cnx_rc_search(owe_bssid.cast_mut());
                if !rc.is_null() {
                    let saved = spb_u32(owe);
                    ptr::write(rc.add(0x3cd), saved as u8);
                    memset(rc.add(0x3ce).cast(), 0, 32);
                    memcpy(rc.add(0x3ce).cast(), owe.add(4).cast(), saved as usize);
                }
            }
        }
    }
    if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2f6)) } == 0 {
        unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x2f6), 1) };
    }
    in_range
}

#[cfg(port_name = "scan_parse_beacon")]
#[inline(always)]
unsafe fn spb_owe_transition(parsed: *const u8, bssid: *const u8, open_bssid: *mut u8) -> c_int {
    let owe_ie = unsafe { spb_element(parsed, 128) };
    let owe = unsafe { sta_get_owe_data() };
    let vif = unsafe { spb_vif() };
    let vif_state = unsafe { spb_u32(vif.add(0x98)) };
    let length = unsafe { ptr::read(owe_ie.add(1)) };
    if length <= 10 {
        return 0;
    }
    let ssid_length = unsafe { ptr::read(owe_ie.add(12)) };
    // Retail adds in 32 bits, so a length of 246..255 rejects the element (no u8 wrap; a u32 cannot overflow here).
    if u32::from(ssid_length).wrapping_add(10) >= u32::from(length) {
        return 0;
    }
    if unsafe { ptr::read(vif.add(0x140)) } != 5 {
        let nvs = unsafe { spb_nvs() };
        if u32::from(ssid_length) != unsafe { spb_u32(nvs.add(4)) }
            || unsafe {
                memcmp(
                    nvs.add(8).cast(),
                    owe_ie.add(13).cast(),
                    ssid_length as usize,
                )
            } != 0
        {
            unsafe { wifi_log(1, 8, 4, c"SSID mismatch".as_ptr().cast()) };
            return 0;
        }
        let open = unsafe { owe_ie.add(6) };
        if unsafe { scan_owe_trans_bssid_valid(open, bssid) } == 0 {
            return 0;
        }
        if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2f6)) } & 1 != 0 {
            if !unsafe { spb_mac_equal(owe.add(72), bssid) }
                || !unsafe { spb_mac_equal(owe.add(78), open) }
            {
                unsafe {
                    wifi_log(1, 8, 4, c"OWE and open transition ap bssid mismatch, not treated as OWE transition beacon".as_ptr().cast())
                };
                return 0;
            }
            unsafe { *(&raw mut g_ic).cast::<u8>().add(0x2f5) |= 4 };
        }
        if vif_state != 0 {
            if !unsafe { spb_mac_equal(owe.add(72), bssid) }
                || !unsafe { spb_mac_equal(owe.add(78), open) }
            {
                return 0;
            }
        } else {
            unsafe {
                memcpy(owe.add(78).cast(), open.cast(), 6);
                memcpy(owe.add(36).cast(), spb_nvs().add(4).cast(), 36);
                ptr::write(owe.add(84), ptr::read(chm_get_current_channel_external()));
                memcpy(owe.add(72).cast(), bssid.cast(), 6);
            }
        }
    }
    if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2f6)) } == 0 {
        unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x2f6), 2) };
    }
    unsafe { memcpy(open_bssid.cast(), owe_ie.add(6).cast(), 6) };
    1
}

#[cfg(port_name = "scan_parse_beacon")]
unsafe fn spb_queue_result(
    frame: *const u8,
    parsed: *const u8,
    channel: u8,
    rssi: c_int,
    rx_info: c_int,
    rx_flag: u32,
    ftm: u32,
) -> c_int {
    let ta = unsafe { frame.add(10) };
    let mut scan = unsafe { spb_scan() };
    if unsafe { ptr::read(scan.add(0x46)) } & 1 == 0
        || unsafe { ptr::read(scan.add(0x98)) } != 0
        || unsafe { check_bss_queue(ta) } != 0
    {
        return 0;
    }
    scan = unsafe { spb_scan() };
    let matched;
    if unsafe { ptr::read(scan.add(0x99)) } == 1 {
        let ssid = unsafe { spb_element(parsed, 36) };
        let length = unsafe { spb_u32(scan.add(0x74)) };
        if length != u32::from(unsafe { ptr::read(ssid.add(1)) })
            || unsafe { strncmp(scan.add(0x78), ssid.add(2), length as usize) } != 0
        {
            return 0;
        }
        if unsafe { ptr::read(scan.add(0xa2)) } == 1 {
            if !unsafe { spb_mac_equal(scan.add(0x9c), ta) } {
                return 0;
            }
            matched = c"find matched ssid/bssid state";
        } else {
            matched = c"find matched ssid state";
        }
    } else if unsafe { ptr::read(scan.add(0xa2)) } == 1 {
        if !unsafe { spb_mac_equal(scan.add(0x9c), ta) } {
            return 0;
        }
        matched = c"find matched bssid";
    } else {
        unsafe { scan_add_ssid(frame, parsed, rssi, rx_info, rx_flag, ftm) };
        return 0;
    }
    unsafe {
        scan_add_ssid(frame, parsed, rssi, rx_info, rx_flag, ftm);
        wifi_log(1, 8, 5, matched.as_ptr().cast());
    }
    if unsafe { spb_u32(spb_scan()) } & 0x400 != 0 {
        unsafe { *spb_scan().add(0x46) |= 4 };
        unsafe { wifi_log(1, 8, 5, c"set terminate flag".as_ptr().cast()) };
    }
    unsafe {
        scan_update_scan_history_external(
            spb_scan().add(0x78),
            channel,
            u32::from(ptr::read(spb_element(parsed, 36).add(1))),
            ftm as u8,
        )
    };
    1
}

#[cfg(port_name = "scan_parse_beacon")]
unsafe fn spb_same_element(ie: *const u8, saved: *const u8, saved_length: u8) -> bool {
    if ie.is_null() {
        saved_length == 0
    } else {
        saved_length != 0 && unsafe { memcmp(ie.cast(), saved.cast(), saved_length as usize) } == 0
    }
}

#[cfg(port_name = "scan_parse_beacon")]
unsafe fn spb_same_id(ie: *const u8, saved: *const u8) -> bool {
    if ie.is_null() {
        saved.is_null()
    } else {
        !saved.is_null() && unsafe { ptr::read(ie.add(2)) == ptr::read(saved.add(2)) }
    }
}

#[cfg(port_name = "scan_parse_beacon")]
unsafe fn spb_same_security(parsed: *const u8, ap: *const u8) -> bool {
    if !unsafe {
        spb_same_element(
            spb_element(parsed, 60),
            ap.add(0x33e),
            ptr::read(ap.add(0x33d)),
        )
    } || !unsafe {
        spb_same_element(
            spb_element(parsed, 52),
            ap.add(0x33),
            ptr::read(ap.add(0x30)),
        )
    } {
        return false;
    }
    for (offset, saved_offset, message) in [
        (132usize, 0x338usize, c"RSNXE did not match correctly"),
        (152, 0x3b8, c"RSNE Override IE did not match correctly"),
        (156, 0x3bc, c"RSNE Override IE did not match correctly"),
    ] {
        if !unsafe { spb_same_id(spb_element(parsed, offset), spb_ptr(ap.add(saved_offset))) } {
            unsafe { wifi_log(1, 8, 4, message.as_ptr().cast()) };
            return false;
        }
    }
    true
}

#[cfg(port_name = "scan_parse_beacon")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_parse_beacon(rx: *const u8, parsed: *mut u8, flag: u32) -> c_int {
    trace_entry!(scan_parse_beacon);
    let chan_record = unsafe { spb_ptr(rx.add(0x2c)) };
    let rx_control = unsafe { spb_ptr(rx.add(0x10)) };
    let channel = unsafe { ptr::read(chan_record.add(8)) };
    let vif = unsafe { spb_vif() };
    let rssi = i32::from(unsafe { ptr::read(rx_control) } as i8);
    let rx_flag = unsafe { spb_u32(rx_control.add(0x1c)) } >> 31;
    let owe_data = unsafe { sta_get_owe_data() };
    let owe_enabled = unsafe { ptr::read(spb_nvs().add(0x415)) };
    let mut open_bssid = [0u8; 6];
    let descriptor = unsafe { spb_ptr(rx.add(4)) };
    let frame = unsafe { spb_ptr(descriptor.add(4)) };
    let bssid = unsafe { frame.add(16) };
    let mut connected_ap = false;
    if !vif.is_null() {
        let ap = unsafe { spb_ptr(vif.add(0xe4)) };
        if !ap.is_null() && unsafe { ptr::read(vif.add(0x140)) } == 5 {
            connected_ap = unsafe { spb_mac_equal(ap.add(4), bssid) };
        }
    }
    let hidden = unsafe { scan_check_hidden(spb_element(parsed, 36)) };
    if unsafe { chm_get_chan_info_external(channel) }.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_scan.c".as_ptr(),
                3608u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let in_range =
        unsafe { ieee80211_regdomain_chan_in_range_external(u32::from(ptr::read(parsed.add(4)))) }
            as c_int;
    if in_range == 0 {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"illegal scan channel = %d, drop it".as_ptr().cast(),
                u32::from(ptr::read(parsed.add(4))),
            )
        };
        return -1;
    }
    if unsafe { ptr::read(parsed.add(4)) } != channel {
        return -1;
    }
    let passive_bit = spb_passive_channel_bit(channel);
    let passive_bits =
        unsafe { ptr::read_unaligned((&raw const passive_scan_send_probereq).cast::<u16>()) };
    if unsafe { sta_support_auto_mode_connect_passive_channel_hidden_ap() } != 0
        && passive_bit & u32::from(passive_bits) == 0
        && unsafe { ieee80211_regdomain_is_active_scan_external(u32::from(channel)) } == 0
    {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"receive beacon in passive scan channel = %d, send probe request"
                    .as_ptr()
                    .cast(),
                u32::from(channel),
            )
        };
        unsafe {
            ptr::write_unaligned(
                (&raw mut passive_scan_send_probereq).cast::<u16>(),
                passive_bits | passive_bit as u16,
            )
        };
        unsafe { scan_send_probe_external() };
    }

    let mut transition = 0;
    let owe_ie = unsafe { spb_element(parsed, 128) };
    if unsafe { ptr::read(spb_nvs().add(0x415)) } != 0 && !owe_ie.is_null() {
        let ssid = unsafe { spb_element(parsed, 36) };
        let ssid_length = unsafe { ptr::read(ssid.add(1)) };
        let ssid_hidden = unsafe { scan_check_hidden(ssid) };
        let nvs = unsafe { spb_nvs() };
        if ssid_length != 0
            && unsafe { spb_element(parsed, 60) }.is_null()
            && unsafe { spb_u32(nvs.add(4)) } == u32::from(ssid_length)
            && unsafe { memcmp(nvs.add(8).cast(), ssid.add(2).cast(), ssid_length as usize) } == 0
        {
            transition = unsafe { spb_open_transition(owe_ie, bssid, in_range) };
        }
        if transition != 0 || !(ssid_length != 0 && unsafe { spb_element(parsed, 60) }.is_null()) {
            if unsafe { ptr::read(spb_scan().add(0xa3)) } == 0
                && ssid_hidden != 0
                && !unsafe { spb_element(parsed, 60) }.is_null()
            {
                transition =
                    if unsafe { spb_owe_transition(parsed, bssid, open_bssid.as_mut_ptr()) } != 0 {
                        ssid_hidden
                    } else {
                        0
                    };
            }
        }
    }

    let keep = if hidden == 0 {
        0
    } else if connected_ap {
        connected_ap as c_int
    } else if transition != 0 && !vif.is_null() && unsafe { ptr::read(vif.add(0x140)) } & 0xfb == 1
    {
        transition
    } else {
        if unsafe { ptr::read(spb_scan().add(0xa3)) } == 0 {
            return -1;
        }
        hidden
    };
    if unsafe { ptr::read(spb_scan().add(0x46)) } & 1 != 0 {
        unsafe { spb_timer_disarm(ptr::read(&raw const g_chm).add(36)) };
    }
    if flag == 0 && unsafe { spb_u32((&raw const g_ic).cast::<u8>().add(0x23c)) } & 1 != 0 {
        unsafe { scan_parse_ht2040_coex(parsed) };
    }
    let ext = unsafe { spb_element(parsed, 120) };
    let ftm = if !ext.is_null() && unsafe { ptr::read(ext.add(1)) } > 8 {
        u32::from(unsafe { ptr::read(ext.add(10)) } >> 6 & 1)
    } else {
        0
    };
    let ta = unsafe { frame.add(10) };
    let rx_info = i32::from(unsafe { spb_u16(rx.add(0x18)) } as i16);
    let mut notify = 0;
    if transition != 0 {
        if hidden == 0
            && unsafe { ptr::read(wifi_sta_get_prof_password_external()) } == 0
            && unsafe { ptr::read(spb_scan().add(0x44)) } != 3
        {
            let mut opclass = 0u8;
            let mut owe_channel = 0u8;
            if unsafe { ptr::read(spb_scan().add(0x46)) } & 1 != 0
                && unsafe { check_bss_queue(ta) } == 0
            {
                unsafe { scan_add_ssid(frame, parsed, rssi, rx_info, rx_flag, ftm) };
            }
            unsafe {
                scan_parse_owe_opclass_chan(
                    spb_element(parsed, 128),
                    &raw mut opclass,
                    &raw mut owe_channel,
                )
            };
            if opclass == 81 || opclass == 0 {
                return 0;
            }
            unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x2f6), 0) };
            notify = transition;
        }
    } else if owe_enabled != 0
        && !unsafe { spb_element(parsed, 128) }.is_null()
        && unsafe { ptr::read(spb_scan().add(0x44)) } != 3
    {
        return 0;
    }
    if unsafe { spb_queue_result(frame, parsed, channel, rssi, rx_info, rx_flag, ftm) } != 0 {
        notify = in_range;
    }

    let wps = unsafe { spb_ptr((&raw const g_ic).cast::<u8>().add(0x1bc)) };
    if !wps.is_null() {
        let raw = unsafe { spb_u32(wps) };
        if raw != 0 && unsafe { spb_u32(ptr::read(&raw const g_misc_nvs).add(4)) } != 0 {
            let mut info = [0u8; 24];
            unsafe { scan_fill_wps_scan_ie(parsed, info.as_mut_ptr()) };
            let callback: unsafe extern "C" fn(*mut u8) = unsafe { mem::transmute(raw as usize) };
            unsafe { callback(info.as_mut_ptr()) };
        }
    }
    let wpa = unsafe { spb_ptr((&raw const g_ic).cast::<u8>().add(0x1b4)) };
    let rx_mgmt_raw = unsafe { spb_u32(wpa.add(84)) };
    if rx_mgmt_raw != 0 && notify != 0 {
        let kind = if flag != 0 { 5u8 } else { 8u8 };
        if unsafe { spb_u32((&raw const g_ic).cast::<u8>().add(0x268)) } & (1 << kind) != 0
            || unsafe { ptr::read(spb_scan().add(0x46)) } & 1 != 0
        {
            let callback: unsafe extern "C" fn(u8, *mut u8, usize, *mut u8, i8, u8, u64) -> c_int =
                unsafe { mem::transmute(rx_mgmt_raw as usize) };
            let rx_frame = unsafe { spb_ptr(spb_ptr(rx.add(4)).add(4)) };
            let length = unsafe { spb_u16(rx.add(0x16)) };
            let rx_rssi = unsafe { ptr::read(spb_ptr(rx.add(0x10))) } as i8;
            let rx_channel = unsafe { ptr::read(spb_ptr(rx.add(0x2c)).add(8)) };
            unsafe {
                callback(
                    kind,
                    rx_frame.add(24),
                    length as usize,
                    rx_frame.add(10),
                    rx_rssi,
                    rx_channel,
                    hal_get_tsf_time(0) as u64,
                )
            };
        }
    }

    let mut nvs = unsafe { spb_nvs() };
    let nvs_ssid_length = unsafe { spb_u32(nvs.add(4)) };
    if nvs_ssid_length.wrapping_add(1) <= 1 {
        unsafe { wifi_log(1, 8, 5, c"ssid not configure".as_ptr().cast()) };
        return 0;
    }
    if unsafe { ptr::read(spb_scan().add(0x44)) } == 3 {
        return 0;
    }
    if transition == 0 {
        let ssid = unsafe { spb_element(parsed, 36) };
        let mut ours = keep == 0
            && nvs_ssid_length == u32::from(unsafe { ptr::read(ssid.add(1)) })
            && unsafe {
                memcmp(
                    nvs.add(8).cast(),
                    ssid.add(2).cast(),
                    nvs_ssid_length as usize,
                )
            } == 0;
        if !ours
            && unsafe { ptr::read(nvs.add(0x92)) } != 0
            && unsafe { spb_mac_equal(nvs.add(0x93), bssid) }
        {
            ours = true;
        }
        if !ours && keep != 0 && !vif.is_null() {
            let ap = unsafe { spb_ptr(vif.add(0xe4)) };
            if !ap.is_null() && unsafe { spb_mac_equal(ap.add(4), bssid) } {
                ours = true;
            }
        }
        if !ours && !connected_ap {
            return 0;
        }
    }
    if unsafe { ptr::read(spb_vif().add(0x140)) } & 0xfb != 1 {
        return 0;
    }
    if unsafe { ptr::read(wifi_sta_get_prof_password_external()) } != 0
        || unsafe { spb_u32((&raw const g_ic).cast::<u8>().add(0x1b8)) } != 0
        || unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2f4)) } != 0
    {
        if unsafe { spb_u16(parsed.add(6)) } & 0x10 == 0
            && unsafe { spb_u32((&raw const g_ic).cast::<u8>().add(0x74)) } == 0
        {
            unsafe {
                wifi_log(
                    1,
                    4,
                    4,
                    c"Open AP, but we want an encrypted AP, ignore"
                        .as_ptr()
                        .cast(),
                )
            };
            unsafe { ptr::write(&raw mut g_authmode_incompatible, 1) };
            return -1;
        }
    }
    if unsafe { ptr::read(spb_vif().add(0x140)) } == 5 {
        let ap = unsafe { spb_ptr(spb_vif().add(0xe4)) };
        if ap.is_null()
            || (unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1fd)) }.wrapping_sub(11) > 1
                && !unsafe { spb_same_security(parsed, ap) })
        {
            unsafe {
                wifi_log(
                    1,
                    4,
                    4,
                    c"Not our AP, security level doesn't match".as_ptr().cast(),
                )
            };
            return -1;
        }
    }

    let mut node = unsafe { cnx_rc_search(bssid) };
    let profile_ok = unsafe { scan_profile_check_external(frame, parsed, flag, transition as u32) };
    if profile_ok == 0
        && unsafe { ptr::read(&raw const g_in_blacklist_scanned_again) } == 0
        && !connected_ap
    {
        if !node.is_null() && unsafe { spb_u32((&raw const g_ic).cast::<u8>().add(0x74)) } == 0 {
            unsafe { spb_put_u32(node.add(0xc), spb_u32(node.add(0xc)) & !4) };
        }
        return 0;
    }
    if !node.is_null() {
        unsafe {
            ptr::write(node.add(0xab), channel);
            cnx_rc_update_rssi(node, rssi, 2);
        }
        let threshold = unsafe { spb_u32((&raw const g_ic).cast::<u8>().add(0x264)) as i32 };
        if unsafe { ptr::read(spb_vif().add(0x140)) } == 5
            && threshold != 0
            && i32::from(unsafe { ptr::read(node.add(0xa4)) } as i8) < threshold
        {
            let event_rssi = i32::from(unsafe { ptr::read(node.add(0xa4)) } as i8);
            unsafe {
                spb_put_u32((&raw mut g_ic).cast::<u8>().add(0x264), 0);
                wifi_event_post_external(18, (&raw const event_rssi).cast(), 4);
            }
        }
        unsafe {
            cnx_rc_update_state_metric(node, 6, 1);
            cnx_rc_update_age(node, 5, 0);
        }
        let tim = unsafe { spb_element(parsed, 24) };
        if !tim.is_null() {
            unsafe {
                ptr::write(node.add(0x2f), ptr::read(tim.add(2)));
                ptr::write(node.add(0x2e), ptr::read(tim.add(3)));
            }
        }
        unsafe {
            spb_put_u32(node.add(0x20), spb_u32(spb_ptr(rx.add(0x2c)).add(4)));
            cnx_update_bss_more(node, parsed, flag);
        }
    } else {
        node = unsafe { cnx_bss_alloc(bssid, rssi, ptr::read(parsed.add(124))) };
        if node.is_null() {
            unsafe { ptr::write(&raw mut g_in_blacklist_scanned_again, 0) };
            return -1;
        }
        unsafe {
            cnx_bss_init(node, spb_vif(), u32::from(ptr::read(parsed.add(124))));
            ptr::write(node.add(0x2f6), 0);
            ptr::write(node.add(0x3cd), 0);
            ptr::write(node.add(0x2f8), ftm as u8);
            cnx_rc_update_rssi(node, rssi, 2);
            cnx_rc_update_state_metric(node, 10, 0);
            cnx_rc_update_age(node, 5, 0);
            cnx_update_bss(node, parsed, frame);
            ieee80211_amsdu_negotiate_external(
                node,
                ptr::read(parsed.add(125)),
                ptr::read(parsed.add(126)),
            );
            ptr::write(node.add(0xab), channel);
            ptr::write(node.add(0xac), 0);
            ptr::write(node.add(0x28b), ptr::read(parsed.add(124)));
            spb_put_u32(node.add(0x20), spb_u32(spb_ptr(rx.add(0x2c)).add(4)));
        }
        if unsafe { ptr::read(&raw const g_in_blacklist_scanned_again) } != 0 {
            unsafe {
                ptr::write(node.add(0x3c4), 1);
                spb_put_u32(node.add(0xc), spb_u32(node.add(0xc)) & !4);
            }
        }
        unsafe {
            cnx_update_bss_more(node, parsed, flag);
            ptr::write(node.add(0x28a), (ptr::read(parsed.add(112)) != 0) as u8);
        }
        if unsafe { spb_u32((&raw const g_ic).cast::<u8>().add(0x74)) } != 0
            && unsafe { ptr::read(&raw const g_mesh_is_root) } == 0
            && unsafe { spb_element(parsed, 84) }.is_null()
        {
            unsafe { wifi_mesh_event_post(62, ptr::null_mut(), 0) };
        } else {
            unsafe { cnx_add_rc(node) };
        }
        unsafe {
            scan_add_ssid_do(
                (&raw mut g_ic).cast::<u8>().add(0xd0),
                frame,
                parsed,
                rssi,
                rx_info,
                rx_flag,
            )
        };
        if unsafe { ptr::read(spb_nvs().add(0x35c)) } == 0
            && unsafe { ptr::read(spb_scan().add(0x44)) } == 2
        {
            let timer = unsafe { ptr::read(&raw const g_chm).add(56) };
            unsafe {
                spb_timer_disarm(timer);
                spb_timer_arm(timer, 0, false);
            }
        }
    }

    if unsafe { ptr::read(vif.add(0x140)) } != 5 && unsafe { spb_u32(vif.add(0x98)) } == 0 {
        if transition != 0 && hidden != 0 {
            unsafe { memcpy(node.add(0x32c).cast(), open_bssid.as_ptr().cast(), 6) };
            if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2f6)) } & 1 != 0
                && unsafe { spb_mac_equal(owe_data.add(78), open_bssid.as_ptr()) }
            {
                let count = unsafe { spb_u32(owe_data) }.min(32);
                unsafe {
                    ptr::write(node.add(0x3cd), count as u8);
                    memset(node.add(0x3ce).cast(), 0, 32);
                    memcpy(
                        node.add(0x3ce).cast(),
                        owe_data.add(4).cast(),
                        count as usize,
                    );
                }
            }
        } else {
            unsafe {
                memset(node.add(0x32c).cast(), 0, 6);
                ptr::write(node.add(0x3cd), 0);
            }
        }
    }
    if unsafe { ptr::read(&raw const g_in_blacklist_scanned_again) } != 0 {
        unsafe { ptr::write(&raw mut g_in_blacklist_scanned_again, 0) };
        return 0;
    }
    nvs = unsafe { spb_nvs() };
    if unsafe { ptr::read(nvs.add(0x92)) } != 0
        && (unsafe { spb_mac_equal(nvs.add(0x93), bssid) }
            || (transition != 0 && unsafe { spb_mac_equal(nvs.add(0x93), node.add(4)) }))
    {
        unsafe { *spb_scan().add(0x46) |= 4 };
        if owe_enabled != 0 && unsafe { spb_element(parsed, 128) }.is_null() {
            unsafe { owe_trans_data_del() };
        }
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"bssid equal: ss_state=0x%x".as_ptr().cast(),
                u32::from(ptr::read(spb_scan().add(0x46))),
            )
        };
    }
    if unsafe { spb_u32(spb_scan()) } & 0x400 != 0 {
        unsafe { *spb_scan().add(0x46) |= 4 };
        if owe_enabled != 0 && unsafe { spb_element(parsed, 128) }.is_null() {
            unsafe { owe_trans_data_del() };
        }
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"profile match: ss_state=0x%x".as_ptr().cast(),
                u32::from(ptr::read(spb_scan().add(0x46))),
            )
        };
    }
    unsafe { *node.add(10) |= 4 };
    nvs = unsafe { spb_nvs() };
    unsafe {
        scan_update_scan_history_external(
            nvs.add(8),
            channel,
            u32::from(ptr::read(nvs.add(4))),
            ftm as u8,
        )
    };
    0
}

#[cfg(port_name = "scan_fill_wps_scan_ie")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_fill_wps_scan_ie(source: *const u8, destination: *mut u8) -> c_int {
    trace_entry!(scan_fill_wps_scan_ie);
    for (source_offset, destination_offset, count) in [
        (0usize, 0usize, 4usize),
        (4, 4, 1),
        (6, 6, 2),
        (36, 8, 4),
        (52, 12, 4),
        (60, 16, 4),
        (80, 20, 4),
    ] {
        unsafe {
            memcpy(
                destination.add(destination_offset).cast(),
                source.add(source_offset).cast(),
                count,
            )
        };
    }
    0
}

#[cfg(port_name = "scan_set_act_duration")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_set_act_duration(minimum: u32, maximum: u32) {
    trace_entry!(scan_set_act_duration);
    let scan = unsafe { scan_base() };
    unsafe {
        ptr::write_unaligned(scan.add(0x34).cast(), minimum);
        ptr::write_unaligned(scan.add(0x30).cast(), maximum);
    }
}

#[cfg(port_name = "scan_owe_trans_bssid_valid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_owe_trans_bssid_valid(
    bssid: *const u8,
    other_bssid: *const u8,
) -> c_int {
    trace_entry!(scan_owe_trans_bssid_valid);
    let first = unsafe { ptr::read(bssid) };
    let mut all_zero = first == 0;
    for index in 1..6 {
        all_zero &= unsafe { ptr::read(bssid.add(index)) } == 0;
    }
    if all_zero {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"OWE trans IE carries null bssid, not treated as OWE transition beacon"
                    .as_ptr()
                    .cast(),
            )
        };
        return 0;
    }
    if first & 1 != 0 {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"OWE trans IE carries group addressed bssid %02x:%02x:%02x:%02x:%02x:%02x, not treated as OWE transition beacon".as_ptr().cast(),
                u32::from(first),
                u32::from(ptr::read(bssid.add(1))),
                u32::from(ptr::read(bssid.add(2))),
                u32::from(ptr::read(bssid.add(3))),
                u32::from(ptr::read(bssid.add(4))),
                u32::from(ptr::read(bssid.add(5))),
            )
        };
        return 0;
    }
    if unsafe { memcmp(bssid.cast(), other_bssid.cast(), 6) } != 0 {
        return 1;
    }
    unsafe {
        wifi_log(
            1,
            8,
            4,
            c"OWE trans IE points to its own bssid %02x:%02x:%02x:%02x:%02x:%02x, not treated as OWE transition beacon".as_ptr().cast(),
            u32::from(first),
            u32::from(ptr::read(bssid.add(1))),
            u32::from(ptr::read(bssid.add(2))),
            u32::from(ptr::read(bssid.add(3))),
            u32::from(ptr::read(bssid.add(4))),
            u32::from(ptr::read(bssid.add(5))),
        )
    };
    0
}

#[cfg(port_name = "scan_add_owe_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn scan_add_owe_channel(channel: u8) {
    trace_entry!(scan_add_owe_channel);
    let requested = unsafe { chm_get_channel_index_external(channel) };
    let current = unsafe { ptr::read_volatile(chm_get_current_channel_external()) };
    if channel == 0 {
        return;
    }
    let station = unsafe { ic_pointer(0x10).cast::<u8>() };
    if unsafe { ptr::read_unaligned(station.add(0x98).cast::<u32>()) } != 0
        || requested == u32::from(u8::MAX)
        || unsafe { chm_get_channel_index_external(current) } >= requested
        || channel > 14
    {
        return;
    }
    let mut scan = unsafe { scan_base() };
    let position = unsafe { ptr::read(scan.add(0x45)) };
    if position >= unsafe { ptr::read(scan.add(0x48)) } {
        return;
    }
    let channels = unsafe { ptr::read_unaligned(scan.add(0x4c).cast::<*mut u8>()) };
    let entry = unsafe { channels.add(usize::from(position)) };
    let displaced = unsafe { ptr::replace(entry, channel) };
    scan = unsafe { scan_base() };
    let mut next = unsafe { ptr::read(scan.add(0x45)) }.wrapping_add(1);
    let count = unsafe { ptr::read(scan.add(0x48)) };
    while next < count {
        let channels = unsafe { ptr::read_unaligned(scan.add(0x4c).cast::<*mut u8>()) };
        let slot = unsafe { channels.add(usize::from(next)) };
        if unsafe { ptr::read(slot) } == channel {
            unsafe { ptr::write(slot, displaced) };
            break;
        }
        next = next.wrapping_add(1);
    }
    unsafe { ic_write_u8(0x2f5, ic_u8(0x2f5) | 2) };
}

#[cfg(port_name = "owe_trans_data_del")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn owe_trans_data_del() -> c_int {
    trace_entry!(owe_trans_data_del);
    let owe = unsafe { sta_get_owe_data() };
    let nvs = unsafe { nvs_base() };
    let owe_length = unsafe { ptr::read_unaligned(owe.add(36).cast::<u32>()) };
    let nvs_length = unsafe { ptr::read_unaligned(nvs.add(4).cast::<u32>()) };
    if nvs_length != owe_length
        || unsafe { memcmp(nvs.add(8).cast(), owe.add(40).cast(), nvs_length as usize) } != 0
    {
        return 0;
    }
    unsafe { memset(owe.cast(), 0, 88) };
    let result = unsafe { wifi_nvs_set_external(46, owe.cast(), u32::from(ic_u8(0x215) == 0)) };
    if result != 0 {
        return result;
    }
    unsafe { wifi_nvs_commit_external() }
}

#[cfg(port_name = "offchan_recv_action")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn offchan_recv_action(
    first: *mut c_void,
    second: *mut c_void,
    third: *mut c_void,
    fourth: *mut c_void,
) -> c_int {
    trace_entry!(offchan_recv_action);
    let raw = unsafe { ptr::read_unaligned((&raw const g_offchan_ctx).add(4).cast::<*const ()>()) };
    if raw.is_null() {
        return -1;
    }
    let callback: unsafe extern "C" fn(
        *mut c_void,
        *mut c_void,
        *mut c_void,
        *mut c_void,
    ) -> c_int = unsafe { mem::transmute(raw) };
    unsafe { callback(first, second, third, fourth) }
}

#[cfg(port_name = "ieee80211_recv_action")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_recv_action(
    argument: *mut u8,
    first: *const u8,
    body: *const u8,
    last: *const u8,
) -> c_int {
    trace_entry!(ieee80211_recv_action);
    if argument.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_action.c".as_ptr(),
                437,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let category = unsafe { ptr::read(body) };
    let action = unsafe { ptr::read(body.add(1)) } as usize;
    let handler = match category {
        3 if action < 3 => unsafe {
            ptr::read((&raw const ba_recv_action).cast::<*const ()>().add(action))
        },
        4 if action < 34 => unsafe {
            ptr::read(
                (&raw const public_recv_action)
                    .cast::<*const ()>()
                    .add(action),
            )
        },
        7 if action == 0 => unsafe { ptr::read((&raw const ht_recv_action).cast::<*const ()>()) },
        8 if action < 2 => unsafe {
            ptr::read(
                (&raw const sa_query_recv_action)
                    .cast::<*const ()>()
                    .add(action),
            )
        },
        127 => unsafe { ptr::read((&raw const vendor_recv_action).cast::<*const ()>()) },
        _ => return unsafe { recv_inval(argument, first, body, last) },
    };
    if handler.is_null() {
        return 0;
    }
    let callback: unsafe extern "C" fn(*mut u8, *const u8, *const u8, *const u8) -> c_int =
        unsafe { mem::transmute(handler) };
    unsafe { callback(argument, first, body, last) }
}

#[cfg(port_name = "ieee80211_crypto_decap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_crypto_decap(
    context: *mut u8,
    packet: *mut u8,
    header_length: c_int,
) -> *mut c_void {
    trace_entry!(ieee80211_crypto_decap);
    if context.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_crypto.c".as_ptr(),
                154,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let total = unsafe {
        u32::from(ptr::read_unaligned(packet.add(0x14).cast::<u16>()))
            + u32::from(ptr::read_unaligned(packet.add(0x16).cast::<u16>()))
    };
    if total <= 31 {
        return ptr::null_mut();
    }
    let descriptor = unsafe { ptr::read_unaligned(packet.add(4).cast::<*mut u8>()) };
    let frame = unsafe { ptr::read_unaligned(descriptor.add(4).cast::<*mut u8>()) };
    let index = if unsafe { ptr::read(frame.add(4)) } & 1 == 0 {
        unsafe { ptr::read(context.add(0x134)) }
    } else {
        let iv = unsafe { frame.add(header_length as usize) };
        let flags = unsafe { ptr::read(iv.add(3)) };
        if unsafe { ptr::read(context.add(0x28b)) } == 8 {
            unsafe { ptr::read(iv) }
        } else if flags & 0x20 == 0 {
            unsafe { ptr::read(context.add(0x135)) }
        } else {
            let selected = unsafe { ptr::read(context.add(0x137 + usize::from(flags >> 6))) };
            if selected == u8::MAX {
                return ptr::null_mut();
            }
            selected
        }
    };
    let key = unsafe { ic_pointer(0x140 + usize::from(index) * 4).cast::<u8>() };
    if key.is_null() {
        return ptr::null_mut();
    }
    let cipher = unsafe { ptr::read_unaligned(key.add(0xa0).cast::<*const u8>()) };
    let raw = unsafe { ptr::read_unaligned(cipher.add(0x14).cast::<*const ()>()) };
    let decap: unsafe extern "C" fn(*mut u8, *mut u8, c_int) -> c_int =
        unsafe { mem::transmute(raw) };
    if unsafe { decap(key, packet, header_length) } != 0 {
        key.cast()
    } else {
        ptr::null_mut()
    }
}

#[cfg(port_name = "ieee80211_crypto_aes_128_cmac_decrypt")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_crypto_aes_128_cmac_decrypt(
    context: u32,
    packet: *mut u8,
) -> c_int {
    trace_entry!(ieee80211_crypto_aes_128_cmac_decrypt);
    let length = unsafe { ptr::read_unaligned(packet.add(0x16).cast::<u16>()) };
    if length <= 19 {
        return 0x104;
    }
    let descriptor = unsafe { ptr::read_unaligned(packet.add(4).cast::<*mut u8>()) };
    let frame = unsafe { ptr::read_unaligned(descriptor.add(4).cast::<*mut u8>()) };
    let body = unsafe { frame.add(24) };
    let mmie = unsafe { body.add(usize::from(length) - 18) };
    if unsafe { ptr::read(mmie) } != 76 || unsafe { ptr::read(mmie.add(1)) } != 16 {
        unsafe { wifi_log(1, 32, 1, c"Invalid MMIE".as_ptr().cast()) };
        return -1;
    }
    let key_id = unsafe { ptr::read_unaligned(mmie.add(2).cast::<u16>()) };
    if key_id != 4 && key_id != 5 {
        unsafe { wifi_log(1, 32, 1, c"Invalid MMIE".as_ptr().cast()) };
        return -1;
    }
    let igtk = unsafe { ieee80211w_get_igtk_from_keyidx_external(context, u32::from(key_id)) };
    let received_ipn = unsafe { mmie.add(4) };
    if unsafe { memcmp(received_ipn.cast(), igtk.add(2).cast(), 6) } <= 0 {
        unsafe { wifi_log(1, 32, 1, c"BIP replay detected".as_ptr().cast()) };
        return -1;
    }
    let aad_length = usize::from(length) + 20;
    let aad = unsafe { osi_wifi_zalloc(aad_length) };
    if aad.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(aad, ptr::read(frame));
        ptr::write(aad.add(1), ptr::read(frame.add(1)) & 0xc7);
        memcpy(aad.add(2).cast(), frame.add(4).cast(), 18);
        memcpy(aad.add(20).cast(), body.cast(), usize::from(length) - 8);
    }
    let raw =
        unsafe { ptr::read_unaligned((&raw const wpa_crypto_funcs).add(24).cast::<*const ()>()) };
    let omac: unsafe extern "C" fn(*const u8, *const u8, usize, *mut u8) -> c_int =
        unsafe { mem::transmute(raw) };
    let mut mic = [0u8; 16];
    let mut result = unsafe { omac(igtk.add(8), aad, aad_length, mic.as_mut_ptr()) };
    if result != 0 {
        unsafe {
            wifi_log(
                1,
                32,
                1,
                c"MIC computation for BIP Failed(res=%d)".as_ptr().cast(),
                result,
            )
        };
    } else {
        result = unsafe { memcmp(mic.as_ptr().cast(), mmie.add(10).cast(), 8) };
        if result != 0 {
            unsafe {
                wifi_log(
                    1,
                    32,
                    1,
                    c"MIC mismatch for the Bcast Mgmt frame(res=%d)"
                        .as_ptr()
                        .cast(),
                    result,
                )
            };
        } else {
            unsafe { memcpy(igtk.add(2).cast(), received_ipn.cast(), 6) };
        }
    }
    unsafe { osi_free(aad.cast()) };
    result
}

#[cfg(port_name = "ieee80211_crypto_bip_encrypt")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_crypto_bip_encrypt(
    interface: u32,
    packet: *mut u8,
    cipher: u32,
) -> c_int {
    trace_entry!(ieee80211_crypto_bip_encrypt);
    let mic_length = if cipher == 9 { 8usize } else { 16usize };
    let descriptor = unsafe { ptr::read_unaligned(packet.add(4).cast::<*mut u8>()) };
    let frame = unsafe { ptr::read_unaligned(descriptor.add(4).cast::<*mut u8>()) };
    let body = unsafe { frame.add(24) };
    let body_length = unsafe { ptr::read_unaligned(packet.add(0x16).cast::<u16>()) };
    let mmie = unsafe { body.add(usize::from(body_length)) };
    let new_length = body_length.wrapping_add((10 + mic_length) as u16);
    unsafe {
        ptr::write_unaligned(packet.add(0x16).cast(), new_length);
        ptr::write(mmie, 76);
        ptr::write(mmie.add(1), (mic_length + 8) as u8);
    }
    let key_id = unsafe { ieee80211w_get_active_igtk_key_id_external(interface) };
    unsafe { ptr::write_unaligned(mmie.add(2).cast(), key_id) };
    if key_id != 4 && key_id != 5 {
        return -1;
    }
    let igtk = unsafe { ieee80211w_get_igtk_from_keyidx_external(interface, u32::from(key_id)) };
    if igtk.is_null() {
        return -1;
    }
    let mut ipn = 0u64;
    for index in 0..6 {
        ipn = (ipn << 8) | u64::from(unsafe { ptr::read(igtk.add(2 + index)) });
    }
    ipn = ipn.wrapping_add(1);
    for index in (0..6).rev() {
        unsafe { ptr::write(igtk.add(2 + index), ipn as u8) };
        ipn >>= 8;
    }
    unsafe { memcpy(mmie.add(4).cast(), igtk.add(2).cast(), 6) };
    let aad_length = usize::from(new_length) + 20;
    let aad = unsafe { osi_wifi_zalloc(aad_length) };
    if aad.is_null() {
        return 0x101;
    }
    unsafe {
        ptr::write(aad, ptr::read(frame));
        ptr::write(aad.add(1), ptr::read(frame.add(1)) & 0xc7);
        memcpy(aad.add(2).cast(), frame.add(4).cast(), 18);
        memcpy(
            aad.add(20).cast(),
            body.cast(),
            usize::from(new_length).wrapping_sub(mic_length),
        );
    }
    let mut mic = [0u8; 16];
    let result = if cipher == 9 {
        let raw = unsafe {
            ptr::read_unaligned((&raw const wpa_crypto_funcs).add(24).cast::<*const ()>())
        };
        let omac: unsafe extern "C" fn(*const u8, *const u8, usize, *mut u8) -> c_int =
            unsafe { mem::transmute(raw) };
        unsafe { omac(igtk.add(8), aad, aad_length, mic.as_mut_ptr()) }
    } else {
        let mut nonce = [0u8; 12];
        unsafe { memcpy(nonce.as_mut_ptr().cast(), frame.add(10).cast(), 6) };
        for index in 0..6 {
            nonce[6 + index] = unsafe { ptr::read(igtk.add(7usize.wrapping_sub(index))) };
        }
        let raw = unsafe {
            ptr::read_unaligned((&raw const wpa_crypto_funcs).add(36).cast::<*const ()>())
        };
        let gmac: unsafe extern "C" fn(
            *const u8,
            usize,
            *const u8,
            usize,
            *const u8,
            usize,
            *mut u8,
        ) -> c_int = unsafe { mem::transmute(raw) };
        unsafe {
            gmac(
                igtk.add(8),
                if cipher == 14 { 32 } else { 16 },
                nonce.as_ptr(),
                nonce.len(),
                aad,
                aad_length,
                mic.as_mut_ptr(),
            )
        }
    };
    if result == 0 {
        unsafe { memcpy(mmie.add(10).cast(), mic.as_ptr().cast(), mic_length) };
    } else {
        unsafe {
            wifi_log(
                1,
                32,
                1,
                c"MIC computation for BIP Failed(res=%d)".as_ptr().cast(),
                result,
            )
        };
    }
    unsafe { osi_free(aad.cast()) };
    result
}

#[cfg(port_name = "add_mic_ie_bip")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn add_mic_ie_bip(packet: *mut u8) -> c_int {
    trace_entry!(add_mic_ie_bip);
    let descriptor = unsafe { ptr::read_unaligned(packet.add(4).cast::<*const u8>()) };
    let frame = unsafe { ptr::read_unaligned(descriptor.add(4).cast::<*const u8>()) };
    match unsafe { ptr::read(frame) } & 0xf0 {
        0xa0 | 0xc0 => {}
        0xd0 => {
            if unsafe { ieee80211_is_action_category_robust(c_int::from(ptr::read(frame.add(24)))) }
                == 0
            {
                return 0;
            }
        }
        _ => return 0,
    }
    if unsafe { ieee80211w_get_active_igtk_key_id_external(1) } == u16::MAX {
        return 0;
    }
    unsafe { ieee80211_crypto_bip_encrypt_external(1, packet, u32::from(ic_u16(0x29c))) }
}

#[cfg(port_name = "is_esp_mesh_assoc")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn is_esp_mesh_assoc(ie: *const u8) -> c_int {
    trace_entry!(is_esp_mesh_assoc);
    let length = unsafe { ptr::read(ie.add(1)) };
    if length <= 3 {
        return 0;
    }
    let tag = unsafe { ptr::read_unaligned(ie.add(2).cast::<u32>()) };
    let topology = unsafe { ptr::read_volatile(&raw const g_mesh_topology) };
    let expected = if topology == 1 {
        0x0d34_fe18
    } else {
        0x0134_fe18
    };
    if tag != expected || length <= 6 {
        return 0;
    }
    let power_save = u32::from(unsafe { ptr::read(ie.add(6)) } >> 1);
    let expected_power_save =
        1 + u32::from(unsafe { ptr::read_volatile(&raw const g_mesh_init_ps_type) } != 0);
    if power_save != expected_power_save {
        return 0;
    }
    c_int::from(length == 69)
}

#[cfg(port_name = "chip_disable")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chip_disable() {
    trace_entry!(chip_disable);
    unsafe {
        ic_disable_rx();
        wifi_log(1, 12, 4, c"filter: set rx policy=%d".as_ptr().cast(), 0);
        wifi_set_rx_policy_external(0);
    }
}

#[cfg(port_name = "chip_enable")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn chip_enable() {
    trace_entry!(chip_enable);
    unsafe {
        wifi_log(1, 12, 4, c"filter: set rx policy=%d".as_ptr().cast(), 0);
        wifi_set_rx_policy_external(0);
        ic_enable_rx();
    }
}

#[cfg(port_name = "config_get_wifi_task_stack_size")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn config_get_wifi_task_stack_size() -> u32 {
    trace_entry!(config_get_wifi_task_stack_size);
    unsafe { ptr::read_unaligned((&raw const g_wifi_menuconfig).add(100).cast::<u32>()) }
}

#[cfg(port_name = "current_task_is_wifi_task")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn current_task_is_wifi_task() -> c_int {
    trace_entry!(current_task_is_wifi_task);
    let get_current: unsafe extern "C" fn() -> *mut c_void =
        unsafe { mem::transmute(osi_function(0xa4)) };
    c_int::from(unsafe { get_current() == ptr::read(&raw const s_wifi_task_hdl) })
}

#[cfg(port_name = "ieee80211_ioctl_deinit")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ioctl_deinit() -> c_int {
    trace_entry!(ieee80211_ioctl_deinit);
    unsafe { ptr::write(&raw mut s_wifi_task_hdl, ptr::null_mut()) };
    0
}

#[cfg(port_name = "ieee80211_ioctl_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ioctl_init() -> c_int {
    trace_entry!(ieee80211_ioctl_init);
    unsafe {
        ic_register_config_cb(ieee80211_ioctl_process_external as *const ());
        ic_register_timer_post_cb(ieee80211_timer_process_external as *const ());
        ptr::write(&raw mut s_wifi_task_hdl, ic_get_pp_hdl());
    }
    0
}

#[cfg(port_name = "ieee80211_sta_scan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_sta_scan(argument: *mut c_void, flags: u32) -> c_int {
    trace_entry!(ieee80211_sta_scan);
    if unsafe { ic_pointer(0x10) }.is_null() {
        return -1;
    }
    unsafe {
        scan_reset_offchan_duration_external();
        ptr::write(&raw mut scannum, 0);
        cnx_sta_scan_cmd_external(argument, flags, (&raw mut g_ic).cast::<u8>().add(0x130).cast())
    }
}

#[cfg(port_name = "map_wifi_config_sae_pwe_to_supp")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn map_wifi_config_sae_pwe_to_supp(sae_pwe: u32) -> c_int {
    trace_entry!(map_wifi_config_sae_pwe_to_supp);
    const MAPPING: [i8; 4] = [2, 0, 1, 2];
    MAPPING
        .get(sae_pwe as usize)
        .map_or(-1, |value| c_int::from(*value))
}

#[cfg(port_name = "wifi_crypto_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_crypto_init(argument: *mut u8) -> c_int {
    trace_entry!(wifi_crypto_init);
    unsafe { wpa_crypto_funcs_init_external(argument.add(4).cast()) }
}

#[cfg(port_name = "wifi_deinit")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_deinit() -> c_int {
    trace_entry!(wifi_deinit);
    unsafe {
        ieee80211_ifdetach_external();
        ic_deinit();
        wifi_nvs_deinit_external();
        if ptr::read_volatile(&raw const s_rmac_was_enabled) != 0 {
            let timer = (&raw mut g_ic).cast::<u8>().add(0x2bc).cast();
            osi_timer(0xe4, timer);
            osi_timer(0xe8, timer);
            ic_write_u8(0x2f3, 0);
        }
        ic_write_u8(0x1e9, 0);
    }
    0
}

#[cfg(port_name = "wifi_disconnect_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_disconnect_process(_argument: *mut c_void) -> c_int {
    trace_entry!(wifi_disconnect_process);
    let mode = unsafe { nvs_u8(0) };
    unsafe { ic_write_u8(0x1e9, 2) };
    if mode & 0xfd != 1 {
        unsafe { wifi_log(1, 3, 4, c"not sta mode, return true\n".as_ptr().cast()) };
        return -1;
    }
    if unsafe { ic_u32(0x74) } != 0 {
        return unsafe { _do_wifi_disconnect() };
    }
    unsafe {
        wifi_log(1, 4, 4, c"Start wifi disconnect".as_ptr().cast());
        _do_wifi_disconnect();
    }
    0
}

#[cfg(port_name = "wifi_get_tsf_time_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_get_tsf_time_process(request: *const u8) -> c_int {
    trace_entry!(wifi_get_tsf_time_process);
    let out = unsafe { ptr::read_unaligned(request.add(20).cast::<*mut u8>()) };
    if out.is_null() {
        return 0x102;
    }
    let interface = unsafe { ptr::read(request.add(8)) };
    let mut mode = 0u32;
    if unsafe { esp_wifi_get_mode_external(&raw mut mode) } != 0 || !(1..=3).contains(&mode) {
        return -1;
    }
    let index = if interface == 0 {
        let station = unsafe { ic_pointer(0x10).cast::<u8>() };
        if station.is_null() {
            return -1;
        }
        let bss = unsafe { ptr::read_unaligned(station.add(0xe4).cast::<*const u8>()) };
        if bss.is_null() || unsafe { ptr::read(bss.add(758)) } == 0 {
            return -1;
        }
        0
    } else {
        if interface == 1 && unsafe { ic_pointer(0x14) }.is_null() {
            return -1;
        }
        1
    };
    let tsf = unsafe { hal_get_tsf_time(index) };
    unsafe { ptr::write_unaligned(out.cast::<u64>(), tsf as u64) };
    0
}

#[cfg(port_name = "wifi_hmac_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_hmac_init() -> c_int {
    trace_entry!(wifi_hmac_init);
    let result = unsafe { ieee80211_ifattach_external() };
    if result != 0 {
        return result;
    }
    unsafe {
        ieee80211_output_init();
        ic_register_pm_tx_null_cb(ieee80211_pm_tx_null_process as *const ());
        ic_register_timer_cb(ieee80211_timer_do_process as *const ());
        ieee80211_cnx_attach_external();
    }
    result
}

#[cfg(port_name = "wifi_reset_mac")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_reset_mac() {
    trace_entry!(wifi_reset_mac);
    let reset: unsafe extern "C" fn() = unsafe { mem::transmute(osi_function(0xf4)) };
    unsafe {
        reset();
        ptr::write(ptr::read(&raw const g_wdev_last_desc_reset_ptr), 1);
        let register = 0x6003_3084usize as *mut u32;
        ptr::write_volatile(register, ptr::read_volatile(register) & 0x7fff_ffff);
    }
}

#[cfg(port_name = "wifi_softap_max_support_num")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_softap_max_support_num() -> c_int {
    trace_entry!(wifi_softap_max_support_num);
    let configured =
        unsafe { ptr::read_unaligned((&raw const g_wifi_menuconfig).add(80).cast::<i32>()) };
    if configured > 16 {
        return 0;
    }
    let remaining = 17u32.wrapping_sub(configured as u32) as i32;
    if remaining <= 14 { remaining } else { 15 }
}

#[cfg(port_name = "wifi_station_save_ap_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_station_save_ap_channel(channel: u8) -> c_int {
    trace_entry!(wifi_station_save_ap_channel);
    let nvs = unsafe { wifi_nvs_get_external() };
    let index = unsafe { ptr::read(nvs.add(159)) };
    unsafe { ptr::write(nvs.add(144), channel) };
    let to_flash = u32::from(unsafe { ic_u8(0x215) } == 0);
    let mut result = unsafe { wifi_nvs_set_external(5, channel as usize as *mut c_void, to_flash) };
    if result != 0 {
        return result;
    }
    unsafe { ptr::write(nvs.add(160 + 139 + 140 * usize::from(index)), channel) };
    result = unsafe { wifi_nvs_set_external(13, nvs.add(160).cast(), to_flash) };
    if result != 0 {
        return result;
    }
    unsafe { wifi_nvs_commit_external() }
}

#[cfg(port_name = "wifi_stop_sw_txq")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_stop_sw_txq() -> c_int {
    trace_entry!(wifi_stop_sw_txq);
    unsafe {
        wifi_log(1, 1, 3, c"flush txq".as_ptr().cast());
        ieee80211_empty_txq(0);
        ieee80211_empty_txq(1);
        scan_flush_all_tx_buf_external(0);
        ic_stop_sw_txq();
    }
    0
}

#[cfg(port_name = "wifi_txq_empty")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_txq_empty() -> c_int {
    trace_entry!(wifi_txq_empty);
    let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
    unsafe { osi_mutex(0x54, lock) };
    let result = unsafe { ic_txq_empty() };
    unsafe { osi_mutex(0x58, lock) };
    result
}

#[cfg(port_name = "wpa_crypto_funcs_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wpa_crypto_funcs_init(functions: *const c_void) -> c_int {
    trace_entry!(wpa_crypto_funcs_init);
    if functions.is_null() {
        unsafe {
            wifi_log(
                1,
                1,
                1,
                c"In function %s, fail to register function!\r\n"
                    .as_ptr()
                    .cast(),
                c"wpa_crypto_funcs_init".as_ptr(),
            )
        };
        return 0x102;
    }
    unsafe {
        memcpy(
            (&raw const wpa_crypto_funcs).cast_mut().cast(),
            functions,
            52,
        )
    };
    0
}

#[cfg(port_name = "_do_wifi_start")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn _do_wifi_start(mode: u8) -> c_int {
    trace_entry!(_do_wifi_start);
    if unsafe { ic_u8(0x1ea) } != 1 {
        return 0;
    }
    let mut result = 0;
    if mode & 0xfd == 1 {
        let nvs = unsafe { wifi_nvs_get_external() };
        let length = unsafe { ptr::read_unaligned(nvs.add(4).cast::<u32>()) };
        if length.wrapping_add(1) > 1 {
            let index = unsafe { ptr::read(nvs.add(159)) };
            let pmk = unsafe { nvs.add(160 + 107 + 140 * usize::from(index)) };
            unsafe {
                ic_write_u8(0x202, u8::from(wifi_pmk_is_valid(pmk) == 0));
            }
        }
        result = unsafe { wifi_station_start((&raw const g_ic).cast::<u8>().add(0x20e)) };
        if result != 0 {
            unsafe { wifi_log(1, 2, 4, c"sta start fail\n".as_ptr().cast()) };
        }
    }
    if mode == 2 || mode == 3 {
        let table = unsafe { ptr::read(&raw const net80211_funcs).cast::<u8>() };
        let raw = if table.is_null() {
            ptr::null()
        } else {
            unsafe { ptr::read_unaligned(table.add(200).cast::<*const ()>()) }
        };
        result = if raw.is_null() {
            0x102
        } else {
            let start: unsafe extern "C" fn() -> c_int = unsafe { mem::transmute(raw) };
            unsafe { start() }
        };
        if result != 0 {
            unsafe { wifi_log(1, 2, 4, c"ap start fail\n".as_ptr().cast()) };
        }
    }
    result
}

#[cfg(port_name = "_do_wifi_stop")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn _do_wifi_stop(mode: u8) -> c_int {
    trace_entry!(_do_wifi_stop);
    if unsafe { ic_u8(0x1ea) } != 1 {
        return 0;
    }
    let mut result = 0;
    if mode == 1 || mode == 3 {
        let privacy = unsafe { ptr::read((&raw const g_wifi_menuconfig).add(97)) };
        if privacy != 0 && unsafe { ic_u32(0x74) } == 0 {
            let timer = unsafe { (&raw mut g_ic).cast::<u8>().add(0x2bc).cast() };
            unsafe {
                osi_timer(0xe4, timer);
                osi_timer(0xe8, timer);
            }
            let callback = unsafe { ptr::read(&raw const g_rmac_original_scan_cb) };
            if unsafe { ptr::read_volatile(&raw const g_rmac_scan_saved) } != 0
                && !callback.is_null()
            {
                unsafe {
                    wifi_log(
                        1,
                        8,
                        4,
                        c"Stop during scan, firing user callback with FAIL"
                            .as_ptr()
                            .cast(),
                    );
                    wifi_sta_change_mac_internal((&raw const g_rmac_scan_saved_mac).cast(), 0);
                }
                let callback: unsafe extern "C" fn(*mut c_void, u32) =
                    unsafe { mem::transmute(callback) };
                unsafe { callback(ptr::null_mut(), 1) };
            }
            unsafe {
                ptr::write_volatile(&raw mut g_rmac_scan_saved, 0);
                ptr::write(&raw mut g_rmac_original_scan_cb, ptr::null());
                ieee80211_action_vendor_reset_seq_state_external();
                memset((&raw mut g_ic).cast::<u8>().add(0x2d0).cast(), 0, 30);
                memset((&raw mut g_ic).cast::<u8>().add(0x2ee).cast(), 0, 5);
                ic_write_u8(0x2f3, 0);
            }
        }
        result = unsafe { wifi_station_stop() };
        if result != 0 {
            unsafe { wifi_log(1, 2, 4, c"sta stop fail\n".as_ptr().cast()) };
        }
    }
    if mode == 2 || mode == 3 {
        let table = unsafe { ptr::read(&raw const net80211_funcs).cast::<u8>() };
        let raw = if table.is_null() {
            ptr::null()
        } else {
            unsafe { ptr::read_unaligned(table.add(204).cast::<*const ()>()) }
        };
        result = if raw.is_null() {
            0x102
        } else {
            let stop: unsafe extern "C" fn() -> c_int = unsafe { mem::transmute(raw) };
            unsafe { stop() }
        };
        if result != 0 {
            unsafe { wifi_log(1, 2, 4, c"ap stop fail\n".as_ptr().cast()) };
        }
    }
    result
}

#[cfg(port_name = "ieee80211_ioctl")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ioctl(request: *mut u8) -> c_int {
    trace_entry!(ieee80211_ioctl);
    if request.is_null() {
        return 0x102;
    }
    let command = unsafe { ptr::read(request) };
    if command > 116 {
        unsafe { osi_free(request.cast()) };
        return 0x102;
    }
    let mut flags = 0u8;
    unsafe { ptr::write(request.add(1), flags) };
    if unsafe { current_task_is_wifi_task_external() } == 0 {
        flags |= 1;
        unsafe { ptr::write(request.add(1), flags) };
    }
    if command != 49 || unsafe { ptr::read(request.add(8)) } != 2 {
        flags |= 2;
        unsafe { ptr::write(request.add(1), flags) };
    }
    if flags == 3 {
        let get_sem: unsafe extern "C" fn() -> *mut c_void =
            unsafe { mem::transmute(osi_function(0x44)) };
        let sem = unsafe { get_sem() };
        unsafe { ptr::write_unaligned(request.add(16).cast(), sem) };
        if sem.is_null() {
            unsafe {
                osi_free(request.cast());
                wifi_log(
                    1,
                    2,
                    2,
                    c"ioctl: failed to get wifi thread sem".as_ptr().cast(),
                );
            }
            return 0x101;
        }
    }
    if flags & 1 == 0 {
        let result = unsafe { ieee80211_ioctl_process_external(request.cast()) };
        if flags & 2 == 0 {
            return 0;
        }
        unsafe { osi_free(request.cast()) };
        return result;
    }
    let mut result = unsafe { wifi_api_lock_external() };
    if result != 0 {
        unsafe { osi_free(request.cast()) };
        return result;
    }
    let state = unsafe { wifi_get_init_state_external() };
    if state != 3 && command != 38 && command != 0 {
        unsafe {
            wifi_api_unlock_external();
            osi_free(request.cast());
        }
        return 0x3001;
    }
    if unsafe { wifi_is_stop_in_progress_external() } != 0 && command != 2 && command != 26 {
        unsafe {
            wifi_api_unlock_external();
            osi_free(request.cast());
        }
        return 0x3014;
    }
    if unsafe { pp_post(6, request.cast()) } != 0 {
        unsafe {
            wifi_log(
                1,
                2,
                2,
                c"ioctl: failed to post WiFi task %d".as_ptr().cast(),
                c_int::from(command),
            );
            wifi_api_unlock_external();
            osi_free(request.cast());
        }
        return 0x3012;
    }
    unsafe { wifi_api_unlock_external() };
    if flags & 2 == 0 {
        return 0;
    }
    let sem = unsafe { ptr::read_unaligned(request.add(16).cast::<*mut c_void>()) };
    let take: unsafe extern "C" fn(*mut c_void, u32) -> c_int =
        unsafe { mem::transmute(osi_function(0x3c)) };
    if unsafe { take(sem, u32::MAX) } == 1 {
        result = unsafe { ptr::read_unaligned(request.add(12).cast::<c_int>()) };
    }
    unsafe { osi_free(request.cast()) };
    result
}

#[cfg(port_name = "ieee80211_ioctl_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ioctl_process(request: *mut u8) -> c_int {
    trace_entry!(ieee80211_ioctl_process);
    if request.is_null() {
        unsafe { wifi_log(1, 2, 1, c"ioctl_process: invalid arg".as_ptr().cast()) };
        return 0x102;
    }
    let mut result = -1;
    let command = unsafe { ptr::read(request) };
    if command <= 116 {
        let raw = unsafe { ptr::read_unaligned(request.add(4).cast::<*const ()>()) };
        if !raw.is_null() {
            let skip = |cmd: u8| (52..=54).contains(&cmd) || (57..=81).contains(&cmd);
            if unsafe { ic_u32(0x74) } == 0
                || unsafe { ptr::read_volatile(&raw const g_mesh_is_root) } != 0
                || !skip(command)
            {
                unsafe { pm_wake_up() };
            }
            let handler: unsafe extern "C" fn(*mut u8) -> c_int = unsafe { mem::transmute(raw) };
            result = unsafe { handler(request) };
            let next_command = unsafe { ptr::read(request) };
            if unsafe { ic_u32(0x74) } == 0
                || unsafe { ptr::read_volatile(&raw const g_mesh_is_root) } != 0
                || !skip(next_command)
            {
                unsafe { pm_wake_done() };
            }
        }
    }
    let flags = unsafe { ptr::read(request.add(1)) };
    unsafe { ptr::write_unaligned(request.add(12).cast::<c_int>(), result) };
    if flags & 2 == 0 {
        unsafe { osi_free(request.cast()) };
    } else if flags & 3 == 3 {
        let sem = unsafe { ptr::read_unaligned(request.add(16).cast::<*mut c_void>()) };
        if sem.is_null() {
            unsafe {
                wifi_log(
                    1,
                    2,
                    2,
                    c"ioctl_process: wifi thread sem NULL, potential bug, type=%d"
                        .as_ptr()
                        .cast(),
                    u32::from(ptr::read(request)),
                )
            };
        } else {
            let give: unsafe extern "C" fn(*mut c_void) -> c_int =
                unsafe { mem::transmute(osi_function(0x40)) };
            unsafe { give(sem) };
        }
    }
    result
}

#[cfg(port_name = "ieee80211_set_phy_bw")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_set_phy_bw(interface: u32, bandwidth: u8, band: u32) -> c_int {
    trace_entry!(ieee80211_set_phy_bw);
    let ap = unsafe { ic_pointer(0x14).cast::<u8>() };
    let station = unsafe { ic_pointer(0x10).cast::<u8>() };
    let current_band = unsafe { chm_get_current_band_ioctl() };
    if interface == 0 {
        if unsafe { ic_u8(0x29e) } != bandwidth {
            unsafe { ic_write_u8(0x29e, bandwidth) };
            if current_band as u32 == band {
                unsafe {
                    ieee80211_protocol_attach(station, current_band as u8, u32::from(ic_u8(0x2a4)))
                };
            }
        }
    } else if interface == 1 && unsafe { ic_u8(0x29a) } != bandwidth {
        unsafe { ic_write_u8(0x29a, bandwidth) };
        if !ap.is_null() && current_band as u32 == band {
            if bandwidth == 2 {
                unsafe {
                    ieee80211_protocol_attach(ap, current_band as u8, u32::from(ic_u8(0x2a2)))
                };
                let copied = if station.is_null() {
                    false
                } else {
                    let primary = unsafe { ptr::read(station.add(0x142)) };
                    let secondary = unsafe { ptr::read(station.add(0x143)) };
                    let valid = (secondary == 1 && primary.wrapping_sub(1) <= 8)
                        || (secondary == 2 && primary.wrapping_sub(5) <= 8);
                    if valid {
                        unsafe { ptr::write(ap.add(0x143), secondary) };
                    }
                    valid
                };
                if !copied {
                    unsafe { chm_set_snd_chan_external(ap.add(0x142)) };
                }
            } else if bandwidth == 1 {
                unsafe { ptr::write(ap.add(0x143), 0) };
            }
            let secondary = unsafe { ptr::read(ap.add(0x143)) };
            unsafe { ptr::write(nvs_ptr(1020), secondary) };
            let persist = u32::from(unsafe { ic_u8(0x215) } == 0);
            let mut result =
                unsafe { wifi_nvs_set_external(33, secondary as usize as *mut c_void, persist) };
            if result != 0 {
                return result;
            }
            result = unsafe { wifi_nvs_commit_external() };
            if result != 0 {
                return result;
            }
        }
    }
    unsafe { ic_write_u8(0x214, 1) };
    0
}

#[cfg(port_name = "ieee80211_sta_connect")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_sta_connect() -> c_int {
    trace_entry!(ieee80211_sta_connect);
    let station = unsafe { ic_pointer(0x10).cast::<u8>() };
    if station.is_null() {
        unsafe { wifi_log(1, 4, 4, c"sta is null".as_ptr().cast()) };
        return 0x3007;
    }
    let status = unsafe { ptr::read(station.add(0x140)) };
    if status == 1 {
        unsafe { wifi_log(1, 4, 1, c"sta is connecting, return error".as_ptr().cast()) };
        return 0x3007;
    }
    if status == 5 {
        unsafe {
            wifi_log(
                1,
                4,
                2,
                c"sta is connected, disconnect before connecting to new ap"
                    .as_ptr()
                    .cast(),
            )
        };
        return 0;
    }
    unsafe {
        pm_wake_up();
        wifi_log(
            1,
            4,
            4,
            c"connect status %d -> %d".as_ptr().cast(),
            u32::from(ptr::read(station.add(0x140))),
            0,
        );
        ptr::write(station.add(0x140), 0);
    }
    let length = unsafe { ptr::read_unaligned(nvs_ptr(4).cast::<u32>()) };
    if length.wrapping_add(1) <= 1 {
        unsafe {
            pm_wake_done();
            wifi_log(1, 4, 4, c"sta_connect: invalid ssid".as_ptr().cast());
        }
        return 0x300a;
    }
    let channel = if unsafe { ic_u32(0x74) } != 0
        && unsafe { ptr::read_volatile(&raw const g_mesh_is_root) } == 0
        && unsafe { nvs_u8(144) } <= 14
    {
        unsafe { nvs_u8(144) }
    } else {
        0
    };
    let result = unsafe { cnx_sta_connect_cmd(channel) };
    if result != 0 {
        unsafe { pm_wake_done() };
    }
    result
}

#[cfg(port_name = "ieee80211_sta_disconnect")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_sta_disconnect() -> c_int {
    trace_entry!(ieee80211_sta_disconnect);
    let station = unsafe { ic_pointer(0x10).cast::<u8>() };
    if station.is_null() {
        return 0x3007;
    }
    let privacy = unsafe { ptr::read((&raw const g_wifi_menuconfig).add(97)) };
    if privacy != 0 && unsafe { ic_u32(0x74) } == 0 {
        unsafe { wifi_check_and_handle_rmac_timer_pending() };
    }
    unsafe { pm_wake_up() };
    if unsafe { offchan_in_progress_external() } != 0 {
        let a0 = unsafe {
            wifi_log_a0(
                1,
                2,
                4,
                c"Disconnect: Cancelling offchan op before sending deauth"
                    .as_ptr()
                    .cast(),
            )
        };
        unsafe { chm_cancel_op_a0(a0) };
    }
    unsafe {
        scan_cancel_external();
        cnx_csa_cancel_pending_connect();
    }
    if unsafe { ptr::read_unaligned(station.add(0x98).cast::<u32>()) } != 0 {
        unsafe {
            ieee80211_sta_new_state((&raw mut g_ic).cast::<u8>().cast(), 0, 0);
            pm_wake_done();
        }
        return 0;
    }
    unsafe {
        osi_timer(0xe4, station.add(4).cast());
        osi_timer(0xe8, station.add(4).cast());
        osi_timer(0xe4, station.add(0x18).cast());
        osi_timer(0xe8, station.add(0x18).cast());
        let cnx_timer = (&raw mut g_cnxMgr).add(0xff4).cast();
        osi_timer(0xe4, cnx_timer);
        osi_timer(0xe8, cnx_timer);
        cnx_remove_all_rc_external();
        pm_wake_done();
    }
    if unsafe { ic_u32(0x74) } != 0 { -1 } else { 0 }
}

#[cfg(port_name = "wifi_hw_start")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_hw_start(vif: u32) {
    trace_entry!(wifi_hw_start);
    let mask = (1u32 << (vif & 31)) as u8;
    let started = unsafe { ic_u8(0x245) };
    if started & mask != 0 {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ioctl.c".as_ptr(),
                2753,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let active = unsafe { ic_u8(0x246) };
    if active & mask != 0 {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ioctl.c".as_ptr(),
                2754,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    if started == 0 {
        unsafe {
            ieee80211_set_hmac_stop(0);
            osi_void(0xc8);
            osi_void(0xf8);
            if ptr::read_volatile(&raw const g_mac_sleep_en) != 0 {
                osi_void(0x104);
            }
            osi_void(0xd4);
            osi_void(0x188);
            wifi_reset_mac_external();
            ic_mac_init();
            chm_init_external((&raw mut g_ic).cast::<u8>().cast());
            ic_set_interrupt_handler();
            chip_enable_external();
            pm_noise_check_enable();
        }
    } else if active == 0 {
        unsafe {
            osi_void(0xc8);
            osi_void(0xf8);
            if ptr::read_volatile(&raw const g_mac_sleep_en) != 0 {
                pm_mac_wakeup();
            }
            let is_chip: unsafe extern "C" fn() -> bool = mem::transmute(osi_function(4));
            if is_chip() {
                osi_void(0xd4);
            }
            ic_mac_init();
        }
    }
    unsafe {
        ic_write_u8(0x245, started | mask);
        ic_write_u8(0x246, active | mask);
        if vif == 0 {
            pm_disconnected_start();
        }
    }
}

#[cfg(port_name = "wifi_hw_stop")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_hw_stop(vif: u32) {
    trace_entry!(wifi_hw_stop);
    let bit = (1u32 << (vif & 31)) as u8;
    let mut started = unsafe { ptr::read_volatile((&raw const g_ic).cast::<u8>().add(0x245)) };
    if started & bit == 0 {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ioctl.c".as_ptr(),
                0xb08,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let mut active = unsafe { ptr::read_volatile((&raw const g_ic).cast::<u8>().add(0x246)) };
    if active & bit == 0 {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ioctl.c".as_ptr(),
                0xb0d,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    started &= !bit;
    active &= !bit;
    unsafe {
        ptr::write_volatile((&raw mut g_ic).cast::<u8>().add(0x245), started);
        ptr::write_volatile((&raw mut g_ic).cast::<u8>().add(0x246), active);
    }
    if started == 0 {
        unsafe {
            ieee80211_set_hmac_stop(1);
            pm_noise_check_disable();
            wifi_stop_sw_txq_external();
            ic_stop_hw_txq();
            chip_disable_external();
            chm_deinit_external();
            ic_mac_deinit();
            ic_clear_interrupt_handler();
            osi_void(0x18c);
            osi_void(0xd0);
            if ptr::read_volatile(&raw const g_mac_sleep_en) != 0 {
                osi_void(0x100);
            }
        }
    } else if active == 0 {
        unsafe {
            ic_mac_deinit();
            let is_chip: unsafe extern "C" fn() -> bool = mem::transmute(osi_function(4));
            if is_chip() {
                osi_void(0xd0);
            }
            if ptr::read_volatile(&raw const g_mac_sleep_en) != 0 {
                pm_mac_sleep();
            }
        }
    }
    unsafe {
        if started == 0 || active == 0 {
            osi_void(0xfc);
            osi_void(0xcc);
        }
        if vif == 0 {
            pm_disconnected_stop();
        }
    }
}

#[cfg(port_name = "wifi_lmac_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_lmac_init(config: *const u8) -> c_int {
    trace_entry!(wifi_lmac_init);
    let menu = &raw const g_wifi_menuconfig;
    let mut rx_count = unsafe { ptr::read_unaligned(menu.cast::<u32>()) };
    if rx_count.wrapping_sub(2) > 23 {
        unsafe {
            wifi_log(
                1,
                1,
                2,
                c"init rx buffer number=%d, change to default %d\n"
                    .as_ptr()
                    .cast(),
                rx_count,
                10,
            )
        };
        rx_count = 10;
    }
    let option = if unsafe { ptr::read_unaligned(menu.add(8).cast::<u32>()) } == 0 {
        unsafe { ptr::read_unaligned(menu.add(12).cast::<u32>()) }
    } else {
        0
    };
    unsafe {
        wifi_log(
            1,
            1,
            3,
            c"wifi firmware version: %s".as_ptr().cast(),
            c"5bb751d".as_ptr(),
        );
        wifi_log(
            1,
            1,
            3,
            c"wifi certification version: v%d.%d".as_ptr().cast(),
            7,
            0,
        );
        wifi_log(
            1,
            1,
            3,
            c"config NVS flash: %s".as_ptr().cast(),
            if ptr::read_unaligned(config.add(104).cast::<u32>()) != 0 {
                c"enabled".as_ptr()
            } else {
                c"disabled".as_ptr()
            },
        );
        wifi_log(
            1,
            1,
            3,
            c"config nano formatting: %s".as_ptr().cast(),
            if ptr::read_unaligned(config.add(108).cast::<u32>()) != 0 {
                c"enabled".as_ptr()
            } else {
                c"disabled".as_ptr()
            },
        );
    }
    let interval = unsafe { ptr::read_unaligned(nvs_ptr(1016).cast::<u16>()) };
    unsafe { ic_set_beacon_int(u32::from(interval) / 100 * 102_400) };
    let result = unsafe { ic_init(rx_count, option, 1) };
    if result != 0 {
        unsafe { ic_deinit() };
    }
    result
}

#[cfg(port_name = "wifi_menuconfig_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_menuconfig_init(config: *const u8) -> c_int {
    trace_entry!(wifi_menuconfig_init);
    let menu = (&raw const g_wifi_menuconfig).cast_mut();
    unsafe { memset(menu.cast(), 0, 104) };
    if config.is_null() {
        unsafe {
            wifi_log(
                1,
                1,
                1,
                c"parameter config should not be NULL".as_ptr().cast(),
            )
        };
        return 0x102;
    }
    let get_i32 = |offset: usize| unsafe { ptr::read_unaligned(config.add(offset).cast::<i32>()) };
    let get_u32 = |offset: usize| unsafe { ptr::read_unaligned(config.add(offset).cast::<u32>()) };
    let magic = get_u32(156);
    if magic != 0x1f2f_3f4f {
        unsafe {
            wifi_log(
                1,
                1,
                1,
                c"invalid magic number %x, call WIFI_INIT_CONFIG_DEFAULT to init config"
                    .as_ptr()
                    .cast(),
                magic,
            )
        };
        return 0x102;
    }
    let crypto_size = get_u32(4);
    let crypto_version = get_u32(8);
    if crypto_size != 52 || crypto_version != 1 {
        unsafe {
            wifi_log(
                1,
                1,
                1,
                c"wpa crypto funcs expected size=%d version=%d, actual size=%d version=%d"
                    .as_ptr()
                    .cast(),
                52,
                1,
                crypto_size,
                crypto_version,
            )
        };
        return 0x102;
    }
    let static_rx = get_u32(56);
    if static_rx.wrapping_sub(2) > 30 {
        unsafe {
            wifi_log(
                1,
                1,
                1,
                c"static rx buf number %d is out of range".as_ptr().cast(),
                static_rx,
            )
        };
        return 0x102;
    }
    let dynamic_rx = get_i32(60);
    if dynamic_rx > 1024 {
        unsafe {
            wifi_log(
                1,
                1,
                1,
                c"dynamic rx buf number %d is out of range".as_ptr().cast(),
                dynamic_rx,
            )
        };
        return 0x102;
    }
    let tx_type = get_i32(64);
    if tx_type == 0 {
        let count = get_u32(68);
        if count.wrapping_sub(1) > 63 {
            unsafe {
                wifi_log(
                    1,
                    1,
                    1,
                    c"static tx buf number %d is out of range".as_ptr().cast(),
                    count,
                )
            };
            return 0x102;
        }
    } else if tx_type == 1 {
        let count = get_u32(72);
        if count.wrapping_sub(1) > 127 {
            unsafe {
                wifi_log(
                    1,
                    1,
                    1,
                    c"dynamic tx buf number %d is out of range".as_ptr().cast(),
                    count,
                )
            };
            return 0x102;
        }
    } else {
        unsafe { wifi_log(1, 1, 1, c"tx buf type %d error".as_ptr().cast(), tx_type) };
        return 0x102;
    }
    let mgmt = get_u32(124);
    if mgmt.wrapping_sub(6) > 26 {
        unsafe {
            wifi_log(
                1,
                1,
                1,
                c"management short buf number %d is out of range"
                    .as_ptr()
                    .cast(),
                mgmt,
            )
        };
        return 0x102;
    }
    if get_i32(92) != 0 {
        let window = get_u32(112);
        if window.wrapping_sub(2) > 30 {
            unsafe { wifi_log(1, 1, 1, c"rx ba window %d error".as_ptr().cast(), window) };
            return 0x102;
        }
    }
    let core = get_u32(116);
    if core > 1 {
        unsafe { wifi_log(1, 1, 1, c"invalid core id %d".as_ptr().cast(), core) };
        return 0x102;
    }
    for (source, destination) in [
        (56usize, 0usize),
        (60, 4),
        (64, 8),
        (68, 12),
        (72, 16),
        (84, 20),
        (88, 24),
        (92, 28),
        (96, 32),
        (112, 48),
        (116, 52),
        (120, 56),
        (124, 60),
        (100, 76),
        (140, 80),
        (76, 84),
        (80, 88),
        (144, 92),
        (152, 100),
    ] {
        unsafe { ptr::write_unaligned(menu.add(destination).cast::<u32>(), get_u32(source)) };
    }
    unsafe {
        ptr::write_unaligned(menu.add(36).cast::<u32>(), u32::from(get_i32(104) != 0));
        ptr::write_unaligned(menu.add(40).cast::<u32>(), u32::from(get_i32(108) != 0));
        ptr::write_unaligned(
            menu.add(64).cast::<u64>(),
            ptr::read_unaligned(config.add(128).cast()),
        );
        ptr::write(menu.add(72), ptr::read(config.add(136)));
        let dump = ptr::read(config.add(148));
        ptr::write(menu.add(96), dump);
        if dump != 0 {
            wifi_log(1, 1, 2, c"Enable dump HE-SIGB".as_ptr().cast());
        }
    }
    0
}

#[cfg(port_name = "wl_clear_ap_no_lr")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wl_clear_ap_no_lr() {
    trace_entry!(wl_clear_ap_no_lr);
    unsafe { ptr::write_volatile(&raw mut ap_no_lr, 0) };
}

#[cfg(port_name = "cnx_csa_cancel_pending_connect")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cnx_csa_cancel_pending_connect() {
    trace_entry!(cnx_csa_cancel_pending_connect);
    if !unsafe { ptr::read(&raw const s_csa_timer_bss) }.is_null() {
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"disconnect during CSA: cancel deferred connect, keep CSA running"
                    .as_ptr()
                    .cast(),
            );
            ptr::write(&raw mut s_csa_timer_bss, ptr::null_mut());
        }
    }
}

#[cfg(port_name = "cnx_rc_update_age")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cnx_rc_update_age(candidate: *mut u8, age: u8, mode: c_int) {
    trace_entry!(cnx_rc_update_age);
    if mode == 0 {
        unsafe { ptr::write(candidate.add(0xa9), age) };
    } else if mode == 1 {
        let value = unsafe { ptr::read(candidate.add(0xa9)) };
        unsafe { ptr::write(candidate.add(0xa9), value.wrapping_add(age)) };
    }
}

#[cfg(port_name = "cnx_check_bssid_in_blacklist")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cnx_check_bssid_in_blacklist(bssid: *const u8) -> c_int {
    trace_entry!(cnx_check_bssid_in_blacklist);
    let mut entry =
        unsafe { ptr::read_unaligned((&raw const g_cnxMgr).add(0xfd8).cast::<*mut u8>()) };
    while !entry.is_null() {
        if unsafe { memcmp(bssid.cast(), entry.cast(), 6) } == 0 {
            return 1;
        }
        entry = unsafe { ptr::read_unaligned(entry.add(8).cast::<*mut u8>()) };
    }
    0
}

#[cfg(port_name = "cnx_rc_search")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cnx_rc_search(address: *const u8) -> *mut u8 {
    trace_entry!(cnx_rc_search);
    let count = usize::from(unsafe { ptr::read((&raw const g_cnxMgr).add(0xfde)) });
    for index in 0..count {
        let entry = unsafe {
            ptr::read_unaligned(
                (&raw const g_cnxMgr)
                    .add(0xfc8 + 4 * index)
                    .cast::<*mut u8>(),
            )
        };
        if !entry.is_null() && unsafe { memcmp(entry.add(4).cast(), address.cast(), 6) } == 0 {
            return entry;
        }
    }
    ptr::null_mut()
}

#[cfg(port_name = "cnx_rc_update_rssi")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cnx_rc_update_rssi(candidate: *mut u8, rssi: i8, smooth: c_int) {
    trace_entry!(cnx_rc_update_rssi);
    unsafe { ptr::write(candidate.add(0xa6), rssi as u8) };
    let previous = unsafe { ptr::read(candidate.add(0xa4)) } as i8 as c_int;
    let mut next = c_int::from(rssi);
    if previous != 0 {
        if smooth != 0 {
            next = (13 * previous + 3 * next) / 16;
        }
        let old_delta = unsafe { ptr::read(candidate.add(0xa5)) } as i8 as c_int;
        let mut delta = next - previous;
        if old_delta != 0 {
            delta = (6 * delta + 10 * old_delta) / 16;
        }
        unsafe { ptr::write(candidate.add(0xa5), delta as u8) };
    }
    unsafe {
        ptr::write(candidate.add(0xa4), next as u8);
        ic_write_u8(0xfd, rssi as u8);
    }
}

#[cfg(port_name = "cnx_rc_update_state_metric")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cnx_rc_update_state_metric(candidate: *mut u8, value: c_int, mode: c_int) {
    trace_entry!(cnx_rc_update_state_metric);
    let metric = unsafe { candidate.add(0xa7) };
    if mode == 1 {
        let current = unsafe { ptr::read_volatile(metric) };
        unsafe { ptr::write_volatile(metric, current.wrapping_add(value as u8)) };
    } else if mode == 0 {
        unsafe { ptr::write_volatile(metric, value as u8) };
    }
    if unsafe { ptr::read_volatile(metric) } >= 128 {
        unsafe { ptr::write_volatile(metric, 0) };
    }
    let current =
        unsafe { ptr::read_unaligned((&raw const g_cnxMgr).add(0xfe0).cast::<*mut u8>()) };
    let is_current = current == candidate;
    let limit = if is_current { 15 } else { 10 };
    let state = unsafe { ptr::read_volatile(metric) } as i8 as c_int;
    if state > limit {
        unsafe { ptr::write_volatile(metric, limit as u8) };
    } else if state == 0 && !is_current {
        unsafe { cnx_remove_rc_external(candidate) };
    }
}

#[cfg(port_name = "cnx_can_do_obss_scan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cnx_can_do_obss_scan() -> c_int {
    trace_entry!(cnx_can_do_obss_scan);
    if unsafe { ic_u32(0x23c) } & 1 == 0 {
        unsafe { wifi_log(1, 8, 4, c"obss scan is disabled".as_ptr().cast()) };
        return 0;
    }
    let station = unsafe { ic_pointer(0x10).cast::<u8>() };
    if station.is_null() {
        unsafe { wifi_log(1, 8, 4, c"obss scan stop: sta not start".as_ptr().cast()) };
        return 0;
    }
    let state = unsafe { ptr::read_unaligned(station.add(0x98).cast::<u32>()) };
    if state != 5 {
        unsafe {
            wifi_log(
                1,
                8,
                4,
                c"obss scan stop: sta state %d not run".as_ptr().cast(),
                state,
            )
        };
        return 0;
    }
    if !unsafe { ptr::read_unaligned(station.add(0xe4).cast::<*mut u8>()) }.is_null() {
        return 1;
    }
    unsafe {
        wifi_log(
            1,
            8,
            4,
            c"obss scan stop: sta not connect to ap".as_ptr().cast(),
        )
    };
    0
}

#[cfg(port_name = "cnx_update_bss")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn cnx_update_bss(candidate: *mut u8, info: *const u8, frame: *const u8) {
    trace_entry!(cnx_update_bss);
    unsafe { memcpy(candidate.add(4).cast(), frame.add(0x10).cast(), 6) };
    let basic = unsafe { ptr::read_unaligned(info.add(0x28).cast::<*mut c_void>()) };
    let extended = unsafe { ptr::read_unaligned(info.add(0x2c).cast::<*mut c_void>()) };
    unsafe { ieee80211_setup_rateset_external(candidate.add(0x73), basic, extended, 15) };
}

#[cfg(port_name = "ieee80211_cnx_attach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_cnx_attach() {
    trace_entry!(ieee80211_cnx_attach);
    unsafe {
        memset((&raw mut g_cnxMgr).cast(), 0, 0x1008);
        ic_write_pointer(0, (&raw mut g_cnxMgr).cast());
        ptr::write_unaligned((&raw mut g_cnxMgr).cast::<u32>(), 2);
        ptr::write((&raw mut g_cnxMgr).add(0xfdd), 15);
        ic_register_tx_cb(cnx_probe_rc_tx_cb as *const (), 0, 1);
    }
}
