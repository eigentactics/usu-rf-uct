// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! WAPI SMS4 header and replay handling at a documented byte-layout boundary.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, ptr};

unsafe extern "C" {
    static sms4: u8;
    fn ieee80211_gettid(frame: *const u8) -> u8;
    fn wifi_log(level0: u32, module: u32, level: u32, format: *const u8, ...);
    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
}

#[inline(always)]
unsafe fn load8(base: *const u8, offset: usize) -> u8 {
    // SAFETY: callers establish a readable retail layout containing this byte.
    unsafe { ptr::read(base.add(offset)) }
}

#[inline(always)]
unsafe fn load16(base: *const u8, offset: usize) -> u16 {
    // SAFETY: callers establish a readable retail layout containing this field.
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    // SAFETY: callers establish a readable retail layout containing this field.
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn store8(base: *mut u8, offset: usize, value: u8) {
    // SAFETY: callers establish a writable retail layout containing this byte.
    unsafe { ptr::write(base.add(offset), value) };
}

#[inline(always)]
unsafe fn store16(base: *mut u8, offset: usize, value: u16) {
    // SAFETY: callers establish a writable retail layout containing this field.
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
unsafe fn store32(base: *mut u8, offset: usize, value: u32) {
    // SAFETY: callers establish a writable retail layout containing this field.
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[cfg(port_name = "sms4_decap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sms4_decap(key: *mut u8, packet: *mut u8, header_len: u32) -> i32 {
    trace_entry!(sms4_decap);
    // SAFETY: key, packet, descriptor, frame, replay slot and cipher use pinned retail layouts.
    unsafe {
        let descriptor = load32(packet, 4) as *mut u8;
        let frame = load32(descriptor, 4) as *const u8;
        let tid = ieee80211_gettid(frame);
        let descriptor = load32(packet, 4) as *mut u8;
        let replay = key.add(8usize.wrapping_add(usize::from(tid).wrapping_mul(8)));
        let iv = load32(descriptor, 4).wrapping_add(header_len) as *const u8;
        let low = load32(iv, 2);
        let high = load32(iv, 6);
        let old_low = load32(replay, 0);
        let old_high = load32(replay, 4);
        if old_low != u32::MAX || old_high != u32::MAX {
            let delta_low = low.wrapping_sub(old_low);
            let delta_high = high
                .wrapping_sub(old_high)
                .wrapping_sub(u32::from(low < delta_low));
            if (low == old_low && high == old_high) || delta_high & 0x8000 != 0 {
                wifi_log(
                    1,
                    4,
                    2,
                    c"WAPI: pn err rcv(0x%08x), rcd(0x%08x), not dropped<tid-%d>.\n".as_ptr(),
                    low,
                    old_low,
                    i32::from(tid),
                );
            }
        }
        store32(replay, 0, low);
        store32(replay, 4, high);
        let cipher = load32(key, 160) as *const u8;
        let descriptor = load32(packet, 4) as *mut u8;
        let prefix = load32(cipher, 4);
        let suffix = load32(cipher, 8);
        store32(
            descriptor,
            4,
            load32(descriptor, 4)
                .wrapping_add(header_len)
                .wrapping_add(prefix),
        );
        store16(
            packet,
            22,
            load16(packet, 22).wrapping_sub(prefix.wrapping_add(suffix) as u16),
        );
    }
    1
}

#[cfg(port_name = "sms4_encap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sms4_encap(key: *mut u8, packet: *mut u8, key_id: u8) -> i32 {
    trace_entry!(sms4_encap);
    if packet.is_null() {
        return 0;
    }
    const SUFFIX: [u8; 8] = *b"6\\6\\6\\6\\";
    // SAFETY: key, packet, descriptor, flags and output header use pinned retail layouts.
    unsafe {
        let descriptor = load32(packet, 4) as *mut u8;
        let overhead = load32(&raw const sms4, 4);
        let data = load32(descriptor, 4).wrapping_sub(overhead);
        let flags = load32(packet, 44) as *const u8;
        store32(descriptor, 4, data);
        store16(packet, 22, load16(packet, 22).wrapping_add(overhead as u16));
        let old_low = load32(key, 152);
        let low = old_low.wrapping_add(if load32(flags, 0) & 2 != 0 { 1 } else { 2 });
        store32(
            key,
            156,
            load32(key, 156).wrapping_add(u32::from(low < old_low)),
        );
        store32(key, 152, low);
        let output = data as *mut u8;
        store8(output, 0, key_id);
        store8(output, 1, 0);
        store8(output, 2, load32(key, 152) as u8);
        store8(output, 3, (load32(key, 152) >> 8) as u8);
        store8(output, 4, load16(key, 154) as u8);
        store8(output, 5, load8(key, 155));
        store8(output, 6, load32(key, 156) as u8);
        store8(output, 7, (load32(key, 156) >> 8) as u8);
        store8(output, 8, load16(key, 158) as u8);
        store8(output, 9, load8(key, 159));
        memcpy(output.add(10).cast(), SUFFIX.as_ptr().cast(), SUFFIX.len());
    }
    1
}
