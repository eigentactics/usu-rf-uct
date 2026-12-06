// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Small protocol helpers with a checked safe core.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::ptr;

#[inline(always)]
fn tid_offset(frame_control0: u8, frame_control1: u8) -> Result<usize, u8> {
    if frame_control0 & 0x0c == 0 {
        Err(17)
    } else if frame_control0 & 0x8c != 0x88 {
        Err(16)
    } else if frame_control1 & 3 == 3 {
        Ok(30)
    } else {
        Ok(24)
    }
}

#[cfg(port_name = "ieee80211_gettid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_gettid(frame: *const u8) -> u8 {
    trace_entry!(ieee80211_gettid);
    // SAFETY: the frame ABI guarantees the two-byte frame control field is readable.
    let fc0 = unsafe { ptr::read(frame) };
    // SAFETY: the frame ABI guarantees the two-byte frame control field is readable.
    let fc1 = unsafe { ptr::read(frame.add(1)) };
    match tid_offset(fc0, fc1) {
        Err(value) => value,
        Ok(offset) => {
            // SAFETY: a QoS frame in the defined ABI domain contains the selected QoS field.
            unsafe { ptr::read(frame.add(offset)) & 0x0f }
        }
    }
}

#[cfg(port_name = "ieee80211_wme_initparams")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_wme_initparams() {
    trace_entry!(ieee80211_wme_initparams);
}
