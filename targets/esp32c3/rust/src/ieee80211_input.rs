// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Small receive-path security selectors, kept free of panicking indexing.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::ptr;

unsafe extern "C" {
    static g_ic: u8;
    #[link_name = "ieee80211_rsn_cipher_priority"]
    fn cipher_priority_external(cipher: u32) -> u32;
}

#[cfg(port_name = "is_rsne_override_oui")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn is_rsne_override_oui(information_element: *const u8) -> i32 {
    trace_entry!(is_rsne_override_oui);
    // SAFETY: the receive parser supplies the complete IE selected by its length byte.
    unsafe {
        if ptr::read(information_element.add(1)) <= 3 {
            return 0;
        }
        let selector = u32::from(ptr::read(information_element.add(2)))
            | (u32::from(ptr::read(information_element.add(3))) << 8)
            | (u32::from(ptr::read(information_element.add(4))) << 16)
            | (u32::from(ptr::read(information_element.add(5))) << 24);
        i32::from(selector == 0x299a_6f50)
    }
}

#[cfg(port_name = "ieee80211_rsn_cipher_priority")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_rsn_cipher_priority(cipher: u32) -> u32 {
    trace_entry!(ieee80211_rsn_cipher_priority);
    const PRIORITY: [u32; 6] = [12, 3, 11, 1, 0, 32];
    let mut index = 0u32;
    for entry in PRIORITY {
        if entry == cipher {
            return index;
        }
        index = index.wrapping_add(1);
    }
    6
}

#[cfg(port_name = "ieee80211_better_rsn_pairwise_cipher")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_better_rsn_pairwise_cipher(cipher: u32) -> i32 {
    trace_entry!(ieee80211_better_rsn_pairwise_cipher);
    // SAFETY: offset 0x1fe is the pinned byte-sized pairwise-cipher field in g_ic.sta_security.
    let current_cipher = u32::from(unsafe { ptr::read((&raw const g_ic).add(0x1fe)) });
    // SAFETY: the sibling port/export has the fixed one-word ABI.
    let current = unsafe { cipher_priority_external(current_cipher) };
    // SAFETY: the sibling port/export has the fixed one-word ABI.
    let candidate = unsafe { cipher_priority_external(cipher) };
    i32::from((candidate ^ 0x8000_0000) < (current ^ 0x8000_0000))
}
