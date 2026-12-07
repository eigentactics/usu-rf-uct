// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! net80211 timer dispatch and the small member-local timeout adapters.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, mem, ptr};

unsafe extern "C" {
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static g_timer_info: u8;
    static mut g_osi_funcs_p: *mut u8;

    fn wifi_log(first: u32, module: u32, level: u32, format: *const u8, ...);
    fn ieee80211_ampdu_age_all(argument: *mut c_void);
    fn chm_end_op_timeout_process(argument: *mut c_void);
    fn cnx_csa_fn_process(message: *mut u8);
    fn ap_try_sa_query_process(argument: *mut c_void);
    fn ap_sa_query_timeout_process(argument: *mut c_void);
    fn scan_enter_oper_channel_process(argument: *mut c_void);
    fn hostap_handle_timer_process(argument: *mut c_void);
    fn ieee80211_hostap_send_beacon_process(argument: u32);

    #[link_name = "ieee80211_send_beacon"]
    fn send_beacon_external(message: *mut u8) -> i32;
    #[link_name = "ieee80211_hostap_handle"]
    fn hostap_handle_external(message: *mut u8) -> i32;
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_unaligned(base.add(offset).cast::<u32>()) }
}

#[inline(always)]
unsafe fn interface(offset: usize) -> *mut u8 {
    unsafe { load32((&raw const g_ic).cast::<u8>(), offset) as usize as *mut u8 }
}

#[inline(always)]
unsafe fn message_argument(message: *const u8) -> *mut c_void {
    unsafe { load32(message, 4) as usize as *mut c_void }
}

#[cfg(port_name = "ieee80211_ampdu_age_handle")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ampdu_age_handle(message: *const u8) -> i32 {
    trace_entry!(ieee80211_ampdu_age_handle);
    unsafe { ieee80211_ampdu_age_all(message_argument(message)) };
    1
}

#[cfg(port_name = "ieee80211_chm_dwell")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_chm_dwell(message: *const u8) -> i32 {
    trace_entry!(ieee80211_chm_dwell);
    unsafe { chm_end_op_timeout_process(message_argument(message)) };
    1
}

#[cfg(port_name = "ieee80211_csa")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_csa(message: *mut u8) -> i32 {
    trace_entry!(ieee80211_csa);
    if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(487)) } == 0 {
        return 0;
    }
    unsafe { cnx_csa_fn_process(message) };
    1
}

unsafe fn ap_adapter(
    message: *mut u8,
    callback: unsafe extern "C" fn(*mut c_void),
    function_name: *const u8,
) -> i32 {
    if unsafe { interface(20) }.is_null() {
        unsafe {
            wifi_log(
                1,
                0x10000,
                3,
                c"%s mode switch cause ap destroyed".as_ptr(),
                function_name,
            )
        };
        return 0;
    }
    unsafe { callback(message_argument(message)) };
    1
}

#[cfg(port_name = "ieee80211_ap_try_sa_query")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ap_try_sa_query(message: *mut u8) -> i32 {
    trace_entry!(ieee80211_ap_try_sa_query);
    unsafe {
        ap_adapter(
            message,
            ap_try_sa_query_process,
            c"ieee80211_ap_try_sa_query".as_ptr(),
        )
    }
}

#[cfg(port_name = "ieee80211_ap_sa_query_timeout")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ap_sa_query_timeout(message: *mut u8) -> i32 {
    trace_entry!(ieee80211_ap_sa_query_timeout);
    unsafe {
        ap_adapter(
            message,
            ap_sa_query_timeout_process,
            c"ieee80211_ap_sa_query_timeout".as_ptr(),
        )
    }
}

#[cfg(port_name = "ieee80211_hostap_handle")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_hostap_handle(message: *mut u8) -> i32 {
    trace_entry!(ieee80211_hostap_handle);
    unsafe {
        ap_adapter(
            message,
            hostap_handle_timer_process,
            c"ieee80211_hostap_handle".as_ptr(),
        )
    }
}

#[cfg(port_name = "ieee80211_scan_enter_op_chan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_scan_enter_op_chan(message: *mut u8) -> i32 {
    trace_entry!(ieee80211_scan_enter_op_chan);
    if unsafe { interface(16) }.is_null() {
        unsafe {
            wifi_log(
                1,
                0x10000,
                3,
                c"%s mode switch cause sta destroyed".as_ptr(),
                c"ieee80211_scan_enter_op_chan".as_ptr(),
            )
        };
        return 0;
    }
    unsafe { scan_enter_oper_channel_process(message_argument(message)) };
    1
}

#[cfg(port_name = "ieee80211_send_beacon")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_send_beacon(_message: *mut u8) -> i32 {
    trace_entry!(ieee80211_send_beacon);
    if unsafe { interface(20) }.is_null() {
        unsafe {
            wifi_log(
                1,
                0x10000,
                3,
                c"%s mode switch cause ap destroyed".as_ptr(),
                c"ieee80211_send_beacon".as_ptr(),
            )
        };
        return 0;
    }
    unsafe { ieee80211_hostap_send_beacon_process(0) };
    1
}

#[cfg(port_name = "ieee80211_register_hostap_timer")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_register_hostap_timer() {
    trace_entry!(ieee80211_register_hostap_timer);
    for index in 0usize..28 {
        let entry = unsafe { (&raw const g_timer_info).add(index.wrapping_mul(8)) };
        let id = unsafe { ptr::read(entry) };
        let handler = match id {
            9 => send_beacon_external as *const (),
            12 => hostap_handle_external as *const (),
            _ => continue,
        };
        unsafe {
            ptr::write_unaligned(
                entry.add(4).cast_mut().cast::<u32>(),
                handler as usize as u32,
            )
        };
    }
}

#[cfg(port_name = "ieee80211_timer_do_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_timer_do_process(message: *mut u8) -> i32 {
    trace_entry!(ieee80211_timer_do_process);
    if message.is_null() {
        unsafe { wifi_log(1, 0x10000, 2, c"timer e\n".as_ptr()) };
        return 0;
    }

    let id = unsafe { ptr::read(message) };
    let mut index = usize::from(id);
    if index >= 28
        || unsafe { ptr::read((&raw const g_timer_info).add(index.wrapping_mul(8))) } != id
    {
        index = 0;
        while index < 28 {
            if unsafe { ptr::read((&raw const g_timer_info).add(index.wrapping_mul(8))) } == id {
                break;
            }
            index = index.wrapping_add(1);
        }
    }

    let found = index < 28;
    if found {
        let raw = unsafe { load32((&raw const g_timer_info).add(index.wrapping_mul(8)), 4) };
        if raw != 0 {
            let handler: unsafe extern "C" fn(*mut u8) -> i32 =
                unsafe { mem::transmute(raw as usize) };
            let _ = unsafe { handler(message) };
        }
    } else {
        unsafe { wifi_log(1, 0x10000, 2, c"no timer handle\n".as_ptr()) };
    }

    let osi = unsafe { ptr::read(&raw const g_osi_funcs_p) };
    let raw_free = unsafe { load32(osi, 176) };
    let free: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(raw_free as usize) };
    unsafe { free(message.cast()) };
    i32::from(found)
}
