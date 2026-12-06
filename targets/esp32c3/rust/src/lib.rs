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

    #[link_name = "cipher_type_map_public_to_internal"]
    fn cipher_type_map_public_to_internal_external(cipher: u32) -> u32;
    fn cnx_auth_done();
    fn cnx_do_handoff_internal(arg: *mut c_void) -> c_int;
    fn cnx_node_search(address: *const u8) -> *mut u8;
    #[link_name = "esp_wifi_get_sta_hw_key_idx_internal"]
    fn esp_wifi_get_sta_hw_key_idx_external(index: u32, flags: u32) -> c_int;
    fn esp_wifi_set_appie_internal(kind: u8, data: *mut u8, length: u16, flag: u8) -> c_int;
    #[link_name = "esp_wifi_unregister_wpa_cb_internal"]
    fn esp_wifi_unregister_wpa_cb_external() -> c_int;
    #[link_name = "esp_wifi_unregister_wpa2_cb_internal"]
    fn esp_wifi_unregister_wpa2_cb_external() -> c_int;
    fn wifi_get_macaddr(interface: u8, address: *mut u8) -> c_int;
    #[link_name = "wifi_init_completed"]
    fn wifi_init_completed_external() -> c_int;
    fn wifi_nvs_commit();
    fn wifi_nvs_set(item: u32, value: *mut c_void, to_flash: u32);
    fn wifi_set_wps_start_flag(flag: u8) -> c_int;
    fn wifi_sta_reg_eapol_txdone_cb(callback: *mut c_void);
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
    fn wifi_log(level: u32, module: u32, severity: u32, format: *const u8, ...);
    fn chm_get_snd_chan_mode(channel: u8) -> u32;
    fn current_task_is_wifi_task() -> c_int;
    fn esp_wifi_ap_get_sta_aid_local(argument: *mut c_void) -> c_int;
    fn esp_wifi_ipc_internal(config: *mut c_void, wait: c_int) -> c_int;
    fn esp_wifi_stop() -> c_int;
    fn ic_register_promis_rx_cb(callback: *mut c_void);
    fn ic_set_keep_alive_time(time: u32) -> c_int;
    fn ic_set_sleep_min_active_time(time: u32) -> c_int;
    fn ic_set_sleep_wait_broadcast_data_time(time: u32) -> c_int;
    fn ieee80211_regdomain_check_channel(channel: u8) -> c_int;
    fn pm_get_sleep_type() -> u32;
    #[link_name = "wifi_api_lock"]
    fn wifi_api_lock_external() -> c_int;
    #[link_name = "wifi_api_unlock"]
    fn wifi_api_unlock_external() -> c_int;
    fn wifi_clear_ap_list_process(request: *mut c_void) -> c_int;
    fn wifi_disconnect_process(request: *mut c_void) -> c_int;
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
        wifi_nvs_set(13, nvs_ptr(160).cast(), to_flash);
        wifi_nvs_commit();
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

#[cfg(port_name = "ieee80211_set_key")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_set_key(index: u32, key: *mut c_void) -> c_int {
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

#[cfg(port_name = "esp_wifi_ap_notify_node_sae_auth_done")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_notify_node_sae_auth_done(node: *mut u8) -> c_int {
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

#[cfg(port_name = "esp_wifi_set_wps_cb_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_wps_cb_internal(callback: *mut c_void) -> c_int {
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

#[cfg(port_name = "esp_wifi_register_80211_tx_cb")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_register_80211_tx_cb(callback: *mut c_void) -> c_int {
    trace_entry!(esp_wifi_register_80211_tx_cb);
    if unsafe { wifi_init_completed_external() } == 0 {
        0x3001
    } else {
        unsafe { ic_write_pointer(0x1c0, callback) };
        0
    }
}

#[cfg(port_name = "esp_wifi_set_promiscuous_rx_cb")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_promiscuous_rx_cb(callback: *mut c_void) -> c_int {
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
    if unsafe { current_task_is_wifi_task() } == 0 {
        let lock = unsafe { ptr::read(&raw const s_wifi_api_lock) };
        if !lock.is_null() {
            unsafe { osi_mutex(0x58, lock) };
        }
    }
    0
}

#[cfg(port_name = "wifi_assert")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_assert(condition: c_int, first: *const u8, second: *const u8, line: u32) {
    trace_entry!(wifi_assert);
    if condition != 0 {
        return;
    }
    unsafe { wifi_log(4, 1, 1, b"%s %s %u\n\0".as_ptr(), first, second, line) };
    loop {
        core::hint::spin_loop();
    }
}

#[cfg(port_name = "wifi_event_post")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_event_post(event_id: i32, data: *mut c_void, data_size: u32) -> c_int {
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
    let allowed = unsafe { ieee80211_regdomain_check_channel(channel) };
    if allowed == 0 || secondary > 2 {
        return 0;
    }
    let mode = unsafe { chm_get_snd_chan_mode(channel) };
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
    let request = unsafe { request_without_argument(4, wifi_disconnect_process as *const ()) };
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

#[cfg(port_name = "esp_wifi_set_vendor_ie_cb")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_set_vendor_ie_cb(callback: *mut c_void, context: *mut c_void) -> c_int {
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

#[cfg(port_name = "esp_wifi_get_channel")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_channel(primary: *mut u8, secondary: *mut u32) -> c_int {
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
    if unsafe { current_task_is_wifi_task() } == 0 {
        unsafe { osi_mutex(0x54, lock) };
    }
    0
}

#[cfg(port_name = "esp_wifi_ap_get_sta_list")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_ap_get_sta_list(station_list: *mut c_void) -> c_int {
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

#[cfg(port_name = "esp_wifi_get_config")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_config(interface: u32, config: *mut c_void) -> c_int {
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

#[cfg(port_name = "esp_wifi_get_country")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_country(country: *mut c_void) -> c_int {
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

#[cfg(port_name = "esp_wifi_get_scan_parameters")]
#[unsafe(no_mangle)]
pub extern "C" fn esp_wifi_get_scan_parameters(output: *mut c_void) -> c_int {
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
