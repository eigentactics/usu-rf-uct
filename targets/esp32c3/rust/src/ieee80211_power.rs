// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! SoftAP power-save queue primitives over pinned byte layouts.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::ptr;

unsafe extern "C" {
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static mut g_wifi_nvs: *mut u8;
    static mut g_hmac_cnt: u8;
    #[link_name = "ieee80211_psq_take_head"]
    fn ieee80211_psq_take_head_external(queue: *mut u8) -> *mut u8;
    fn ic_ebuf_recycle_tx(packet: *mut u8);
    fn ieee80211_set_tim(node: *mut u8, set: i32) -> i32;
    fn chm_is_at_home_channel() -> i32;
    fn ic_tx_pkt(packet: *mut u8) -> i32;
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    // SAFETY: callers establish a readable retail layout at this field.
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn store32(base: *mut u8, offset: usize, value: u32) {
    // SAFETY: callers establish a writable retail layout at this field.
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[cfg(port_name = "ieee80211_psq_cleanup")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_psq_cleanup() {
    trace_entry!(ieee80211_psq_cleanup);
}

#[cfg(port_name = "ieee80211_psq_find_max_bss")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_psq_find_max_bss() -> *mut u8 {
    trace_entry!(ieee80211_psq_find_max_bss);
    // SAFETY: the AP node table and NVS count use pinned layouts.
    unsafe {
        let count = u32::from(ptr::read(ptr::read(&raw const g_wifi_nvs).add(0x3f6)));
        let ap = load32((&raw const g_ic).cast::<u8>(), 0x14);
        let mut slot = ap.wrapping_add(0xf0);
        let mut best = ptr::null_mut();
        let mut maximum = 0i32;
        let mut index = 1u32;
        while index <= count {
            let entry = slot.wrapping_add(if index > 10 { 0x118 } else { 0 });
            let node = load32(entry as *const u8, 0);
            if node != 0 {
                let depth = load32(node as *const u8, 0x108) as i32;
                if depth > maximum {
                    maximum = depth;
                    best = node as *mut u8;
                }
            }
            slot = slot.wrapping_add(4);
            index = index.wrapping_add(1);
        }
        best
    }
}

#[cfg(port_name = "ieee80211_psq_take_head")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_psq_take_head(queue: *mut u8) -> *mut u8 {
    trace_entry!(ieee80211_psq_take_head);
    // SAFETY: queue, packet, and AP counters use pinned layouts.
    unsafe {
        let ap = load32((&raw const g_ic).cast::<u8>(), 0x14) as *mut u8;
        let head = load32(queue, 0x10) as *mut u8;
        let tail = load32(queue, 0x14) as *mut u8;
        if tail == head {
            store32(queue, 0x14, 0);
            store32(queue, 0x10, 0);
            if head.is_null() {
                return head;
            }
        } else {
            let next = load32(head, 0x28);
            store32(queue, 0x10, next);
            store32(head, 0x28, 0);
        }
        store32(queue, 0x18, load32(queue, 0x18).wrapping_sub(1));
        store32(queue, 0, load32(queue, 0).wrapping_sub(1));
        store32(ap, 0x124, load32(ap, 0x124).wrapping_sub(1));
        head
    }
}

#[cfg(port_name = "ieee80211_psq_take_tail")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_psq_take_tail(queue: *mut u8) -> *mut u8 {
    trace_entry!(ieee80211_psq_take_tail);
    // SAFETY: queue, packet, and AP counters use pinned layouts.
    unsafe {
        let ap = load32((&raw const g_ic).cast::<u8>(), 0x14) as *mut u8;
        let tail = load32(queue, 0x14) as *mut u8;
        let mut cursor = load32(queue, 0x10) as *mut u8;
        if cursor == tail {
            store32(queue, 0x14, 0);
            store32(queue, 0x10, 0);
        } else {
            let mut previous;
            loop {
                previous = cursor;
                cursor = load32(previous, 0x28) as *mut u8;
                if cursor == tail {
                    break;
                }
            }
            store32(queue, 0x14, previous as usize as u32);
            store32(previous, 0x28, 0);
        }
        if !tail.is_null() {
            store32(queue, 0x18, load32(queue, 0x18).wrapping_sub(1));
            store32(queue, 0, load32(queue, 0).wrapping_sub(1));
            store32(ap, 0x124, load32(ap, 0x124).wrapping_sub(1));
        }
        tail
    }
}

#[cfg(port_name = "ieee80211_psq_drop_one_pkt")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_psq_drop_one_pkt(node: *mut u8) {
    trace_entry!(ieee80211_psq_drop_one_pkt);
    // SAFETY: node, queue, AP statistics, and global counters use pinned layouts.
    unsafe {
        let ap = load32((&raw const g_ic).cast::<u8>(), 0x14) as *mut u8;
        let packet = ieee80211_psq_take_head_external(node.add(0x108));
        if packet.is_null() {
            return;
        }
        ic_ebuf_recycle_tx(packet);
        store32(node, 0x114, load32(node, 0x114).wrapping_add(1));
        store32(ap, 0x12c, load32(ap, 0x12c).wrapping_add(1));
        if load32(node, 0x108).wrapping_add(load32(node, 0x10c)) == 0 {
            let _ = ieee80211_set_tim(node, 0);
        }
        let counter = (&raw mut g_hmac_cnt).add(52).cast::<u16>();
        ptr::write_unaligned(counter, ptr::read_unaligned(counter).wrapping_add(1));
    }
}

#[cfg(port_name = "ieee80211_psq_send_one_pkt")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_psq_send_one_pkt(node: *mut u8) {
    trace_entry!(ieee80211_psq_send_one_pkt);
    // SAFETY: node, queue, AP statistics, pending queue, and counters use pinned layouts.
    unsafe {
        let ap = load32((&raw const g_ic).cast::<u8>(), 0x14) as *mut u8;
        let packet = ieee80211_psq_take_head_external(node.add(0x108));
        if packet.is_null() {
            return;
        }
        if chm_is_at_home_channel() != 0 {
            let _ = ic_tx_pkt(packet);
            let counter = (&raw mut g_hmac_cnt).add(50).cast::<u16>();
            ptr::write_unaligned(counter, ptr::read_unaligned(counter).wrapping_add(1));
        } else {
            let tail_slot = (&raw mut g_ic).cast::<u8>().add(0x1a8);
            let old_tail = load32(tail_slot, 0) as *mut u8;
            store32(packet, 0x28, 0);
            store32(old_tail, 0, packet as usize as u32);
            store32(tail_slot, 0, packet.add(0x28) as usize as u32);
        }
        store32(node, 0x10c, load32(node, 0x10c).wrapping_add(1));
        store32(ap, 0x128, load32(ap, 0x128).wrapping_add(1));
    }
}
