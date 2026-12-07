// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Legacy WEP/TKIP packet framing with raw layout access at the ABI boundary.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::ptr;

unsafe extern "C" {
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static wep: u8;
    static tkip: u8;
    fn ieee80211_gettid(frame: *const u8) -> u8;
}

#[inline(always)]
unsafe fn load8(base: *const u8, offset: usize) -> u8 {
    // SAFETY: callers supply a retail object whose layout contains this offset.
    unsafe { ptr::read_volatile(base.add(offset)) }
}

#[inline(always)]
unsafe fn load16(base: *const u8, offset: usize) -> u16 {
    // SAFETY: callers supply a retail object whose layout contains this unaligned field.
    unsafe { ptr::read_unaligned(base.add(offset).cast::<u16>()) }
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    // SAFETY: callers supply a retail object whose layout contains this unaligned field.
    unsafe { ptr::read_unaligned(base.add(offset).cast::<u32>()) }
}

#[inline(always)]
unsafe fn store8(base: *mut u8, offset: usize, value: u8) {
    // SAFETY: callers supply a writable retail object containing this field.
    unsafe { ptr::write_volatile(base.add(offset), value) };
}

#[inline(always)]
unsafe fn store16(base: *mut u8, offset: usize, value: u16) {
    // SAFETY: callers supply a writable retail object containing this unaligned field.
    unsafe { ptr::write_unaligned(base.add(offset).cast::<u16>(), value) };
}

#[inline(always)]
unsafe fn store32(base: *mut u8, offset: usize, value: u32) {
    // SAFETY: callers supply a writable retail object containing this unaligned field.
    unsafe { ptr::write_unaligned(base.add(offset).cast::<u32>(), value) };
}

#[inline(always)]
fn advance_counter(low: u32, high: u32) -> (u32, u32) {
    let next = low.wrapping_add(3);
    (next, high.wrapping_add(u32::from(next < low)))
}

#[cfg(port_name = "wep_encap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wep_encap(key: *mut u8, packet: *mut u8, key_id: u8) -> i32 {
    trace_entry!(wep_encap);
    if packet.is_null() {
        return 0;
    }
    // SAFETY: packet, descriptor and key use the pinned retail layouts.
    unsafe {
        let descriptor = load32(packet, 4) as *mut u8;
        let overhead = load32(&raw const wep, 4);
        let data = load32(descriptor, 4).wrapping_sub(overhead);
        store32(descriptor, 4, data);
        store16(packet, 22, load16(packet, 22).wrapping_add(overhead as u16));
        let old_low = load32(key, 152);
        let old_high = load32(key, 156);
        let (low, high) = advance_counter(old_low, old_high);
        store32(key, 152, low);
        store32(key, 156, high);
        let iv = data as *mut u8;
        store8(iv, 2, (low >> 16) as u8);
        store8(iv, 1, (load32(key, 152) >> 8) as u8);
        store8(iv, 3, key_id);
        store8(iv, 0, load32(key, 152) as u8);
    }
    1
}

#[cfg(port_name = "wep_decap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wep_decap(key: *mut u8, packet: *mut u8, offset: u32) -> i32 {
    trace_entry!(wep_decap);
    // SAFETY: packet, descriptor, key and cipher use the pinned retail layouts.
    unsafe {
        let cipher = load32(key, 160) as *const u8;
        let descriptor = load32(packet, 4) as *mut u8;
        let header = load32(cipher, 4);
        let trailer = load32(cipher, 8);
        store32(
            descriptor,
            4,
            load32(descriptor, 4)
                .wrapping_add(offset)
                .wrapping_add(header),
        );
        let length = load16(packet, 22).wrapping_sub(header.wrapping_add(trailer) as u16);
        store16(packet, 22, length);
    }
    1
}

#[cfg(port_name = "tkip_encap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn tkip_encap(key: *mut u8, packet: *mut u8, key_id: u8) -> i32 {
    trace_entry!(tkip_encap);
    // SAFETY: globals, packet, descriptor and key use the pinned retail layouts.
    unsafe {
        if load32((&raw const g_ic).cast::<u8>(), 28) & 0x0400_0000 != 0 {
            return 0;
        }
        let descriptor = load32(packet, 4) as *mut u8;
        let header = load32(&raw const tkip, 4);
        let data = load32(descriptor, 4).wrapping_sub(header);
        store32(descriptor, 4, data);
        store16(packet, 22, load16(packet, 22).wrapping_add(header as u16));
        let iv = data as *mut u8;
        let tsc1 = load8(key, 153);
        store8(iv, 0, tsc1);
        store8(iv, 1, (tsc1 & 0x7f) | 0x20);
        let low = load32(key, 152);
        let high = load32(key, 156);
        store8(iv, 3, key_id | 0x20);
        store8(iv, 2, low as u8);
        store8(iv, 4, (low >> 16) as u8);
        store8(iv, 5, (low >> 24) as u8);
        store8(iv, 6, high as u8);
        store8(iv, 7, (high >> 8) as u8);
        let (next_low, next_high) = advance_counter(low, high);
        store32(key, 152, next_low);
        store32(key, 156, next_high);
    }
    1
}

#[cfg(port_name = "tkip_decap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn tkip_decap(key: *mut u8, packet: *mut u8, header_length: u32) -> i32 {
    trace_entry!(tkip_decap);
    // SAFETY: packet, descriptor, frame, key and cipher use the pinned retail layouts.
    unsafe {
        let descriptor = load32(packet, 4) as *mut u8;
        let frame = load32(descriptor, 4) as *mut u8;
        let iv = frame.add(header_length as usize);
        if load8(iv, 3) & 0x20 == 0 || load32((&raw const g_ic).cast::<u8>(), 28) & 0x0400_0000 != 0 {
            return 0;
        }
        let tid = ieee80211_gettid(frame);
        let low = u32::from(load8(iv, 2))
            | (u32::from(load8(iv, 0)) << 8)
            | (u32::from(load8(iv, 4)) << 16)
            | (u32::from(load8(iv, 5)) << 24);
        let high = u32::from(load8(iv, 6)) | (u32::from(load8(iv, 7)) << 8);
        let slot = key.add(8usize.wrapping_add(usize::from(tid).wrapping_mul(8)));
        let old_low = load32(slot, 0);
        let old_high = load32(slot, 4);
        if old_low != u32::MAX || old_high != u32::MAX {
            if low == old_low && high == old_high {
                return 0;
            }
            let delta_high = high
                .wrapping_sub(old_high)
                .wrapping_sub(u32::from(low < old_low));
            if delta_high & 0x8000 != 0 {
                return 0;
            }
        }
        store32(slot, 0, low);
        store32(slot, 4, high);
        let cipher = load32(key, 160) as *const u8;
        let prefix = load32(cipher, 4);
        let suffix = load32(cipher, 8);
        store32(
            descriptor,
            4,
            load32(descriptor, 4)
                .wrapping_add(header_length)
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
