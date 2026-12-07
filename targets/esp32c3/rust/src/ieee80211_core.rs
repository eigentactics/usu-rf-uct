// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Core net80211 callbacks, SA Query helpers, and SoftAP interface lifetime.

#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, mem, ptr};

unsafe extern "C" {
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static mut g_wifi_nvs: *mut u8;
    static mut g_osi_funcs_p: *mut u8;
    static mut g_wifi_global_lock: *mut c_void;

    fn memset(destination: *mut c_void, value: i32, count: usize) -> *mut c_void;
    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
    fn wifi_log(first: u32, module: u32, level: u32, format: *const u8, ...);
    #[link_name = "ieee80211_get_tx_info_from_eb"]
    fn get_tx_info_external(buffer: *mut u8, info: *mut u8);
    fn ieee80211_send_action(
        node: *mut u8,
        category: i32,
        action: i32,
        argument: *mut c_void,
    ) -> i32;
    #[link_name = "ieee80211_send_sa_query"]
    fn send_sa_query_external(node: *mut u8, action: u8, transaction: u16) -> i32;
    fn ieee80211_get_robustmgtframe(
        body: *mut *mut u8,
        header: u32,
        payload: u32,
        node: *mut u8,
    ) -> *mut u8;
    fn ieee80211_set_tx_desc(node: *mut u8, frame: *mut u8, kind: u32, fourth: u32, fifth: u32);
    fn ieee80211_mgmt_output(node: *mut u8, frame: *mut u8, subtype: u32) -> i32;
    fn chm_get_current_band() -> i32;
    fn ieee80211_phy_init(interface: *mut u8, band: u32, mode: u32) -> i32;
    fn ieee80211_ht_attach(interface: *mut u8);
    fn ap_rx_cb();
    fn ic_register_rx_cb(callback: *const (), interface: i32);
    fn ieee80211_setup_pmf();
    fn ic_set_interface(interface: i32, pointer: *mut u8);
    fn ieee80211_ht_deattach(interface: *mut u8);
    fn ftm_responder_cleanup();
    fn ieee80211_free_beacon_eb();
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_unaligned(base.add(offset).cast::<u32>()) }
}

#[inline(always)]
unsafe fn store32(base: *mut u8, offset: usize, value: u32) {
    unsafe { ptr::write_unaligned(base.add(offset).cast::<u32>(), value) };
}

#[inline(always)]
unsafe fn osi() -> *mut u8 {
    unsafe { ptr::read(&raw const g_osi_funcs_p) }
}

unsafe fn osi_one(offset: usize, value: *mut c_void) {
    let raw = unsafe { ptr::read(osi().add(offset).cast::<u32>()) };
    let callback: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(raw as usize) };
    unsafe { callback(value) };
}

unsafe fn zalloc(size: usize) -> *mut u8 {
    let raw = unsafe { ptr::read(osi().add(372).cast::<u32>()) };
    let callback: unsafe extern "C" fn(usize) -> *mut u8 = unsafe { mem::transmute(raw as usize) };
    unsafe { callback(size) }
}

#[cfg(port_name = "ieee80211_freedom_inside_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_freedom_inside_cb(buffer: *mut u8) {
    trace_entry!(ieee80211_freedom_inside_cb);
    let mut info = [0u32; 7];
    unsafe { memset(info.as_mut_ptr().cast(), 0, 28) };
    let raw = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x1c0) };
    if raw != 0 {
        unsafe { get_tx_info_external(buffer, info.as_mut_ptr().cast()) };
        let callback: unsafe extern "C" fn(*mut u8) = unsafe { mem::transmute(raw as usize) };
        unsafe { callback(info.as_mut_ptr().cast()) };
    }
}

#[cfg(port_name = "ieee80211_get_tx_info_from_eb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_get_tx_info_from_eb(buffer: *const u8, info: *mut u8) {
    trace_entry!(ieee80211_get_tx_info_from_eb);
    let txdesc = unsafe { load32(buffer, 0x2c) as usize as *const u8 };
    let control = unsafe { load32(txdesc, 0x10) };
    unsafe {
        store32(info, 8, (control >> 19) & 1);
        ptr::write(
            info.add(0x10),
            ptr::read_unaligned(buffer.add(0x16).cast::<u16>()).wrapping_sub(4) as u8,
        );
        store32(info, 0x18, u32::from(ptr::read(txdesc.add(0x13)) != 1));
    }
    let desc = unsafe { load32(buffer, 4) as usize as *const u8 };
    let mut frame = unsafe { load32(desc, 4) as usize as *mut u8 };
    unsafe {
        store32(info, 0x0c, frame as usize as u32);
        store32(info, 0x14, u32::from(ptr::read(txdesc.add(0x0c))));
    }
    if unsafe { load32(txdesc, 0) } & 0x0004_0000 != 0 {
        frame = unsafe { frame.add(8) };
    }
    unsafe {
        store32(info, 0, frame.add(4) as usize as u32);
        store32(info, 4, frame.add(10) as usize as u32);
    }
}

#[inline(always)]
unsafe fn sa_allowed(node: *const u8) -> bool {
    unsafe { ptr::read(node.add(0x2fb)) != 0 && load32(node, 0x0c) & 1 != 0 }
}

#[cfg(port_name = "ieee80211_recv_sa_query_req")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_recv_sa_query_req(
    node: *mut u8,
    _first: *const u8,
    body: *const u8,
    _third: *const u8,
) -> i32 {
    trace_entry!(ieee80211_recv_sa_query_req);
    if !unsafe { sa_allowed(node) } {
        return -1;
    }
    unsafe { ieee80211_send_action(node, 8, 1, body.add(2).cast_mut().cast()) }
}

#[cfg(port_name = "ieee80211_send_sa_query_req")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_send_sa_query_req(
    node: *mut u8,
    _first: i32,
    _second: i32,
    transaction: *const u16,
) -> i32 {
    trace_entry!(ieee80211_send_sa_query_req);
    if !unsafe { sa_allowed(node) } {
        return -1;
    }
    unsafe { send_sa_query_external(node, 0, ptr::read_unaligned(transaction)) }
}

#[cfg(port_name = "ieee80211_send_sa_query_resp")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_send_sa_query_resp(
    node: *mut u8,
    _first: i32,
    _second: i32,
    transaction: *const u8,
) -> i32 {
    trace_entry!(ieee80211_send_sa_query_resp);
    if !unsafe { sa_allowed(node) } {
        return -1;
    }
    unsafe {
        send_sa_query_external(
            node,
            1,
            u16::from(ptr::read(transaction)) | (u16::from(ptr::read(transaction.add(1))) << 8),
        )
    }
}

#[cfg(port_name = "ieee80211_send_sa_query")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_send_sa_query(
    node: *mut u8,
    action: u8,
    transaction: u16,
) -> i32 {
    trace_entry!(ieee80211_send_sa_query);
    let mut body = ptr::null_mut();
    let frame = unsafe { ieee80211_get_robustmgtframe(&raw mut body, 24, 4, node) };
    if frame.is_null() {
        unsafe { wifi_log(1, 64, 1, c"Mem alloc fail for SA Query".as_ptr()) };
        return 1;
    }
    let metadata = unsafe { load32(frame, 0x2c) as usize as *mut u8 };
    unsafe {
        store32(metadata, 0, load32(metadata, 0) | 1);
        ptr::write_unaligned(frame.add(0x14).cast::<u16>(), 24);
        ptr::write(body, 8);
        ptr::write(body.add(1), action);
        ptr::write(body.add(2), transaction as u8);
        ptr::write(body.add(3), (transaction >> 8) as u8);
        ptr::write_unaligned(frame.add(0x16).cast::<u16>(), 4);
        ieee80211_set_tx_desc(node, frame, 7, 0, 0);
    }
    let result = unsafe { ieee80211_mgmt_output(node, frame, 0xd0) };
    if result == 0 {
        let value =
            unsafe { u32::from(ptr::read(body.add(2))) | (u32::from(ptr::read(body.add(3))) << 8) };
        let kind = if action == 0 {
            c"req".as_ptr()
        } else {
            c"resp".as_ptr()
        };
        unsafe {
            wifi_log(
                1,
                64,
                3,
                c"Send SA Query %s with transaction id %x".as_ptr(),
                kind,
                value,
            )
        };
    }
    result
}

#[cfg(port_name = "wifi_create_softap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_create_softap() -> i32 {
    trace_entry!(wifi_create_softap);
    let ap_slot = unsafe { (&raw mut g_ic).cast::<u8>().add(20) };
    let mut ap = unsafe { load32((&raw const g_ic).cast::<u8>(), 20) as usize as *mut u8 };
    if ap.is_null() {
        ap = unsafe { zalloc(580) };
        if ap.is_null() {
            return 0x101;
        }
        let nvs = unsafe { ptr::read(&raw const g_wifi_nvs) };
        let setting = unsafe { ptr::read(nvs.add(1018)) };
        unsafe {
            store32(ap, 0x138, 1);
            store32(ap_slot, 0, ap as usize as u32);
            ptr::write((&raw mut g_ic).cast::<u8>().add(0x2a2), setting);
            ptr::write(ap.add(0x154), setting);
            ptr::write_unaligned(
                ap.add(0x226).cast::<u16>(),
                ptr::read_unaligned(nvs.add(1346).cast::<u16>()),
            );
            store32(ap, 0xec, zalloc(1008) as usize as u32);
        }
        let band = unsafe { chm_get_current_band() };
        unsafe {
            ptr::write(
                (&raw mut g_ic).cast::<u8>().add(0x29a),
                ptr::read(nvs.add(1019)),
            )
        };
        let mode =
            unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(if band == 1 { 0x2a2 } else { 0x2a3 })) };
        let node = unsafe { load32(ap, 0xec) as usize as *mut u8 };
        if node.is_null() {
            unsafe {
                osi_one(176, ap.cast());
                store32(ap_slot, 0, 0);
            }
            return 0x101;
        }
        static BROADCAST: [u8; 6] = [0xff; 6];
        unsafe {
            memcpy(node.add(4).cast(), BROADCAST.as_ptr().cast(), 6);
            store32(node, 0, ap as usize as u32);
        }
        let _ = unsafe { ieee80211_phy_init(ap, band as u8 as u32, u32::from(mode)) };
        if mode == 3 {
            unsafe { ieee80211_ht_attach(ap) };
        }
        unsafe {
            ic_register_rx_cb(ap_rx_cb as *const (), 1);
            ieee80211_setup_pmf();
        }
    }
    unsafe { ic_set_interface(1, ap) };
    0
}

#[cfg(port_name = "wifi_destroy_softap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_destroy_softap() {
    trace_entry!(wifi_destroy_softap);
    let ap = unsafe { load32((&raw const g_ic).cast::<u8>(), 20) as usize as *mut u8 };
    if !ap.is_null() {
        if unsafe { ptr::read(ap.add(0x154)) } == 3 {
            unsafe { ieee80211_ht_deattach(ap) };
        }
        unsafe { ftm_responder_cleanup() };
        let lock = unsafe { ptr::read(&raw const g_wifi_global_lock) };
        unsafe {
            osi_one(84, lock);
            store32((&raw mut g_ic).cast::<u8>().add(20), 0, 0);
            osi_one(88, lock);
            osi_one(176, (load32(ap, 0xec) as usize as *mut u8).cast());
            osi_one(176, ap.cast());
            ic_register_rx_cb(ptr::null(), 1);
        }
    }
    unsafe {
        ic_set_interface(1, (load32((&raw const g_ic).cast::<u8>(), 20) as usize as *mut u8));
        ieee80211_free_beacon_eb();
    }
}
