// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! CCMP header and replay-window handling with byte-oriented ABI access.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::ptr;

unsafe extern "C" {
    static ccmp: u8;
    static wpa_crypto_funcs: u8;
    static mut g_osi_funcs_p: *mut u8;
    fn ieee80211_gettid(frame: *const u8) -> u8;
    fn get_iav_key(address: *const u8) -> *mut u8;
    fn wifi_log(level0: u32, module: u32, level: u32, format: *const u8, ...);
}

#[cfg(port_name = "ieee80211_decrypt_espnow_pkt")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_decrypt_espnow_pkt(packet: *mut u8) -> i32 {
    trace_entry!(ieee80211_decrypt_espnow_pkt);
    // SAFETY: packet, descriptor, frame, key and cipher use pinned retail layouts.
    unsafe {
        let descriptor = load32(packet, 4) as *mut u8;
        let frame_address = load32(descriptor, 4);
        let key = get_iav_key(frame_address.wrapping_add(10) as *const u8);
        if key.is_null() {
            return -1;
        }
        let cipher = load32(key, 160) as *const u8;
        let prefix = load32(cipher, 4);
        let suffix = load32(cipher, 8);
        store32(
            descriptor,
            4,
            frame_address.wrapping_add(prefix).wrapping_add(24),
        );
        store16(
            packet,
            22,
            load16(packet, 22).wrapping_sub(prefix.wrapping_add(suffix) as u16),
        );
        0
    }
}

#[cfg(port_name = "ieee80211_ccmp_encrypt")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ccmp_encrypt(packet: *mut u8, key: *mut u8) -> i32 {
    trace_entry!(ieee80211_ccmp_encrypt);
    // SAFETY: packet, key, callbacks, and descriptors use pinned retail layouts.
    unsafe {
        let old_low = load32(key, 0x98);
        let low = old_low.wrapping_add(1);
        let high = load32(key, 0x9c).wrapping_add(u32::from(low < old_low));
        store32(key, 0x98, low);
        store32(key, 0x9c, high);
        let mut pn = [
            (high >> 8) as u8,
            high as u8,
            (low >> 24) as u8,
            (low >> 16) as u8,
            (low >> 8) as u8,
            low as u8,
        ];
        if low | high == 0 {
            pn[5] = 1;
        }
        let descriptor = load32(packet, 4) as *mut u8;
        let frame = load32(descriptor, 4) as *mut u8;
        let length = usize::from(load16(packet, 22)).wrapping_add(usize::from(load16(packet, 20)));
        let mut output_length = 0usize;
        let callback_word = load32(&raw const wpa_crypto_funcs, 32);
        let encrypt: unsafe extern "C" fn(
            *const u8,
            *mut u8,
            usize,
            usize,
            *mut u8,
            i32,
            *mut usize,
        ) -> *mut u8 = core::mem::transmute(callback_word);
        let output = encrypt(
            key.add(0xa8),
            frame,
            length,
            24,
            pn.as_mut_ptr(),
            0,
            &raw mut output_length,
        );
        if output.is_null() {
            wifi_log(1, 64, 1, c"Failed to encrypt CCMP frame".as_ptr().cast());
            return 0;
        }
        ptr::copy_nonoverlapping(output, frame, output_length);
        let osi = ptr::read(&raw const g_osi_funcs_p);
        let free_word = load32(osi, 0xb0);
        let free: unsafe extern "C" fn(*mut u8) = core::mem::transmute(free_word);
        free(output);
        store16(packet, 22, load16(packet, 22).wrapping_add(16));
        let tx_descriptor = load32(packet, 0x2c) as *mut u8;
        store32(tx_descriptor, 0, load32(tx_descriptor, 0) & !1);
        store16(
            tx_descriptor,
            0x10,
            (load16(tx_descriptor, 0x10) & 0xf000) | 0x00c0,
        );
        0
    }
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

#[inline(always)]
fn replay_is_new(low: u32, high: u32, old_low: u32, old_high: u32) -> bool {
    if old_low == u32::MAX && old_high == u32::MAX {
        return true;
    }
    if low == old_low && high == old_high {
        return false;
    }
    let delta_high = high
        .wrapping_sub(old_high)
        .wrapping_sub(u32::from(low < old_low));
    delta_high & 0x8000 == 0
}

#[cfg(port_name = "ccmp_decap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ccmp_decap(key: *mut u8, packet: *mut u8, header_len: u32) -> i32 {
    trace_entry!(ccmp_decap);
    // SAFETY: key, packet, descriptor, frame, cipher and replay slots use pinned retail layouts.
    unsafe {
        let descriptor = load32(packet, 4) as *mut u8;
        let frame = load32(descriptor, 4) as *const u8;
        let iv = frame.add(header_len as usize);
        if load8(iv, 3) & 0x20 == 0 {
            return 0;
        }
        let tid = ieee80211_gettid(frame);
        let low = u32::from(load8(iv, 0))
            | (u32::from(load8(iv, 1)) << 8)
            | (u32::from(load8(iv, 4)) << 16)
            | (u32::from(load8(iv, 5)) << 24);
        let high = u32::from(load8(iv, 6)) | (u32::from(load8(iv, 7)) << 8);
        let replay = key.add(8usize.wrapping_add(usize::from(tid).wrapping_mul(8)));
        if !replay_is_new(low, high, load32(replay, 0), load32(replay, 4)) {
            return 0;
        }
        store32(replay, 0, low);
        store32(replay, 4, high);
        let cipher = load32(key, 160) as *const u8;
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

#[cfg(port_name = "ccmp_encap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ccmp_encap(key: *mut u8, packet: *mut u8, key_flags: u8) -> i32 {
    trace_entry!(ccmp_encap);
    // SAFETY: key, packet, descriptor, CCMP parameters and output header use pinned layouts.
    unsafe {
        let descriptor = load32(packet, 4) as *mut u8;
        let header_len = load32(&raw const ccmp, 4);
        let header_address = load32(descriptor, 4).wrapping_sub(header_len);
        let header = header_address as *mut u8;
        store32(descriptor, 4, header_address);
        store16(
            packet,
            22,
            load16(packet, 22).wrapping_add(header_len as u16),
        );
        let old_low = load32(key, 152);
        let old_high = load32(key, 156);
        let low = old_low.wrapping_add(3);
        let high = old_high.wrapping_add(u32::from(low < old_low));
        store32(key, 152, low);
        store32(key, 156, high);
        store8(header, 0, low as u8);
        store8(header, 2, 0);
        store8(header, 3, key_flags | 0x20);
        store8(header, 1, (load32(key, 152) >> 8) as u8);
        store8(header, 4, load16(key, 154) as u8);
        store8(header, 5, load8(key, 155));
        store8(header, 6, load32(key, 156) as u8);
        store8(header, 7, (load32(key, 156) >> 8) as u8);
    }
    1
}
