// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Vendor-IE construction with all raw memory access confined to the ABI edge.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, ptr};

unsafe extern "C" {
    static g_espnow_user_oui: u8;
    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
}

#[inline(always)]
unsafe fn put(destination: *mut u8, offset: usize, value: u8) {
    // SAFETY: each exported ABI function documents the exact writable output extent.
    unsafe { ptr::write(destination.add(offset), value) };
}

#[inline(always)]
unsafe fn copy_bytes(destination: *mut u8, source: *const u8, count: usize) {
    // SAFETY: the retail ABI requires valid non-overlapping buffers for `count` bytes.
    unsafe { memcpy(destination.cast(), source.cast(), count) };
}

#[inline(always)]
unsafe fn copy_oui(destination: *mut u8) {
    // SAFETY: the caller supplies at least three writable bytes and the global OUI has length 3.
    unsafe { copy_bytes(destination, (&raw const g_espnow_user_oui).cast(), 3) };
}

#[inline(always)]
fn packed_subtype(low: u8, high: u8) -> u8 {
    high.wrapping_shl(4) | (low & 0x0f)
}

#[inline(always)]
fn fragment_size(remaining: u16) -> u16 {
    remaining.min(250)
}

#[cfg(port_name = "ieee80211_add_ie_vendor_esp_head")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_ie_vendor_esp_head(
    dst: *mut u8,
    kind: u8,
    subtype: u8,
    length: u8,
) -> *mut u8 {
    trace_entry!(ieee80211_add_ie_vendor_esp_head);
    // SAFETY: the retail ABI requires a writable seven-byte destination.
    unsafe {
        put(dst, 0, 0xdd);
        put(dst, 1, length);
        copy_oui(dst.add(2));
        put(dst, 5, kind);
        put(dst, 6, subtype);
        dst.add(7)
    }
}

#[cfg(port_name = "ieee80211_add_ie_vendor_esp_now_head")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_ie_vendor_esp_now_head(
    dst: *mut u8,
    kind: u8,
    low: u8,
    high: u8,
    length: u8,
) -> *mut u8 {
    trace_entry!(ieee80211_add_ie_vendor_esp_now_head);
    let subtype = packed_subtype(low, high);
    // SAFETY: the retail ABI requires a writable seven-byte destination.
    unsafe {
        put(dst, 0, 0xdd);
        put(dst, 1, length);
        copy_oui(dst.add(2));
        put(dst, 5, kind);
        put(dst, 6, subtype);
        dst.add(7)
    }
}

#[cfg(port_name = "ieee80211_add_ie_vendor_esp_mesh_group")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_ie_vendor_esp_mesh_group(
    dst: *mut u8,
    group: u8,
    group_id: *const u8,
) -> *mut u8 {
    trace_entry!(ieee80211_add_ie_vendor_esp_mesh_group);
    // SAFETY: the retail ABI requires 14 writable destination bytes and a six-byte group ID.
    unsafe {
        put(dst, 0, 0xdd);
        put(dst, 1, 12);
        copy_oui(dst.add(2));
        put(dst, 5, 2);
        put(dst, 7, group);
        put(dst, 6, 1);
        copy_bytes(dst.add(8), group_id, 6);
        dst.add(14)
    }
}

#[cfg(port_name = "ieee80211_add_ie_vendor_esp_simple_pair")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_ie_vendor_esp_simple_pair(
    dst: *mut u8,
    field0: u8,
    field1: u8,
    field2: u8,
    field3: u8,
    payload: *const u8,
    payload_len: u8,
) -> *mut u8 {
    trace_entry!(ieee80211_add_ie_vendor_esp_simple_pair);
    let total = usize::from(payload_len).wrapping_add(11);
    // SAFETY: the retail ABI requires `11 + payload_len` writable bytes and a matching payload.
    unsafe {
        put(dst, 0, 0xdd);
        put(dst, 1, payload_len.wrapping_add(9));
        copy_oui(dst.add(2));
        put(dst, 5, 5);
        put(dst, 7, field0);
        put(dst, 8, field1);
        put(dst, 9, field2);
        put(dst, 10, field3);
        put(dst, 6, 1);
        copy_bytes(dst.add(11), payload, usize::from(payload_len));
        dst.add(total)
    }
}

#[cfg(port_name = "ieee80211_add_ie_vendor_esp_freq_annon")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_ie_vendor_esp_freq_annon(
    dst: *mut u8,
    first: u8,
    second: u8,
    frequency: u16,
) -> *mut u8 {
    trace_entry!(ieee80211_add_ie_vendor_esp_freq_annon);
    let [frequency_low, frequency_high] = frequency.to_le_bytes();
    // SAFETY: the retail ABI requires a writable eleven-byte destination.
    unsafe {
        put(dst, 0, 0xdd);
        put(dst, 1, 9);
        copy_oui(dst.add(2));
        put(dst, 5, 3);
        put(dst, 9, frequency_low);
        put(dst, 7, first);
        put(dst, 8, second);
        put(dst, 10, frequency_high);
        put(dst, 6, 1);
        dst.add(11)
    }
}

#[cfg(port_name = "ieee80211_add_ie_vendor_esp_now")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_ie_vendor_esp_now(
    mut dst: *mut u8,
    mut src: *const u8,
    mut remaining: u16,
) -> *mut u8 {
    trace_entry!(ieee80211_add_ie_vendor_esp_now);
    loop {
        let chunk = fragment_size(remaining);
        let count = usize::from(chunk);
        // SAFETY: the retail ABI supplies enough destination and source storage for all fragments.
        unsafe {
            put(dst, 1, (chunk as u8).wrapping_add(5));
            put(dst, 0, 0xdd);
            copy_oui(dst.add(2));
            put(dst, 6, if chunk < remaining { 0x12 } else { 0x02 });
            put(dst, 5, 4);
            copy_bytes(dst.add(7), src, count);
            dst = dst.add(count.wrapping_add(7));
        }
        remaining = remaining.wrapping_sub(chunk);
        if remaining == 0 {
            return dst;
        }
        // SAFETY: `count` is within the caller-provided source payload.
        src = unsafe { src.add(count) };
    }
}

#[cfg(port_name = "ieee80211_add_ie_vendor_esp_ssid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_ie_vendor_esp_ssid(
    dst: *mut u8,
    ssid: *const u8,
    ssid_len: u8,
) -> *mut u8 {
    trace_entry!(ieee80211_add_ie_vendor_esp_ssid);
    // SAFETY: reading the aligned u32 global matches the retail ABI.
    let ps_type = unsafe { ptr::read_volatile(&raw const super::g_mesh_init_ps_type) };
    let total = usize::from(ssid_len).wrapping_add(9);
    // SAFETY: the retail ABI requires `9 + ssid_len` writable bytes and a matching SSID buffer.
    unsafe {
        put(dst, 0, 0xdd);
        put(dst, 1, ssid_len.wrapping_add(7));
        copy_oui(dst.add(2));
        put(dst, 6, 1u8.wrapping_add(u8::from(ps_type != 0)));
        put(dst, 8, ssid_len);
        put(dst, 5, 6);
        put(dst, 7, 0);
        copy_bytes(dst.add(9), ssid, usize::from(ssid_len));
        dst.add(total)
    }
}

#[cfg(port_name = "ieee80211_add_ie_vendor_esp_manufacturer")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_ie_vendor_esp_manufacturer(
    dst: *mut u8,
    manufacturer: *const u8,
    payload: *const u8,
    payload_len: u8,
) -> *mut u8 {
    trace_entry!(ieee80211_add_ie_vendor_esp_manufacturer);
    let total = usize::from(payload_len).wrapping_add(10);
    // SAFETY: the retail ABI requires `10 + payload_len` writable bytes and three manufacturer bytes.
    unsafe {
        put(dst, 1, payload_len.wrapping_add(8));
        put(dst, 0, 0xdd);
        copy_oui(dst.add(2));
        put(dst, 5, 0xdd);
        put(dst, 6, 1);
        copy_bytes(dst.add(7), manufacturer, 3);
        if payload_len != 0 && !payload.is_null() {
            copy_bytes(dst.add(10), payload, usize::from(payload_len));
        }
        dst.add(total)
    }
}
