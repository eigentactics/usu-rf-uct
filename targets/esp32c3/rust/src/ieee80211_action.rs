// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Action-frame fallback handlers and unregister ABI shims.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::ffi::{c_int, c_void};

unsafe extern "C" {
    #[link_name = "ieee80211_send_action_register"]
    fn send_register(category: c_int, action: c_int, callback: *const ()) -> c_int;
    #[link_name = "ieee80211_recv_action_register"]
    fn recv_register(category: c_int, action: c_int, callback: *const ()) -> c_int;
    #[link_name = "send_inval"]
    fn send_inval_external(
        buffer: *mut u8,
        category: c_int,
        action: c_int,
        argument: *mut c_void,
    ) -> c_int;
    #[link_name = "recv_inval"]
    fn recv_inval_external(
        argument: *mut u8,
        first: *const u8,
        body: *const u8,
        last: *const u8,
    ) -> c_int;
}

#[cfg(port_name = "send_inval")]
#[unsafe(no_mangle)]
pub extern "C" fn send_inval(
    _buffer: *mut u8,
    _category: c_int,
    _action: c_int,
    _argument: *mut c_void,
) -> c_int {
    trace_entry!(send_inval);
    -1
}

#[cfg(port_name = "recv_inval")]
#[unsafe(no_mangle)]
pub extern "C" fn recv_inval(
    _argument: *mut u8,
    _first: *const u8,
    _body: *const u8,
    _last: *const u8,
) -> c_int {
    trace_entry!(recv_inval);
    -1
}

#[cfg(port_name = "ieee80211_send_action_unregister")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_send_action_unregister(category: c_int, action: c_int) -> c_int {
    trace_entry!(ieee80211_send_action_unregister);
    // SAFETY: the callback has the exact action-send ABI expected by the registration table.
    unsafe { send_register(category, action, send_inval_external as *const ()) }
}

#[cfg(port_name = "ieee80211_recv_action_unregister")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_recv_action_unregister(category: c_int, action: c_int) -> c_int {
    trace_entry!(ieee80211_recv_action_unregister);
    // SAFETY: the callback has the exact action-receive ABI expected by the registration table.
    unsafe { recv_register(category, action, recv_inval_external as *const ()) }
}
