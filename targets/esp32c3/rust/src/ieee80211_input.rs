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
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static mut g_osi_funcs_p: *mut u8;
    fn wifi_log(level0: u32, module: u32, level: u32, format: *const u8, ...);
    #[link_name = "ieee80211_rsn_cipher_priority"]
    fn cipher_priority_external(cipher: u32) -> u32;
    #[link_name = "wpa_cipher"]
    fn wpa_cipher_external(selector: *const u8, key_length: *mut u8) -> u32;
}

#[inline(always)]
unsafe fn read8(base: *const u8, offset: usize) -> u8 {
    // SAFETY: callers provide a retail object containing the requested byte.
    unsafe { ptr::read(base.add(offset)) }
}

#[inline(always)]
unsafe fn read16(base: *const u8, offset: usize) -> u16 {
    // SAFETY: retail packet fields may be unaligned.
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn read32(base: *const u8, offset: usize) -> u32 {
    // SAFETY: retail packet fields may be unaligned.
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[cfg(port_name = "wpa_cipher")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wpa_cipher(selector: *const u8, key_length: *mut u8) -> u32 {
    trace_entry!(wpa_cipher);
    let value = unsafe { read32(selector, 0) };
    match value {
        0x00f2_5000 => 0,
        0x01f2_5000 => {
            unsafe { ptr::write(key_length, 5) };
            6
        }
        0x02f2_5000 => 1,
        0x04f2_5000 => 3,
        0x05f2_5000 => {
            unsafe { ptr::write(key_length, 13) };
            6
        }
        _ => 32,
    }
}

#[cfg(port_name = "ieee80211_deliver_data")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_deliver_data() {
    trace_entry!(ieee80211_deliver_data);
}

#[cfg(port_name = "ieee80211_is_11b_rate")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_is_11b_rate(rate: u8) -> i32 {
    trace_entry!(ieee80211_is_11b_rate);
    i32::from(rate >> 7)
}

#[cfg(port_name = "ieee80211_alloc_challenge")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_alloc_challenge(vap: *mut u8) -> i32 {
    trace_entry!(ieee80211_alloc_challenge);
    // SAFETY: +0xb0 is the pinned challenge pointer and OSI +0x168 is _wifi_malloc.
    unsafe {
        let slot = vap.add(0xb0).cast::<u32>();
        if ptr::read_unaligned(slot) == 0 {
            let osi = ptr::read(&raw const g_osi_funcs_p);
            let raw = ptr::read_unaligned(osi.add(0x168).cast::<u32>());
            let malloc: unsafe extern "C" fn(usize) -> *mut u8 = core::mem::transmute(raw);
            let allocation = malloc(128);
            ptr::write_unaligned(slot, allocation as usize as u32);
            if allocation.is_null() {
                wifi_log(1, 4, 1, c"alloc challenge: out of memory!".as_ptr().cast());
            }
        }
        i32::from(ptr::read_unaligned(slot) != 0)
    }
}

#[cfg(port_name = "ieee80211_parse_wpa")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_parse_wpa(profile: *mut u8) -> i32 {
    trace_entry!(ieee80211_parse_wpa);
    // SAFETY: profile and g_ic follow the pinned scan/input layouts.
    unsafe {
        let ie = read32(profile, 0x34) as *const u8;
        if ie.is_null() || read16(ie, 6) != 1 {
            return 0;
        }
        let mut remaining = i32::from(read8(ie, 1)).wrapping_sub(12);
        let ic = (&raw const g_ic).cast::<u8>();
        ptr::write(ic.add(0x1fc).cast_mut(), 3);
        let mut auxiliary = 0u8;
        ptr::write(
            ic.add(0x200).cast_mut(),
            wpa_cipher_external(ie.add(8), &raw mut auxiliary) as u8,
        );
        let mut count = u32::from(read16(ie, 12));
        let mut suite = ie.add(14);
        loop {
            if remaining <= 0 {
                return 0;
            }
            if count == 0 {
                break;
            }
            let cipher = wpa_cipher_external(suite, &raw mut auxiliary);
            if read8(ic, 0x1fe) <= 1 {
                ptr::write(ic.add(0x1fe).cast_mut(), cipher as u8);
            }
            suite = suite.add(4);
            remaining = remaining.wrapping_sub(4);
            count = count.wrapping_sub(1);
        }
        count = u32::from(read16(suite, 0));
        suite = suite.add(2);
        remaining = remaining.wrapping_sub(2);
        while remaining > 0 && count != 0 {
            match read32(suite, 0) {
                0x01f2_5000 => ptr::write(ic.add(0x1fd).cast_mut(), 4),
                0x02f2_5000 => ptr::write(ic.add(0x1fd).cast_mut(), 3),
                _ => {}
            }
            suite = suite.add(4);
            remaining = remaining.wrapping_sub(4);
            count = count.wrapping_sub(1);
        }
        if read32(ic, 0x1b8) == 0 {
            ptr::write(profile.add(0x7c), 2);
        } else {
            let mode = read8(ic, 0x1fd);
            if mode != 4 && mode != 10 && mode != 13 {
                wifi_log(
                    1,
                    8,
                    4,
                    c"wpa: AKM mismatch: AP is not Enterprise".as_ptr().cast(),
                );
                ptr::write(profile.add(0x88), 1);
                return 0;
            }
            ptr::write(profile.add(0x7c), 16);
            ptr::write(ic.add(0x1fc).cast_mut(), 5);
        }
        i32::from(remaining >= 0)
    }
}

#[cfg(port_name = "ieee80211_parse_wapi")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_parse_wapi(profile: *mut u8) -> i32 {
    trace_entry!(ieee80211_parse_wapi);
    // SAFETY: profile, callbacks, and g_ic use the pinned retail ILP32 layouts.
    unsafe {
        let ie = read32(profile, 0x38) as *mut u8;
        if ie.is_null() {
            return 0;
        }
        let mut length = read8(ie, 1);
        if length <= 19 {
            return 0;
        }
        let ic = (&raw const g_ic).cast::<u8>();
        let operations = read32(ic, 0x274) as *const u8;
        let parse_word = if operations.is_null() {
            0
        } else {
            read32(operations, 4)
        };
        if parse_word == 0 {
            wifi_log(
                1,
                128,
                2,
                c"wapi parse: WTF no func pointer defined!".as_ptr().cast(),
            );
            return 0;
        }
        // Retail passes the parser the element length truncated to a byte (`zext.b`), but the
        // notify callback the untruncated sum: 256 or 257 for a 254- or 255-byte element.
        let full_length = u32::from(length).wrapping_add(2);
        length = length.wrapping_add(2);
        let mut parsed = [0u32; 7];
        let parse: unsafe extern "C" fn(*mut u8, u8, *mut u32) -> i32 =
            core::mem::transmute(parse_word);
        if parse(ie, length, parsed.as_mut_ptr()) != 0 {
            return 0;
        }
        let operations = read32(ic, 0x274) as *const u8;
        if !operations.is_null() {
            let notify_word = read32(operations, 12);
            if notify_word != 0 {
                let notify: unsafe extern "C" fn(*mut u8, u32) = core::mem::transmute(notify_word);
                notify(read32(profile, 0x38) as *mut u8, full_length);
            }
        }
        ptr::write(ic.add(0x200).cast_mut(), 10);
        ptr::write(ic.add(0x1fe).cast_mut(), 10);
        ptr::write(ic.add(0x1fc).cast_mut(), 7);
        if parsed[3] == 0x1000 {
            ptr::write(ic.add(0x1fd).cast_mut(), 11);
            ptr::write(profile.add(0x7c), 8);
        }
        1
    }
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
    let current_cipher = u32::from(unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1fe)) });
    // SAFETY: the sibling port/export has the fixed one-word ABI.
    let current = unsafe { cipher_priority_external(current_cipher) };
    // SAFETY: the sibling port/export has the fixed one-word ABI.
    let candidate = unsafe { cipher_priority_external(cipher) };
    i32::from((candidate ^ 0x8000_0000) < (current ^ 0x8000_0000))
}
