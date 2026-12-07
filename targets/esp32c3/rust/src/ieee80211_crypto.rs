// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Net80211 key selection and BIP CMAC/GMAC integrity processing.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, mem, ptr};

type ZallocCallback = unsafe extern "C" fn(usize) -> *mut c_void;
type FreeCallback = unsafe extern "C" fn(*mut c_void);
type EncapCallback = unsafe extern "C" fn(*mut c_void, *mut u8, u8) -> i32;
type CmacCallback = unsafe extern "C" fn(*const u8, *const u8, usize, *mut u8) -> i32;
type GmacCallback =
    unsafe extern "C" fn(*const u8, usize, *const u8, usize, *const u8, usize, *mut u8) -> i32;

unsafe extern "C" {
    static g_osi_funcs_p: *const u8;
    static wpa_crypto_funcs: u8;
    static mut g_ic: [u8; crate::G_IC_BYTES];
    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
    fn memset(destination: *mut c_void, value: i32, count: usize) -> *mut c_void;
    fn memcmp(first: *const c_void, second: *const c_void, count: usize) -> i32;
    fn wifi_log(first: u32, module: u32, level: u32, format: *const u8, ...);
    fn ieee80211w_get_igtk_from_keyidx(context: u32, key_id: u16) -> *mut u8;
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
unsafe fn load_pointer(base: *const u8, offset: usize) -> *mut u8 {
    // SAFETY: callers establish a readable RV32 pointer slot at this offset.
    unsafe { load32(base, offset) as usize as *mut u8 }
}

#[inline(always)]
unsafe fn osi() -> *const u8 {
    // SAFETY: the radio initializes this global table before invoking these paths.
    unsafe { ptr::read_volatile(&raw const g_osi_funcs_p) }
}

#[inline(always)]
unsafe fn zalloc(length: usize) -> *mut u8 {
    // SAFETY: OSI offset 372 is the pinned allocation callback slot.
    let callback: ZallocCallback = unsafe { mem::transmute(load32(osi(), 372) as usize) };
    // SAFETY: the callback is initialized by the radio runtime.
    unsafe { callback(length).cast() }
}

#[inline(always)]
unsafe fn release(allocation: *mut u8) {
    // SAFETY: OSI offset 176 is the pinned free callback slot.
    let callback: FreeCallback = unsafe { mem::transmute(load32(osi(), 176) as usize) };
    // SAFETY: allocation ownership came from the paired OSI allocator.
    unsafe { callback(allocation.cast()) };
}

#[inline(always)]
unsafe fn cmac() -> CmacCallback {
    // SAFETY: WPA crypto offset 24 is the pinned OMAC1-AES-128 callback slot.
    unsafe { mem::transmute(load32(&raw const wpa_crypto_funcs, 24) as usize) }
}

#[inline(always)]
unsafe fn gmac() -> GmacCallback {
    // SAFETY: WPA crypto offset 36 is the pinned AES-GMAC callback slot.
    unsafe { mem::transmute(load32(&raw const wpa_crypto_funcs, 36) as usize) }
}

#[cfg(port_name = "ieee80211_crypto_available")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_crypto_available() -> i32 {
    trace_entry!(ieee80211_crypto_available);
    0
}

#[cfg(port_name = "ieee80211_crypto_setkey")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_crypto_setkey() -> i32 {
    trace_entry!(ieee80211_crypto_setkey);
    0
}

#[cfg(port_name = "ieee80211_crypto_bip_encrypt_with_key")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_crypto_bip_encrypt_with_key(
    packet: *mut u8,
    key: *mut u8,
    key_id: u16,
    cipher: u32,
) -> i32 {
    trace_entry!(ieee80211_crypto_bip_encrypt_with_key);
    if key.is_null() {
        return 258;
    }
    let mic_length = if cipher == 9 { 8usize } else { 16usize };
    // SAFETY: packet, key and callback table use the pinned net80211 ABI.
    unsafe {
        let descriptor = load_pointer(packet, 4);
        let frame = load_pointer(descriptor, 4);
        let old_length = load16(packet, 22);
        let body = frame.add(24);
        let mmie = body.add(usize::from(old_length));
        let ipn = key.add(2);
        let key_bytes = key.add(8);
        let body_length = old_length.wrapping_add(10).wrapping_add(mic_length as u16);
        store16(packet, 22, body_length);
        store8(mmie, 0, 76);
        store8(mmie, 1, mic_length.wrapping_add(8) as u8);
        store8(mmie, 2, key_id as u8);
        store8(mmie, 3, (key_id >> 8) as u8);
        for index in 0usize..6 {
            let next = load8(ipn, index).wrapping_add(1);
            store8(ipn, index, next);
            if next != 0 {
                break;
            }
        }
        memcpy(mmie.add(4).cast(), ipn.cast(), 6);
        let aad = zalloc(usize::from(body_length).wrapping_add(20));
        if aad.is_null() {
            return 257;
        }
        store8(aad, 0, load8(frame, 0));
        store8(aad, 1, load8(frame, 1) & 0xc7);
        memcpy(aad.add(2).cast(), frame.add(4).cast(), 18);
        let mut aad_body = memcpy(
            aad.add(20).cast(),
            body.cast(),
            usize::from(body_length).wrapping_sub(mic_length),
        );
        if load8(frame, 0) & 0xf0 == 0x80 {
            aad_body = memset(aad_body, 0, 8);
        }
        let aad_length = (aad_body as usize)
            .wrapping_add(usize::from(body_length))
            .wrapping_sub(aad as usize);
        let mut mic = [0u8; 16];
        let result = if cipher == 9 {
            cmac()(key_bytes, aad, aad_length, mic.as_mut_ptr())
        } else {
            let mut nonce = [0u8; 12];
            memcpy(nonce.as_mut_ptr().cast(), frame.add(10).cast(), 6);
            for index in 0usize..6 {
                store8(
                    nonce.as_mut_ptr(),
                    6usize.wrapping_add(index),
                    load8(ipn, 5usize.wrapping_sub(index)),
                );
            }
            gmac()(
                key_bytes,
                if cipher == 14 { 32 } else { 16 },
                nonce.as_ptr(),
                nonce.len(),
                aad,
                aad_length,
                mic.as_mut_ptr(),
            )
        };
        if result == 0 {
            memcpy(mmie.add(10).cast(), mic.as_ptr().cast(), mic_length);
        } else {
            wifi_log(
                1,
                64,
                1,
                c"BIP MIC computation failed (key_id=%d res=%d)".as_ptr(),
                i32::from(key_id),
                result,
            );
        }
        release(aad);
        result
    }
}

#[cfg(port_name = "ieee80211_crypto_bip_verify_with_key")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_crypto_bip_verify_with_key(
    packet: *mut u8,
    key: *mut u8,
    cipher: u32,
) -> i32 {
    trace_entry!(ieee80211_crypto_bip_verify_with_key);
    if key.is_null() {
        return 258;
    }
    let mic_length = if cipher == 9 { 8usize } else { 16usize };
    // SAFETY: packet, key and callback table use the pinned net80211 ABI.
    unsafe {
        let link = load_pointer(packet, 4);
        let body_length = usize::from(load16(packet, 22));
        let frame = load_pointer(link, 4);
        if body_length < mic_length.wrapping_add(12) {
            return 260;
        }
        let body = frame.add(24);
        let mmie = body.add(body_length.wrapping_sub(mic_length).wrapping_sub(10));
        if load8(mmie, 0) != 76 || usize::from(load8(mmie, 1)) != mic_length.wrapping_add(8) {
            return -1;
        }
        let ipn = mmie.add(4);
        let mut delta = 0i32;
        for index in (0usize..6).rev() {
            delta = i32::from(load8(ipn, index))
                .wrapping_sub(i32::from(load8(key, 2usize.wrapping_add(index))));
            if delta != 0 {
                break;
            }
        }
        let key_id = i32::from(load8(mmie, 2)) | (i32::from(load8(mmie, 3)) << 8);
        if delta <= 0 {
            wifi_log(
                1,
                32,
                4,
                c"NAN BIP replay detected (key_id=%d)".as_ptr(),
                key_id,
            );
            return -1;
        }
        let aad_length = body_length.wrapping_add(20);
        let aad = zalloc(aad_length);
        if aad.is_null() {
            return 257;
        }
        store8(aad, 0, load8(frame, 0));
        store8(aad, 1, load8(frame, 1) & 0xc7);
        memcpy(aad.add(2).cast(), frame.add(4).cast(), 18);
        let copy_length = usize::from(load16(packet, 22)).wrapping_sub(mic_length);
        let copied_body = memcpy(aad.add(20).cast(), body.cast(), copy_length);
        if load8(frame, 0) & 0xf0 == 0x80 {
            memset(copied_body, 0, 8);
        }
        let mut mic = [0u8; 16];
        let mut result = if cipher == 9 {
            cmac()(key.add(8), aad, aad_length, mic.as_mut_ptr())
        } else {
            let mut nonce = [0u8; 12];
            memcpy(nonce.as_mut_ptr().cast(), frame.add(10).cast(), 6);
            for index in 0usize..6 {
                store8(
                    nonce.as_mut_ptr(),
                    6usize.wrapping_add(index),
                    load8(key, 7usize.wrapping_sub(index)),
                );
            }
            gmac()(
                key.add(8),
                if cipher == 14 { 32 } else { 16 },
                nonce.as_ptr(),
                nonce.len(),
                aad,
                aad_length,
                mic.as_mut_ptr(),
            )
        };
        if result != 0 {
            wifi_log(
                1,
                32,
                1,
                c"NAN BIP MIC computation failed (res=%d)".as_ptr(),
                result,
            );
        } else if memcmp(mic.as_ptr().cast(), mmie.add(10).cast(), mic_length) != 0 {
            wifi_log(
                1,
                32,
                1,
                c"NAN BIP MIC mismatch (key_id=%d)".as_ptr(),
                key_id,
            );
            result = -1;
        } else {
            memcpy(key.add(2).cast(), ipn.cast(), 6);
        }
        release(aad);
        result
    }
}

#[cfg(port_name = "ieee80211_crypto_encap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_crypto_encap(node: *mut u8, packet: *mut u8) -> *mut c_void {
    trace_entry!(ieee80211_crypto_encap);
    if node.is_null() {
        // The retail function logs and intentionally traps forever. The oracle excludes this path.
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr(),
                c"ieee80211_crypto.c".as_ptr(),
                107,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    // SAFETY: node, packet, key and cipher pointers use the pinned net80211 ABI.
    unsafe {
        let flags = load_pointer(packet, 44);
        let (index, key_bits) = if load32(flags, 0) & 2 != 0 {
            let index = u32::from(load8(node, 0x135));
            let key_id = if index > 1 {
                index.wrapping_sub(1)
            } else {
                index.wrapping_add(1)
            };
            (index, ((key_id << 6) & 0xc0) as u8)
        } else {
            (u32::from(load8(node, 0x134)), 0)
        };
        let key = load_pointer(
            (&raw const g_ic).cast::<u8>(),
            0x140usize.wrapping_add((index as usize).wrapping_mul(4)),
        );
        if key.is_null() {
            return ptr::null_mut();
        }
        let cipher = load_pointer(key, 160);
        if cipher.is_null() {
            return ptr::null_mut();
        }
        let encap: EncapCallback = mem::transmute(load32(cipher, 16) as usize);
        if encap(key.cast(), packet, key_bits) != 0 {
            key.cast()
        } else {
            ptr::null_mut()
        }
    }
}

#[cfg(port_name = "ieee80211_crypto_gmac_decrypt")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_crypto_gmac_decrypt(context: u32, packet: *mut u8) -> i32 {
    trace_entry!(ieee80211_crypto_gmac_decrypt);
    const MMIE_LENGTH: usize = 26;
    const MIC_LENGTH: usize = 16;
    // SAFETY: packet, frame, IGTK and callback table use the pinned net80211 ABI.
    unsafe {
        let length = usize::from(load16(packet, 22));
        if length <= MMIE_LENGTH.wrapping_add(1) {
            return 0x104;
        }
        let descriptor = load_pointer(packet, 4);
        let frame = load_pointer(descriptor, 4);
        let body = frame.add(24);
        let end = body.add(length);
        let mmie = end.sub(MMIE_LENGTH);
        if load8(mmie, 0) != 76 || usize::from(load8(mmie, 1)) != MMIE_LENGTH.wrapping_sub(2) {
            wifi_log(1, 32, 1, c"Invalid MMIE".as_ptr());
            return -1;
        }
        let key_id = u16::from(load8(mmie, 2)) | (u16::from(load8(mmie, 3)) << 8);
        if key_id != 4 && key_id != 5 {
            wifi_log(1, 32, 1, c"Invalid MMIE".as_ptr());
            return -1;
        }
        let igtk = ieee80211w_get_igtk_from_keyidx(context, key_id);
        let saved_ipn = igtk.add(2);
        let ipn = mmie.add(4);
        if memcmp(ipn.cast(), saved_ipn.cast(), 6) <= 0 {
            wifi_log(1, 32, 1, c"BIP replay detected".as_ptr());
            return -1;
        }
        let aad_length = length.wrapping_add(20);
        let aad = zalloc(aad_length);
        if aad.is_null() {
            return 0x101;
        }
        store8(aad, 0, load8(frame, 0));
        store8(aad, 1, load8(frame, 1) & 0xc7);
        memcpy(aad.add(2).cast(), frame.add(4).cast(), 18);
        memcpy(
            aad.add(20).cast(),
            body.cast(),
            length.wrapping_sub(MIC_LENGTH),
        );
        let mut nonce = [0u8; 12];
        let mut mic = [0u8; 16];
        memcpy(nonce.as_mut_ptr().cast(), frame.add(10).cast(), 6);
        for index in 0usize..6 {
            store8(
                nonce.as_mut_ptr(),
                6usize.wrapping_add(index),
                load8(ipn, 5usize.wrapping_sub(index)),
            );
        }
        let key_length = if load8((&raw const g_ic).cast::<u8>(), 0x206) == 14 {
            32
        } else {
            16
        };
        let mut result = gmac()(
            igtk.add(8),
            key_length,
            nonce.as_ptr(),
            nonce.len(),
            aad,
            aad_length,
            mic.as_mut_ptr(),
        );
        if result != 0 {
            wifi_log(
                1,
                32,
                1,
                c"MIC computation for BIP Failed(res=%d)".as_ptr(),
                result,
            );
        } else {
            result = memcmp(mic.as_ptr().cast(), end.sub(MIC_LENGTH).cast(), mic.len());
            if result != 0 {
                wifi_log(
                    1,
                    32,
                    1,
                    c"MIC mismatch for the Bcast Mgmt frame(res=%d)".as_ptr(),
                    result,
                );
            } else {
                memcpy(saved_ipn.cast(), ipn.cast(), 6);
            }
        }
        release(aad);
        result
    }
}
