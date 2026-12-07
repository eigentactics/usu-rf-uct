// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! RFID LOCP callback registration and receive dispatch.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, mem, ptr};

unsafe extern "C" {
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static mut g_wifi_nvs: *mut u8;
}

#[cfg(port_name = "ieee80211_rfid_locp_recv_open")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_rfid_locp_recv_open() -> i32 {
    trace_entry!(ieee80211_rfid_locp_recv_open);
    // SAFETY: byte zero is the pinned interface mode field.
    let nvs = unsafe { ptr::read(&raw const g_wifi_nvs) };
    let mode = unsafe { ptr::read(nvs) };
    if mode == 0 || mode == 1 || mode == 4 {
        -1
    } else {
        0
    }
}

#[cfg(port_name = "ieee80211_rfid_locp_recv_close")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_rfid_locp_recv_close() {
    trace_entry!(ieee80211_rfid_locp_recv_close);
}

#[cfg(port_name = "ieee80211_rfid_locp_recv")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_rfid_locp_recv(frame: *const u8, length: u32, rssi: i32) {
    trace_entry!(ieee80211_rfid_locp_recv);
    // SAFETY: receive supplies a complete 802.11 header and g_ic uses the pinned layout.
    unsafe {
        if ptr::read(frame.add(4)) & 1 == 0 {
            return;
        }
        let callback = ptr::read_unaligned((&raw const g_ic).cast::<u8>().add(0x1c4).cast::<u32>());
        if callback != 0 {
            let function: unsafe extern "C" fn(*const u8, u32, i32) = mem::transmute(callback);
            function(frame, length, rssi);
        }
    }
}

#[cfg(port_name = "register_ieee80211_rfid_locp_recv_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn register_ieee80211_rfid_locp_recv_cb(callback: *mut c_void) -> i32 {
    trace_entry!(register_ieee80211_rfid_locp_recv_cb);
    if callback.is_null() {
        return -1;
    }
    // SAFETY: +0x1c4 is the pinned LOCP callback word.
    unsafe {
        ptr::write_unaligned(
            (&raw mut g_ic).cast::<u8>().add(0x1c4).cast::<u32>(),
            callback as usize as u32,
        )
    };
    0
}

#[cfg(port_name = "unregister_ieee80211_rfid_locp_recv_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn unregister_ieee80211_rfid_locp_recv_cb() {
    trace_entry!(unregister_ieee80211_rfid_locp_recv_cb);
    // SAFETY: +0x1c4 is the pinned LOCP callback word.
    unsafe { ptr::write_unaligned((&raw mut g_ic).cast::<u8>().add(0x1c4).cast::<u32>(), 0) };
}
