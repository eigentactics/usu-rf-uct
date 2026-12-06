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

#[cfg(rust_trace)]
unsafe extern "C" {
    fn __cyg_profile_func_enter(function: *const (), caller: *const ());
}

#[allow(dead_code)]
unsafe extern "C" {
    static mut g_wifi_nvs: *mut u8;
    static mut g_misc_nvs: *mut u8;
    static mut g_osi_funcs_p: *mut u8;
    static mut g_ic: u8;
    static g_sta_connected_flag: u8;

    #[link_name = "cipher_type_map_public_to_internal"]
    fn cipher_type_map_public_to_internal_external(cipher: u32) -> u32;
    fn cnx_auth_done();
    fn cnx_do_handoff_internal(arg: *mut c_void) -> c_int;
    fn cnx_node_search(address: *const u8) -> *mut u8;
    fn esp_wifi_set_appie_internal(kind: u8, data: *mut u8, length: u16, flag: u8) -> c_int;
    #[link_name = "esp_wifi_unregister_wpa_cb_internal"]
    fn esp_wifi_unregister_wpa_cb_external() -> c_int;
    #[link_name = "esp_wifi_unregister_wpa2_cb_internal"]
    fn esp_wifi_unregister_wpa2_cb_external() -> c_int;
    fn wifi_get_macaddr(interface: u8, address: *mut u8) -> c_int;
    fn wifi_set_wps_start_flag(flag: u8) -> c_int;
    fn wifi_sta_reg_eapol_txdone_cb(callback: *mut c_void);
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
            trace_entry($function as *const ());
        }
    };
}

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
#[allow(dead_code)]
unsafe fn ic_u8(offset: usize) -> u8 {
    let base = &raw const g_ic;
    unsafe { ptr::read(base.add(offset)) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_u16(offset: usize) -> u16 {
    let base = &raw const g_ic;
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_u32(offset: usize) -> u32 {
    let base = &raw const g_ic;
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_pointer(offset: usize) -> *mut c_void {
    let base = &raw const g_ic;
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_write_u8(offset: usize, value: u8) {
    let base = &raw mut g_ic;
    unsafe { ptr::write(base.add(offset), value) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_write_u16(offset: usize, value: u16) {
    let base = &raw mut g_ic;
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_write_u32(offset: usize, value: u32) {
    let base = &raw mut g_ic;
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
#[allow(dead_code)]
unsafe fn ic_write_pointer(offset: usize, value: *mut c_void) {
    let base = &raw mut g_ic;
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
    let table = unsafe { ptr::read(&raw const g_osi_funcs_p) };
    let raw = unsafe { ptr::read_unaligned(table.add(176).cast::<*const ()>()) };
    let free: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(raw) };
    unsafe { free(allocation) };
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

#[cfg(port_name = "esp_wifi_register_eapol_txdonecb_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_register_eapol_txdonecb_internal(callback: *mut c_void) -> c_int {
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

#[cfg(port_name = "wifi_sta_connect_internal_process")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_sta_connect_internal_process(arg: *mut c_void) -> c_int {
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
    unsafe { esp_wifi_set_appie_internal(kind, ptr::null_mut(), 0, 0) }
}

#[cfg(port_name = "esp_wifi_get_macaddr_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_macaddr_internal(interface: u8, address: *mut u8) -> c_int {
    trace_entry!(esp_wifi_get_macaddr_internal);
    unsafe { wifi_get_macaddr(interface, address) }.wrapping_sub(1)
}

#[cfg(port_name = "esp_wifi_register_wpa2_cb_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_register_wpa2_cb_internal(callbacks: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_register_wpa2_cb_internal);
    unsafe { esp_wifi_unregister_wpa2_cb_external() };
    unsafe { ic_write_pointer(0x1b8, callbacks) };
    0
}

#[cfg(port_name = "esp_wifi_register_wpa_cb_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_register_wpa_cb_internal(callbacks: *mut c_void) -> c_int {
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

#[cfg(port_name = "rsn_cipher")]
unsafe extern "C" {
    static g_wifi_menuconfig: u8;
}

#[cfg(port_name = "ieee80211_parse_action")]
unsafe extern "C" {
    fn memcmp(left: *const c_void, right: *const c_void, count: usize) -> c_int;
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
