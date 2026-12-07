// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! ESP vendor-action construction, fragmentation, receive validation and callback shims.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, mem, ptr};

type GetKeyCallback = unsafe extern "C" fn(*const u8) -> *mut c_void;
type VendorCallback = unsafe extern "C" fn(*mut c_void, *mut u8, u16);
type LockCallback = unsafe extern "C" fn(*mut c_void);
type RandomCallback = unsafe extern "C" fn() -> u32;
type AllocCallback = unsafe extern "C" fn(usize) -> *mut c_void;
type FreeCallback = unsafe extern "C" fn(*mut c_void);

unsafe extern "C" {
    static mut get_key_cb: Option<GetKeyCallback>;
    static mut avs_cb: Option<VendorCallback>;
    static mut s_random_seq_num_set: u8;
    static mut s_global_vendor_seq: u16;
    static mut avs_tx_content: u32;
    static mut avs_rx_content: [u8; 4];
    static g_espnow_user_oui: [u8; 3];
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static g_wifi_menuconfig: u8;
    static g_osi_funcs_p: *const u8;
    static mut g_wifi_global_lock: *mut c_void;
    static ieee80211_ethbroadcast: [u8; 6];

    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
    fn memcmp(first: *const c_void, second: *const c_void, count: usize) -> i32;
    fn roundup2(value: u32, alignment: u32) -> u32;
    fn ic_get_random() -> u32;
    fn ieee80211_alloc_tx_buf(first: u32, length: u32, third: u32) -> *mut u8;
    fn ieee80211_add_ie_vendor_esp_now(
        destination: *mut u8,
        payload: *const u8,
        length: u32,
    ) -> *mut u8;
    fn chm_get_current_band() -> i32;
    fn wifi_get_macaddr(interface: u32, output: *mut u8) -> i32;
    fn cnx_node_search(address: *const u8) -> *mut u8;
    fn ic_get_default_sched() -> u32;
    fn ic_get_espnow_rate(interface: u32) -> u8;
    fn ieee80211_set_tx_pti(packet: *mut c_void, value: u32);
    fn ieee80211_espnow_get_init_flag() -> u8;
    fn ieee80211_post_hmac_tx(packet: *mut c_void) -> i32;
    #[link_name = "get_iav_key"]
    fn get_iav_key_external(address: *const u8) -> *mut c_void;
    #[link_name = "ieee80211_add_action_vendor_spec_esp"]
    fn add_action_vendor_spec_esp_external(destination: *mut u8, kind: u8) -> *mut u8;
    #[link_name = "ieee80211_alloc_action_vendor_spec"]
    fn alloc_action_vendor_spec_external(
        first: *mut c_void,
        second: *mut c_void,
        payload: *const u8,
        payload_length: u32,
        key: *mut u8,
    ) -> *mut c_void;
    #[link_name = "ieee80211_construct_action_vendor_spec"]
    fn construct_action_vendor_spec_external(
        interface: u32,
        destination: *const u8,
        payload: *const u8,
        payload_length: u32,
        tx_option: i32,
        rate_override: *const u32,
        output: *mut *mut c_void,
    ) -> i32;
    #[link_name = "ieee80211_recv_action_vendor_esp_now"]
    fn recv_action_vendor_esp_now_external(
        context: *mut c_void,
        header: *mut u8,
        body: *mut u8,
        end: *mut u8,
    ) -> i32;
}

#[inline(always)]
unsafe fn load8(base: *const u8, offset: usize) -> u8 {
    // SAFETY: callers establish a readable retail layout containing this byte.
    unsafe { ptr::read_volatile(base.add(offset)) }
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
    unsafe { ptr::write_volatile(base.add(offset), value) };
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
unsafe fn call_lock(offset: usize) {
    // SAFETY: the pinned OSI layout contains the lock/unlock callback at this slot.
    let callback: LockCallback = unsafe { mem::transmute(load32(osi(), offset) as usize) };
    // SAFETY: the callback and lock handle are initialized by the radio runtime.
    unsafe { callback(ptr::read_volatile(&raw const g_wifi_global_lock)) };
}

#[cfg(port_name = "get_iav_key")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn get_iav_key(address: *const u8) -> *mut c_void {
    trace_entry!(get_iav_key);
    if address.is_null() {
        return ptr::null_mut();
    }
    // SAFETY: volatile access mirrors the externally owned callback slot.
    let callback = unsafe { ptr::read_volatile(&raw const get_key_cb) };
    match callback {
        // SAFETY: registration fixes the callback ABI and the address is non-null.
        Some(function) => unsafe { function(address) },
        None => ptr::null_mut(),
    }
}

#[cfg(port_name = "ieee80211_action_vendor_reset_seq_state")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_action_vendor_reset_seq_state() {
    trace_entry!(ieee80211_action_vendor_reset_seq_state);
    // SAFETY: these are the externally owned vendor sequence state fields.
    unsafe {
        ptr::write_volatile(&raw mut s_random_seq_num_set, 0);
        ptr::write_volatile(&raw mut s_global_vendor_seq, 1);
    }
}

#[cfg(port_name = "ieee80211_add_action_vendor_spec_esp")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_action_vendor_spec_esp(
    destination: *mut u8,
    kind: u8,
) -> *mut u8 {
    trace_entry!(ieee80211_add_action_vendor_spec_esp);
    const OUI: [u8; 3] = [0x18, 0xfe, 0x34];
    // SAFETY: the caller provides eight writable bytes and the radio random source is initialized.
    unsafe {
        store8(destination, 0, 127u8.wrapping_sub(kind));
        memcpy(destination.add(1).cast(), OUI.as_ptr().cast(), OUI.len());
        let random = loop {
            let value = ic_get_random();
            if value != ptr::read_volatile(&raw const avs_tx_content) {
                break value;
            }
        };
        ptr::write_volatile(&raw mut avs_tx_content, random);
        let content = ptr::read_volatile(&raw const avs_tx_content);
        memcpy(
            destination.add(4).cast(),
            (&raw const content).cast(),
            mem::size_of::<u32>(),
        );
        destination.add(8)
    }
}

#[cfg(port_name = "ieee80211_alloc_action_vendor_spec")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_alloc_action_vendor_spec(
    _first: *mut c_void,
    _second: *mut c_void,
    payload: *const u8,
    payload_length: u32,
    key: *mut u8,
) -> *mut c_void {
    trace_entry!(ieee80211_alloc_action_vendor_spec);
    // SAFETY: all pointers and byte offsets below are fixed by the pinned net80211 ABI.
    unsafe {
        let ie_count = if payload_length > 250 {
            let sum = payload_length.wrapping_add(249);
            let dividend = sum as i32;
            (dividend / 250) as u8 as u32
        } else {
            1
        };
        let cipher = if key.is_null() {
            ptr::null_mut()
        } else {
            load_pointer(key, 160)
        };
        let overhead = 8u32.wrapping_add(if cipher.is_null() {
            0
        } else {
            load32(cipher, 4)
        });
        let body_length = 7u32
            .wrapping_mul(ie_count)
            .wrapping_add(payload_length)
            .wrapping_add(overhead);
        let allocation_length = roundup2(body_length.wrapping_add(24), 4);
        let packet = ieee80211_alloc_tx_buf(0, allocation_length, 0);
        if packet.is_null() {
            return ptr::null_mut();
        }
        let storage = load_pointer(packet, 4);
        let frame = load_pointer(storage, 4);
        store16(packet, 22, body_length as u16);
        let mut body = frame.add(24);
        if !cipher.is_null() {
            let old_low = load32(key, 152);
            let low = old_low.wrapping_add(1);
            store32(
                key,
                156,
                load32(key, 156).wrapping_add(u32::from(low < old_low)),
            );
            store32(key, 152, low);
            store8(frame, 24, low as u8);
            store8(frame, 26, 0);
            store8(frame, 25, (load32(key, 152) >> 8) as u8);
            store8(frame, 27, load8(key, 185).wrapping_shl(6) | 32);
            store8(frame, 28, load16(key, 154) as u8);
            store8(frame, 29, load8(key, 155));
            store8(frame, 30, load32(key, 156) as u8);
            store8(frame, 31, (load32(key, 156) >> 8) as u8);
            body = body.add(load32(cipher, 4) as usize);
        }
        let end = add_action_vendor_spec_esp_external(body, 0);
        let end = ieee80211_add_ie_vendor_esp_now(end, payload, payload_length);
        store16(packet, 20, 24);
        let storage = load_pointer(packet, 4);
        let frame = load_pointer(storage, 4);
        store16(
            packet,
            22,
            (end as usize).wrapping_sub((frame as usize).wrapping_add(24)) as u16,
        );
        packet.cast()
    }
}

#[cfg(port_name = "ieee80211_construct_action_vendor_spec")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_construct_action_vendor_spec(
    interface: u32,
    destination: *const u8,
    payload: *const u8,
    payload_length: u32,
    tx_option: i32,
    rate_override: *const u32,
    output: *mut *mut c_void,
) -> i32 {
    trace_entry!(ieee80211_construct_action_vendor_spec);
    let mut source = [0u8; 6];
    // SAFETY: all pointers and byte offsets below are fixed by the pinned net80211 ABI.
    unsafe {
        let band = chm_get_current_band();
        let _ = wifi_get_macaddr(interface, source.as_mut_ptr());
        let key = get_iav_key_external(destination).cast::<u8>();
        call_lock(84);
        let ic = (&raw const g_ic).cast::<u8>();
        let (vif, node) = if interface == 0 {
            let vif = load_pointer(ic, 16);
            if vif.is_null() {
                call_lock(88);
                return 0x3004;
            }
            let mut node = load_pointer(vif, 228);
            if node.is_null() || memcmp(node.add(4).cast(), destination.cast(), 6) != 0 {
                node = load_pointer(vif, 232);
            }
            (vif, node)
        } else if interface == 1 {
            let vif = load_pointer(ic, 20);
            if vif.is_null() {
                call_lock(88);
                return 0x3004;
            }
            let mut node = cnx_node_search(destination);
            if node.is_null() {
                node = load_pointer(load_pointer(ic, 20), 236);
            }
            (vif, node)
        } else {
            call_lock(88);
            return 0x3004;
        };
        let packet = alloc_action_vendor_spec_external(
            vif.cast(),
            destination.cast_mut().cast(),
            payload,
            payload_length,
            key,
        )
        .cast::<u8>();
        if packet.is_null() {
            call_lock(88);
            return 0x101;
        }
        let descriptor = load_pointer(packet, 4);
        let length = u32::from(load16(packet, 20)).wrapping_add(u32::from(load16(packet, 22)));
        store32(packet, 36, 0);
        store32(descriptor, 0, load32(descriptor, 0) | 0x8000_0000);
        let mut flags = load32(descriptor, 0);
        let mut frame = load_pointer(descriptor, 4);
        store32(descriptor, 0, flags | 0x4000_0000);
        store32(descriptor, 0, load32(descriptor, 0) & 0xdfff_ffff);
        store32(
            descriptor,
            0,
            (load32(descriptor, 0) & 0xff00_0fff) | ((length & 0xfff) << 12),
        );
        let mut tx = load_pointer(packet, 44);
        flags = load32(tx, 0);
        store32(tx, 0, flags & !0x2000);
        if flags & 0x40000 != 0 {
            frame = frame.add(8);
        }
        store16(frame, 0, 0x00d0);
        store16(frame, 2, 0);
        memcpy(frame.add(4).cast(), destination.cast(), 6);
        memcpy(frame.add(10).cast(), source.as_ptr().cast(), source.len());
        memcpy(
            frame.add(16).cast(),
            (&raw const ieee80211_ethbroadcast).cast(),
            6,
        );
        if !key.is_null() {
            store8(frame, 1, 0x40);
            tx = load_pointer(packet, 44);
            let access_point_vif = load_pointer(ic, 20);
            store32(tx, 0, load32(tx, 0) | 1);
            let mut key_id = load8(key, 0);
            if access_point_vif == vif {
                key_id |= 0x40;
            }
            store8(tx, 16, key_id);
            let key_data = load_pointer(key, 160);
            let config = load32(key_data, 0) & 0xf;
            store32(tx, 16, (load32(tx, 16) & 0xffff_f0ff) | (config << 8));
        }
        tx = load_pointer(packet, 44);
        if load8(destination, 0) & 1 != 0 {
            store32(tx, 0, load32(tx, 0) | 0x402);
        }
        store32(tx, 0, load32(tx, 0) | 0x4010);
        store8(tx, 4, 7);
        store32(tx, 24, ptr::read_volatile(0x6003_5000usize as *const u32));
        store32(
            tx,
            16,
            (load32(tx, 16) & !0x80000) | ((interface & 1) << 19),
        );
        if tx_option != 0 {
            store32(tx, 20, 128);
        }
        store32(tx, 28, ic_get_default_sched());
        store8(tx, 12, ic_get_espnow_rate(interface));
        let mode_offset =
            (if interface == 1 { 666usize } else { 670usize }).wrapping_add(usize::from(band != 1));
        let mode_is_two = load8(ic, mode_offset) == 2;
        flags = (load32(tx, 16) & !0x40000) | (u32::from(mode_is_two) << 18);
        store32(tx, 16, flags);
        if interface == 0 {
            flags = if load8(vif, 340) == 4 {
                flags | 0x10000
            } else {
                flags & !0x10000
            };
            store32(tx, 16, flags);
        }
        if !rate_override.is_null() {
            store8(tx, 12, load32(rate_override.cast(), 4) as u8);
            if mode_is_two {
                flags = if load32(rate_override.cast(), 0) == 5 {
                    load32(tx, 16) | 0x40000
                } else {
                    load32(tx, 16) & !0x40000
                };
                store32(tx, 16, flags);
            }
        }
        ieee80211_set_tx_pti(packet.cast(), 8);
        if load8(&raw const g_wifi_menuconfig, 97) != 0
            && load32(ic, 116) == 0
            && load32(vif, 312) == 0
            && ieee80211_espnow_get_init_flag() == 0
            && ptr::read_volatile(&raw const s_random_seq_num_set) == 0
        {
            let random: RandomCallback = mem::transmute(load32(osi(), 188) as usize);
            ptr::write_volatile(&raw mut s_global_vendor_seq, random() as u16);
            ptr::write_volatile(&raw mut s_random_seq_num_set, 1);
        }
        let sequence = if node.is_null() {
            let sequence = ptr::read_volatile(&raw const s_global_vendor_seq);
            ptr::write_volatile(&raw mut s_global_vendor_seq, sequence.wrapping_add(1));
            sequence
        } else {
            let sequence = load16(node, 206);
            store16(node, 206, sequence.wrapping_add(1));
            sequence
        };
        store16(frame, 22, sequence.wrapping_shl(4));
        ptr::write(output, packet.cast());
        call_lock(88);
    }
    0
}

#[cfg(port_name = "ieee80211_recv_action_vendor_esp_now")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_recv_action_vendor_esp_now(
    _context: *mut c_void,
    header: *mut u8,
    body: *mut u8,
    end: *mut u8,
) -> i32 {
    trace_entry!(ieee80211_recv_action_vendor_esp_now);
    const RETAIL_OUI: [u8; 3] = [0x18, 0xfe, 0x34];
    const REJECT: i32 = 0x306a;
    let limit = end as usize;
    // SAFETY: the receive ABI supplies a contiguous frame ending at `end`.
    unsafe {
        if limit.wrapping_sub(body as usize) <= 14
            || memcmp(body.add(1).cast(), RETAIL_OUI.as_ptr().cast(), 3) != 0
            || (load8(header, 1) & 8 != 0
                && memcmp((&raw const avs_rx_content).cast(), body.add(4).cast(), 4) == 0)
        {
            return REJECT;
        }
        memcpy((&raw mut avs_rx_content).cast(), body.add(4).cast(), 4);
        let first = body.add(8);
        let mut element = first;
        let mut count = 0u8;
        let mut total = 0u16;
        loop {
            // Retail reads the element ID first and its length only for ID 221; with one byte
            // left it then reads the length one byte past the frame, and always rejects
            // (length + 1 >= 1 >= remaining). Rejecting before that read is the same result on
            // every input without the overread: security divergence DIV-recv_action_vendor_esp_now-1
            // (docs/c3-rust-safety.md).
            let remaining = limit.wrapping_sub(element as usize) as i32;
            if load8(element, 0) != 221 || remaining <= 1 {
                return REJECT;
            }
            let length = load8(element, 1);
            // A u8 length plus one is at most 256: no overflow, stated for the module's deny.
            if remaining <= i32::from(length).wrapping_add(1)
                || length <= 4
                || memcmp(
                    element.add(2).cast(),
                    (&raw const g_espnow_user_oui).cast(),
                    3,
                ) != 0
                || load8(element, 5) != 4
            {
                return REJECT;
            }
            total = total.wrapping_add(u16::from(length.wrapping_sub(5)));
            count = count.wrapping_add(1);
            element = element.add(usize::from(length).wrapping_add(2));
            if (limit.wrapping_sub(element as usize) as i32) <= 0 {
                break;
            }
        }
        element = (limit.wrapping_sub(limit.wrapping_sub(first as usize))) as *mut u8;
        let allocate: AllocCallback = mem::transmute(load32(osi(), 360) as usize);
        let start = allocate(usize::from(total)).cast::<u8>();
        if start.is_null() {
            return REJECT;
        }
        let mut output = start;
        loop {
            let length = load8(element, 1);
            let fragment_length = usize::from(length.wrapping_sub(5));
            output = memcpy(output.cast(), element.add(7).cast(), fragment_length).cast();
            count = count.wrapping_sub(1);
            output = output.add(fragment_length);
            element = element.add(usize::from(length).wrapping_add(2));
            if count == 0 {
                break;
            }
        }
        output = output.sub(usize::from(total));
        let mut info = [ptr::null_mut::<u8>(); 3];
        ptr::write(info.as_mut_ptr(), header.add(10));
        ptr::write(info.as_mut_ptr().add(1), header.add(4));
        ptr::write(info.as_mut_ptr().add(2), header.sub(48));
        if let Some(callback) = ptr::read_volatile(&raw const avs_cb) {
            callback(info.as_mut_ptr().cast(), output, total);
        }
        let free: FreeCallback = mem::transmute(load32(osi(), 176) as usize);
        free(output.cast());
    }
    0
}

#[cfg(port_name = "ieee80211_recv_action_vendor_spec")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_recv_action_vendor_spec(
    context: *mut c_void,
    frame: *mut u8,
    action: *mut u8,
    end: *mut u8,
) -> i32 {
    trace_entry!(ieee80211_recv_action_vendor_spec);
    // SAFETY: volatile access mirrors the externally owned callback slot.
    if unsafe { ptr::read_volatile(&raw const avs_cb) }.is_none() {
        return 0;
    }
    let mut sender = [0u8; 6];
    // SAFETY: the receive ABI supplies a complete action frame and key layout.
    unsafe {
        memcpy(
            sender.as_mut_ptr().cast(),
            frame.add(10).cast(),
            sender.len(),
        );
        if load8(frame, 1) & 0x40 != 0 {
            let key = get_iav_key_external(sender.as_ptr()).cast::<u8>();
            if !key.is_null() && load32(key, 160) != 0 {
                if load8(frame, 27) & 0x20 == 0 {
                    return 0x306a;
                }
                let low = u32::from(load8(frame, 24))
                    | (u32::from(load8(frame, 25)) << 8)
                    | (u32::from(load8(frame, 28)) << 16)
                    | (u32::from(load8(frame, 29)) << 24);
                let high = u32::from(load8(frame, 30)) | (u32::from(load8(frame, 31)) << 8);
                store32(key, 8, low);
                store32(key, 12, high);
            }
        }
        if load8(action, 13) == 4 {
            return recv_action_vendor_esp_now_external(context, frame, action, end);
        }
    }
    0
}

#[cfg(port_name = "ieee80211_send_action_vendor_spec")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_send_action_vendor_spec(
    interface: u32,
    destination: *const u8,
    payload: *const u8,
    payload_length: u32,
    tx_option: i32,
    rate_override: *const u32,
) -> i32 {
    trace_entry!(ieee80211_send_action_vendor_spec);
    let mut packet = ptr::null_mut();
    // SAFETY: arguments retain the construct/post ABI and packet ownership transfers on success.
    let status = unsafe {
        construct_action_vendor_spec_external(
            interface,
            destination,
            payload,
            payload_length,
            tx_option,
            rate_override,
            &raw mut packet,
        )
    };
    if status != 0 {
        status
    } else {
        // SAFETY: a successful construction returns an owned packet.
        unsafe { ieee80211_post_hmac_tx(packet) }
    }
}

#[cfg(port_name = "register_ieee80211_action_vendor_get_key_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn register_ieee80211_action_vendor_get_key_cb(callback: *const ()) -> i32 {
    trace_entry!(register_ieee80211_action_vendor_get_key_cb);
    if callback.is_null() {
        return -1;
    }
    // SAFETY: the registration API requires this exact callback ABI.
    unsafe {
        ptr::write_volatile(
            &raw mut get_key_cb,
            Some(mem::transmute::<*const (), GetKeyCallback>(callback)),
        )
    };
    0
}

#[cfg(port_name = "register_ieee80211_action_vendor_spec_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn register_ieee80211_action_vendor_spec_cb(callback: *const ()) -> i32 {
    trace_entry!(register_ieee80211_action_vendor_spec_cb);
    if callback.is_null() {
        return -1;
    }
    // SAFETY: the registration API requires this exact callback ABI.
    unsafe {
        ptr::write_volatile(
            &raw mut avs_cb,
            Some(mem::transmute::<*const (), VendorCallback>(callback)),
        )
    };
    0
}

#[cfg(port_name = "unregister_ieee80211_action_vendor_get_key_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn unregister_ieee80211_action_vendor_get_key_cb() {
    trace_entry!(unregister_ieee80211_action_vendor_get_key_cb);
    // SAFETY: this clears the externally owned callback slot.
    unsafe { ptr::write_volatile(&raw mut get_key_cb, None) };
}

#[cfg(port_name = "unregister_ieee80211_action_vendor_spec_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn unregister_ieee80211_action_vendor_spec_cb() {
    trace_entry!(unregister_ieee80211_action_vendor_spec_cb);
    // SAFETY: this clears the externally owned callback slot.
    unsafe { ptr::write_volatile(&raw mut avs_cb, None) };
}
