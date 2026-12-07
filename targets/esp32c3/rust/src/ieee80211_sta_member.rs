// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Station member bodies over the pinned net80211 byte layouts.

#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, mem, ptr};

unsafe extern "C" {
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static mut g_wifi_nvs: *mut u8;
    static g_wifi_menuconfig: u8;
    static mut g_dynamic_cs: u8;
    static mut s_disconnect_evt_pending: u8;
    static mut s_pending_disconnect_evt: u8;
    static mut s_eapol_txdone_cb: *mut c_void;
    static mut sta_rxcb: *mut c_void;
    static mut g_osi_funcs_p: *mut u8;
    static mut sta_csa_timer: u8;

    fn wifi_log(first: u32, module: u32, level: u32, format: *const u8, ...);
    fn wifi_event_post(event: u32, data: *mut c_void, length: u32);
    fn set_rx_sense(value: i32);
    fn sta_input(interface: *mut u8, buffer: *mut u8, third: u32, fourth: u32) -> i32;
    fn ic_register_tx_cb(callback: *const (), slot: u32, enabled: u32);
    #[link_name = "sta_eapol_txdone_cb"]
    fn sta_eapol_txdone_callback();
    fn hal_enable_sta_tsf();
    fn hal_disable_sta_tsf();
    fn ic_set_vif(
        first: u32,
        second: u32,
        argument: *mut c_void,
        fourth: u32,
        fifth: u32,
        sixth: u32,
    );
    fn ftm_initiator_cleanup();
    fn wifi_disconnect_process(argument: u32);
    fn clear_bss_queue();
    #[link_name = "ieee80211_wme_standard_ac_to_esp_ac"]
    fn map_standard_ac(ac: u8) -> u8;
    #[link_name = "ieee80211_sta_new_state"]
    fn sta_new_state_external(ic: *mut u8, state: u32, reason: u32);
    fn ieee80211_send_mgmt(node: *mut u8, subtype: u32, argument: u32);
    #[link_name = "sta_is_wpa3_enabled"]
    fn wpa3_enabled_external() -> u32;
    fn pm_on_coex_schm_status_config(status: u32);
    fn pm_on_coex_schm_process_restart();
    fn cnx_auth_timeout();
    fn ieee80211w_get_active_igtk_key_id(interface: u32) -> u32;
    fn ieee80211_is_action_category_robust(category: i32) -> i32;
    fn ieee80211_crypto_gmac_decrypt(interface: u32, buffer: *mut c_void) -> i32;
    fn ieee80211_crypto_aes_128_cmac_decrypt(interface: u32, buffer: *mut c_void) -> i32;
    fn ieee80211_get_key(index: u32) -> *mut u8;
    fn wifi_nvs_get() -> *mut u8;
    fn wifi_nvs_compare_cfg_diff(item: u32, value: *mut c_void) -> i32;
    fn wifi_nvs_set(item: u32, value: u32, argument: u32) -> i32;
    fn wifi_nvs_commit() -> i32;
    fn chm_get_band_from_chan(channel: u8) -> u32;
    fn cnx_csa_fn();
    fn wifi_mesh_event_post(event: u32, data: *mut c_void, length: u32);
}

#[inline(always)]
unsafe fn load16(base: *const u8, offset: usize) -> u16 {
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn osi_pointer(offset: usize) -> usize {
    let table = unsafe { ptr::read(&raw const g_osi_funcs_p) };
    unsafe { load32(table, offset) as usize }
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn store32(base: *mut u8, offset: usize, value: u32) {
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[cfg(port_name = "ieee80211_wme_standard_ac_to_esp_ac")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_wme_standard_ac_to_esp_ac(ac: u8) -> u8 {
    trace_entry!(ieee80211_wme_standard_ac_to_esp_ac);
    let mapped = [2u8, 3, 1, 0];
    if ac < 4 {
        unsafe { *mapped.as_ptr().add(usize::from(ac)) }
    } else {
        unsafe {
            wifi_log(1, 32, 1, c"invalid ac=%d".as_ptr().cast(), u32::from(ac));
        }
        ac
    }
}

#[cfg(port_name = "ieee80211_parse_wmeparams")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_parse_wmeparams(node: *mut u8, element: *const u8) -> i32 {
    trace_entry!(ieee80211_parse_wmeparams);
    if unsafe { ptr::read(element.add(1)) } <= 23 {
        return -1;
    }
    let qos = unsafe { ptr::read(element.add(8)) };
    let count = qos & 15;
    if unsafe { ptr::read(node.add(0x25)) } != 0 && unsafe { ptr::read(node.add(0x87)) } == count {
        return 0;
    }
    unsafe {
        ptr::write(node.add(0x25), 1);
        ptr::write(node.add(0x87), count);
        ptr::write(node.add(0x10), qos >> 7);
    }
    let mut ac = 0u8;
    while ac < 4 {
        let mapped = unsafe { map_standard_ac(ac) };
        let source = unsafe { element.add(10 + usize::from(ac) * 4) };
        let destination = unsafe { node.add(0x89 + usize::from(mapped) * 7) };
        let first = unsafe { ptr::read(source) };
        let second = unsafe { ptr::read(source.add(1)) };
        unsafe {
            ptr::write(destination, (first >> 4) & 1);
            ptr::write(destination.add(1), first & 15);
            ptr::write(destination.add(2), second & 15);
            ptr::write(destination.add(3), second >> 4);
            ptr::write(destination.add(4), ptr::read(source.add(2)));
        }
        ac += 1;
    }
    1
}

#[cfg(port_name = "ieee80211_sta_tx_disconnect_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_sta_tx_disconnect_cb() {
    trace_entry!(ieee80211_sta_tx_disconnect_cb);
    if unsafe { ptr::read(&raw const s_disconnect_evt_pending) } != 0 {
        unsafe {
            wifi_event_post(5, (&raw mut s_pending_disconnect_evt).cast(), 41);
            ptr::write(&raw mut s_disconnect_evt_pending, 0);
        }
    }
}

#[cfg(port_name = "reset_cs_thres")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn reset_cs_thres() {
    trace_entry!(reset_cs_thres);
    if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x298)) } == 0 {
        return;
    }
    unsafe {
        ptr::write((&raw mut g_dynamic_cs).add(2), 0);
        ptr::write((&raw mut g_dynamic_cs).add(8), (-99i8) as u8);
        set_rx_sense(-99);
    }
}

#[cfg(port_name = "sta_get_owe_data")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_get_owe_data() -> *mut u8 {
    trace_entry!(sta_get_owe_data);
    let nvs = unsafe { ptr::read(&raw const g_wifi_nvs) };
    unsafe { nvs.add(0x41c) }
}

#[cfg(any(
    port_name = "sta_is_bss_max_idle_enabled",
    port_name = "sta_is_wifi_ent_enabled",
    port_name = "sta_support_auto_mode_connect_passive_channel_hidden_ap"
))]
unsafe fn feature_bit(bit: u32) -> u32 {
    (unsafe { load32(&raw const g_wifi_menuconfig, 64) } >> bit) & 1
}

#[cfg(port_name = "sta_is_bss_max_idle_enabled")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_is_bss_max_idle_enabled() -> u32 {
    trace_entry!(sta_is_bss_max_idle_enabled);
    unsafe { feature_bit(8) }
}

#[cfg(port_name = "sta_is_wifi_ent_enabled")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_is_wifi_ent_enabled() -> u32 {
    trace_entry!(sta_is_wifi_ent_enabled);
    unsafe { feature_bit(7) }
}

#[cfg(port_name = "sta_support_auto_mode_connect_passive_channel_hidden_ap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_support_auto_mode_connect_passive_channel_hidden_ap() -> u32 {
    trace_entry!(sta_support_auto_mode_connect_passive_channel_hidden_ap);
    unsafe { feature_bit(9) }
}

#[cfg(port_name = "sta_is_wpa3_enabled")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_is_wpa3_enabled() -> u32 {
    trace_entry!(sta_is_wpa3_enabled);
    let callbacks = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x1b4) as usize as *mut u8 };
    if unsafe { load32(callbacks, 72) } == 0 || unsafe { load32(callbacks, 76) } == 0 {
        0
    } else {
        (unsafe { load32(&raw const g_wifi_menuconfig, 64) }) & 1
    }
}

#[cfg(port_name = "sta_rx_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_rx_cb(buffer: *mut u8, first: u32, second: u32) {
    trace_entry!(sta_rx_cb);
    let interface = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    unsafe {
        sta_input(interface, buffer, first, second);
    }
}

#[cfg(port_name = "wifi_sta_reg_eapol_txdone_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_sta_reg_eapol_txdone_cb(callback: *mut c_void) {
    trace_entry!(wifi_sta_reg_eapol_txdone_cb);
    unsafe {
        ptr::write(&raw mut s_eapol_txdone_cb, callback);
        ic_register_tx_cb(sta_eapol_txdone_callback as *const (), 3, 1);
    }
}

#[cfg(port_name = "wifi_sta_reg_rxcb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_sta_reg_rxcb(callback: *mut c_void) {
    trace_entry!(wifi_sta_reg_rxcb);
    unsafe {
        ptr::write(&raw mut sta_rxcb, callback);
    }
}

#[cfg(port_name = "wifi_station_start")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_station_start(argument: *mut c_void) -> i32 {
    trace_entry!(wifi_station_start);
    let station = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    if station.is_null() {
        return 0x3007;
    }
    if unsafe { ptr::read(station.add(0x141)) } & 2 != 0 {
        return 0;
    }
    unsafe {
        ptr::write(&raw mut s_disconnect_evt_pending, 0);
    }
    let no_11b = unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1d4)) };
    let callbacks = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x1b4) as usize as *mut u8 };
    if !callbacks.is_null() {
        unsafe {
            store32(
                (&raw mut g_ic).cast::<u8>(),
                0x134,
                (&raw const g_ic).cast::<u8>().add(0x130) as usize as u32,
            );
            store32((&raw mut g_ic).cast::<u8>(), 0x130, 0);
        }
        let init: unsafe extern "C" fn(u32) =
            unsafe { mem::transmute(load32(callbacks, 0) as usize) };
        unsafe {
            init(0);
        }
    }
    unsafe {
        hal_enable_sta_tsf();
        wifi_log(1, 1, 3, c"enable tsf".as_ptr().cast());
        ic_set_vif(
            0,
            0,
            argument,
            0,
            u32::from((no_11b >> 4) & 1),
            u32::from(ptr::read((&raw const g_ic).cast::<u8>().add(0x1d0))),
        );
        wifi_log(
            1,
            4,
            4,
            c"connect status %d -> %d".as_ptr().cast(),
            u32::from(ptr::read(station.add(0x140))),
            0u32,
        );
        ptr::write(station.add(0x140), 0);
        ptr::write(station.add(0x141), ptr::read(station.add(0x141)) | 2);
        wifi_event_post(2, ptr::null_mut(), 0);
    }
    0
}

#[cfg(port_name = "wifi_station_stop")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_station_stop() -> i32 {
    trace_entry!(wifi_station_stop);
    let station = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    if station.is_null() || unsafe { ptr::read(station.add(0x141)) } & 2 == 0 {
        return 0;
    }
    let no_11b = unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1d4)) };
    unsafe {
        ftm_initiator_cleanup();
        wifi_log(
            1,
            4,
            4,
            c"connect status %d -> %d".as_ptr().cast(),
            u32::from(ptr::read(station.add(0x140))),
            0u32,
        );
        ptr::write(station.add(0x140), 0);
        ptr::write(station.add(0x141), ptr::read(station.add(0x141)) & !2);
        wifi_disconnect_process(0);
    }
    if unsafe { ptr::read(&raw const s_disconnect_evt_pending) } != 0 {
        unsafe {
            wifi_event_post(5, (&raw mut s_pending_disconnect_evt).cast(), 41);
            ptr::write(&raw mut s_disconnect_evt_pending, 0);
        }
    }
    unsafe {
        ic_set_vif(
            0,
            1,
            ptr::null_mut(),
            0,
            u32::from((no_11b >> 4) & 1),
            u32::from(ptr::read((&raw const g_ic).cast::<u8>().add(0x1d0))),
        );
        hal_disable_sta_tsf();
        clear_bss_queue();
    }
    let callbacks = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x1b4) as usize as *mut u8 };
    if !callbacks.is_null() {
        let deinit: unsafe extern "C" fn() =
            unsafe { mem::transmute(load32(callbacks, 4) as usize) };
        unsafe {
            deinit();
        }
    }
    unsafe {
        wifi_event_post(3, ptr::null_mut(), 0);
    }
    0
}

#[cfg(port_name = "sta_auth_open")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_auth_open(
    node: *mut u8,
    _a: u32,
    _b: u32,
    _c: u32,
    sequence: u32,
    status: u32,
) {
    trace_entry!(sta_auth_open);
    if node.is_null() || unsafe { load32(node, 0) } == 0 {
        return;
    }
    if sequence != 2 {
        unsafe {
            wifi_log(1, 4, 4, c"invaild seq=%d".as_ptr().cast(), sequence);
            sta_new_state_external((&raw mut g_ic).cast::<u8>(), 0, 0xcab0);
        }
    } else if status == 13 {
        unsafe {
            ptr::write((&raw mut g_ic).cast::<u8>().add(0x1fc), 2);
            wifi_log(
                1,
                4,
                4,
                c"invaild status %d in auth response, retry auth request"
                    .as_ptr()
                    .cast(),
                status,
            );
            let interface = load32(node, 0) as usize as *mut u8;
            ieee80211_send_mgmt(load32(interface, 0xe4) as usize as *mut u8, 176, 1);
        }
    } else if status != 0 {
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"invaild status %d in auth response".as_ptr().cast(),
                status,
            );
            sta_new_state_external((&raw mut g_ic).cast::<u8>(), 0, status.wrapping_shl(8));
        }
    } else {
        unsafe {
            sta_new_state_external((&raw mut g_ic).cast::<u8>(), 3, 0);
        }
    }
}

#[cfg(port_name = "sta_auth_sae")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_auth_sae(
    node: *mut u8,
    frame: *mut u8,
    length: u32,
    sequence: u32,
    status: u32,
) {
    trace_entry!(sta_auth_sae);
    if node.is_null() {
        return;
    }
    let interface = unsafe { load32(node, 0) as usize as *mut u8 };
    if interface.is_null() || unsafe { wpa3_enabled_external() } == 0 {
        return;
    }
    let valid_status = status == 0 || status == 76 || status.wrapping_sub(126) as u16 <= 1;
    let valid_auth = unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1fc)) } & 253 == 4;
    if valid_status && valid_auth {
        let callbacks = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x1b4) as usize as *mut u8 };
        let parse: unsafe extern "C" fn(*mut u8, u32, u32, u32) -> u32 =
            unsafe { mem::transmute(load32(callbacks, 76) as usize) };
        let result = unsafe { parse(frame, length, sequence, status) };
        if result == 0x301b {
            return;
        }
        if result == 0 {
            unsafe {
                ptr::write((&raw mut g_ic).cast::<u8>().add(0x207), sequence as u8);
            }
        } else if result != 77 {
            unsafe {
                sae_failure(interface);
            }
            return;
        }
        if sequence == 1 {
            let argument = if status == 76 || result == 77 {
                result.wrapping_shl(16) | 1
            } else {
                2
            };
            unsafe {
                ieee80211_send_mgmt(node, 176, argument);
            }
            if result != 0 {
                unsafe {
                    sae_failure(interface);
                }
                return;
            }
            unsafe {
                pm_on_coex_schm_status_config(2);
            }
            let status_get: unsafe extern "C" fn() -> u32 =
                unsafe { mem::transmute(osi_pointer(0x190)) };
            if unsafe { status_get() } != 0 {
                unsafe {
                    pm_on_coex_schm_process_restart();
                }
            }
            if status != 76 {
                let timer = unsafe { interface.add(4) };
                let one: unsafe extern "C" fn(*mut c_void) =
                    unsafe { mem::transmute(osi_pointer(0xe4)) };
                let done: unsafe extern "C" fn(*mut c_void) =
                    unsafe { mem::transmute(osi_pointer(0xe8)) };
                let set: unsafe extern "C" fn(*mut c_void, *const (), *mut c_void) =
                    unsafe { mem::transmute(osi_pointer(0xec)) };
                let arm: unsafe extern "C" fn(*mut c_void, u32, u32) =
                    unsafe { mem::transmute(osi_pointer(0xe0)) };
                unsafe {
                    one(timer.cast());
                    done(timer.cast());
                    set(timer.cast(), cnx_auth_timeout as *const (), ptr::null_mut());
                    arm(timer.cast(), 2000, 0);
                }
            }
        } else if sequence == 2 {
            unsafe {
                sta_new_state_external((&raw mut g_ic).cast::<u8>(), 3, 0);
                ptr::write((&raw mut g_ic).cast::<u8>().add(0x207), 0);
            }
        }
        return;
    }
    unsafe {
        sae_failure(interface);
    }
}

#[cfg(port_name = "sta_auth_sae")]
unsafe fn sae_failure(interface: *mut u8) {
    if unsafe { load32(interface, 0x98) } == 2 {
        unsafe {
            sta_new_state_external((&raw mut g_ic).cast::<u8>(), 0, 1536);
        }
    }
}

#[cfg(port_name = "sta_bip_check")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_bip_check(receive: *mut u8) -> i32 {
    trace_entry!(sta_bip_check);
    let descriptor = unsafe { load32(receive, 4) as usize as *mut u8 };
    let frame = unsafe { load32(descriptor, 4) as usize as *mut u8 };
    match unsafe { ptr::read(frame) } & 0xf0 {
        0xa0 | 0xc0 => (),
        0xd0 => {
            if unsafe { ieee80211_is_action_category_robust(i32::from(ptr::read(frame.add(24)))) }
                == 0
            {
                return 0;
            }
        }
        _ => return 0,
    }
    if unsafe { ieee80211w_get_active_igtk_key_id(0) } == 0xffff {
        return 0;
    }
    match unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x206)) } {
        13 | 14 => unsafe { ieee80211_crypto_gmac_decrypt(0, receive.cast()) },
        9 => unsafe { ieee80211_crypto_aes_128_cmac_decrypt(0, receive.cast()) },
        _ => 0,
    }
}

#[cfg(port_name = "sta_eapol_txdone_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_eapol_txdone_cb(transmit: *mut u8) {
    trace_entry!(sta_eapol_txdone_cb);
    let station = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    let descriptor = unsafe { load32(transmit, 4) as usize as *mut u8 };
    let frame = unsafe { load32(descriptor, 4) as usize as *mut u8 };
    if unsafe { ptr::read(frame) } & 0x0c != 8 {
        return;
    }
    let info = unsafe { load32(transmit, 44) as usize as *mut u8 };
    if unsafe { load32(info, 16) } & 0x0008_0000 != 0
        || station.is_null()
        || unsafe { load32(station, 152) } != 5
    {
        return;
    }
    let mut crypto_length = 0u32;
    if unsafe { ptr::read(frame.add(1)) } & 0x40 != 0 {
        let key = unsafe { ieee80211_get_key(4) };
        if !key.is_null() {
            let material = unsafe { load32(key, 160) as usize as *mut u8 };
            crypto_length = u32::from(unsafe { ptr::read(material.add(4)) });
        }
    }
    let fc1 = unsafe { ptr::read(frame.add(1)) };
    let mut header = if fc1 & 3 == 3 { 30u32 } else { 24u32 };
    if unsafe { ptr::read(frame) } & 0x8c == 0x88 {
        header += 2;
    }
    if fc1 & 0x80 != 0 {
        header += 4;
    }
    let mut length = u32::from(unsafe { load16(transmit, 22) });
    length = length
        .wrapping_sub(if unsafe { load32(info, 0) } & 0x0040_0000 != 0 {
            8
        } else {
            12
        })
        .wrapping_sub(crypto_length);
    let raw = unsafe { ptr::read(&raw const s_eapol_txdone_cb) };
    if !raw.is_null() {
        let callback: unsafe extern "C" fn(*mut u8, u32, u32) = unsafe { mem::transmute(raw) };
        unsafe {
            callback(
                frame.add((header + crypto_length + 8) as usize),
                length,
                u32::from(ptr::read(info.add(19)) != 1),
            );
        }
    }
}

#[cfg(port_name = "sta_update_power_off_reset_flag")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_update_power_off_reset_flag(reason: u32) -> i32 {
    trace_entry!(sta_update_power_off_reset_flag);
    let nvs = unsafe { wifi_nvs_get() };
    let mut flag = match reason {
        0 => 0u8,
        2 | 3 | 5 => 1u8,
        _ => return 0,
    };
    if unsafe { wifi_nvs_compare_cfg_diff(61, (&raw mut flag).cast()) } == 0 {
        return 0;
    }
    unsafe {
        ptr::write_volatile(nvs.add(0x49d), flag);
    }
    let result = unsafe {
        wifi_nvs_set(
            61,
            u32::from(flag),
            u32::from(ptr::read((&raw const g_ic).cast::<u8>().add(0x215)) == 0),
        )
    };
    if result != 0 {
        result
    } else {
        unsafe { wifi_nvs_commit() }
    }
}

#[cfg(port_name = "sta_rx_csa")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_rx_csa(node: *mut u8, csa: *const u8) -> i32 {
    trace_entry!(sta_rx_csa);
    let mut requested = unsafe { ptr::read(csa.add(3)) };
    let station = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    let access_point = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x14) as usize as *mut u8 };
    let current = unsafe { ptr::read(station.add(0x142)) };
    if requested.wrapping_sub(1) > 13 {
        unsafe {
            wifi_log(
                1,
                0x8000,
                2,
                c"sta rx wrong csa channel=%d".as_ptr().cast(),
                u32::from(requested),
            );
        }
        return -1;
    }
    if unsafe { chm_get_band_from_chan(current) }
        != unsafe { chm_get_band_from_chan(ptr::read(csa.add(3))) }
    {
        return -1;
    }
    let mesh = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x74) };
    if mesh == 0 && unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1e7)) } == 1 {
        return -1;
    }
    requested = unsafe { ptr::read(csa.add(3)) };
    let source = if node.is_null() {
        c"from user"
    } else {
        c"from beacon"
    };
    let count = unsafe { ptr::read(csa.add(4)) };
    if requested == current {
        if mesh != 0 {
            unsafe {
                wifi_log(
                    1,
                    0x8000,
                    3,
                    c"<%s>sta rx csa, unchanged, newchan=%d, old=%d, csa_count:%d"
                        .as_ptr()
                        .cast(),
                    source.as_ptr(),
                    u32::from(requested),
                    u32::from(current),
                    u32::from(count),
                );
            }
        }
        return -1;
    }
    if mesh != 0 && !access_point.is_null() {
        let ap_channel = unsafe { ptr::read(access_point.add(0x142)) };
        if requested == ap_channel {
            unsafe {
                wifi_log(
                    1,
                    0x8000,
                    3,
                    c"<%s>sta rx csa, unchanged, newchan=%d, old=%d, csa_count:%d"
                        .as_ptr()
                        .cast(),
                    source.as_ptr(),
                    u32::from(requested),
                    u32::from(ap_channel),
                    u32::from(count),
                );
            }
            return -1;
        }
    }
    unsafe {
        wifi_log(
            1,
            0x8000,
            3,
            c"sta rx csa, newchan=%d, old=%d".as_ptr().cast(),
            u32::from(requested),
            u32::from(current),
        );
        ptr::write((&raw mut g_ic).cast::<u8>().add(0x1e7), 1);
        ptr::write((&raw mut g_ic).cast::<u8>().add(0x1e8), count);
        ptr::write((&raw mut g_ic).cast::<u8>().add(0x1e5), 0);
        ptr::write((&raw mut g_ic).cast::<u8>().add(0x1e4), requested);
    }
    let nvs = unsafe { ptr::read(&raw const g_wifi_nvs) };
    let mode = unsafe { ptr::read(nvs) };
    if mode == 3 && unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1e6)) } != 0 {
        let minimum = unsafe { ptr::read(nvs.add(0x53a)) };
        if count < minimum {
            unsafe {
                ptr::write((&raw mut g_ic).cast::<u8>().add(0x1e8), minimum);
            }
        }
    }
    let mut timer_count = unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1e8)) };
    if mode == 3 {
        timer_count = timer_count.wrapping_add(1);
    }
    let timer = (&raw mut sta_csa_timer).cast::<c_void>();
    let one: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(osi_pointer(0xe4)) };
    let done: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(osi_pointer(0xe8)) };
    let set: unsafe extern "C" fn(*mut c_void, *const (), *mut c_void) =
        unsafe { mem::transmute(osi_pointer(0xec)) };
    unsafe {
        one(timer);
        done(timer);
        set(timer, cnx_csa_fn as *const (), ptr::null_mut());
    }
    let interval = if mesh != 0 {
        let reference = if access_point.is_null() {
            current
        } else {
            unsafe { ptr::read(access_point.add(0x142)) }
        };
        unsafe {
            wifi_log(
                1,
                0x8000,
                3,
                c"<%s>sta rx csa, newchan=%d, old=%d, csa_count:%d"
                    .as_ptr()
                    .cast(),
                source.as_ptr(),
                u32::from(requested),
                u32::from(reference),
                u32::from(count),
            );
        }
        let mut event_channel = unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1e4)) };
        unsafe {
            wifi_mesh_event_post(66, (&raw mut event_channel).cast(), 1);
        }
        u32::from(unsafe { load16(nvs, 0x3f8) })
    } else {
        let bss = unsafe { load32(station, 0xe4) as usize as *mut u8 };
        u32::from(unsafe { load16(bss, 0x28) })
    };
    let arm: unsafe extern "C" fn(*mut c_void, u32, u32) =
        unsafe { mem::transmute(osi_pointer(0xe0)) };
    unsafe {
        arm(timer, interval.wrapping_mul(u32::from(timer_count)), 0);
        wifi_log(
            1,
            4,
            4,
            c"rx csa newchan=%d, old_chan=%d, start csa timer=%d"
                .as_ptr()
                .cast(),
            u32::from(ptr::read(csa.add(3))),
            u32::from(current),
            u32::from(timer_count),
        );
    }
    0
}
