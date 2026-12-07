// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! SoftAP callbacks and lifecycle helpers with byte-oriented pinned-ABI access.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, mem, ptr};

type UnaryCallback = unsafe extern "C" fn(*mut c_void);
type TimerSetCallback = unsafe extern "C" fn(*mut c_void, *const c_void, *mut c_void);
type TimerArmCallback = unsafe extern "C" fn(*mut c_void, u32, i32);
type HostapInputCallback =
    unsafe extern "C" fn(*mut c_void, *mut c_void, *mut c_void, *mut c_void, i32) -> i32;
type ApReceiveCallback = unsafe extern "C" fn(*mut u8, u16, *mut u8);
type MeshReceiveCallback = unsafe extern "C" fn(i32, *mut u8, u16, *mut u8, u16);

unsafe extern "C" {
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static mut g_wifi_nvs: *mut u8;
    static g_osi_funcs_p: *const u8;
    static net80211_funcs: *const u8;
    static mut beacon_send_start_flag: u8;
    static TmpSTAAPCloseAP: u8;
    static mut BcnIntvl: u32;
    static mut beacon_timer: u8;
    static mut g_beacon_dtim_send_mc: u8;
    static g_mesh_init_ps_type: u32;
    static g_mesh_is_root: u8;
    static mut mac_list_lock: *mut c_void;
    static mut g_deauth_mac_list: u8;
    static mut g_sa_query_mac_list: u8;
    static mut g_auth_mac_list: u8;
    static mut g_assoc_mac_list: u8;
    static mut ap_rxcb: *mut c_void;
    static mut mesh_rxcb: *mut c_void;
    static mut g_beacon_eb_allocated: u8;
    static mut g_beacon_eb: [*mut u8; 2];
    static mut g_beacon_idx: u8;
    static mut tim_offset: u8;

    fn ieee80211_timer_process(group: u32, event: u32, argument: *mut c_void);
    #[link_name = "hostap_handle_timer"]
    fn hostap_handle_timer_external(argument: *mut c_void);
    #[link_name = "ieee80211_hostapd_beacon_txcb"]
    fn hostapd_beacon_txcb_external();
    #[link_name = "ieee80211_hostapd_ps_txcb"]
    fn hostapd_ps_txcb_external(packet: *mut u8);
    #[link_name = "ieee80211_hostap_send_beacon"]
    fn hostap_send_beacon_external(argument: *mut c_void);
    #[link_name = "ap_sa_query_timeout"]
    fn ap_sa_query_timeout_external(argument: *mut c_void);
    #[link_name = "ap_try_sa_query"]
    fn ap_try_sa_query_external(argument: *mut c_void);
    fn ic_get_next_tbtt() -> u32;
    fn ieee80211_sta_is_connected() -> i32;
    fn pm_is_open() -> i32;
    fn pwrsave_flushq(queue: *mut c_void, mode: u32);
    fn wifi_log(level: u32, module: u32, severity: u32, format: *const u8, ...);
    #[link_name = "free_mac_info"]
    fn free_mac_info_external(info: *mut c_void);
    fn cnx_node_search(address: *const u8) -> *mut u8;
    fn ieee80211_pwrsave_txcb(node: *mut u8, packet: *mut u8);
    fn wifi_softap_max_support_num() -> i32;
    fn ic_del_key(index: i32);
    fn memcmp(first: *const c_void, second: *const c_void, count: usize) -> i32;
    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
    fn ieee80211_output(interface: u32, data: *mut c_void, length: u32);
    fn ic_ebuf_recycle_rx(packet: *mut u8);
    fn cnx_node_alloc(address: *const u8) -> *mut u8;
    fn ieee80211_send_deauth_no_bss(node: *mut c_void, address: *const u8, reason: u32);
    fn ieee80211_psq_init(queue: *mut c_void, ignored: u32);
    #[link_name = "hostap_delete_ptk"]
    fn hostap_delete_ptk_external();
    fn wifi_get_macaddr(interface: u32, address: *mut u8) -> i32;
    fn ieee80211_gpsq_init(queue: *mut c_void);
    fn ic_register_tx_cb(callback: *const c_void, slot: u32, argument: u32);
    fn ieee80211_beacon_alloc(node: *mut c_void, offsets: *mut u8) -> *mut u8;
    fn ic_reset_tbtt();
    fn ftm_responder_cleanup();
    fn ieee80211_send_mgmt(node: *mut c_void, subtype: u32, reason: u32) -> i32;
    fn cnx_node_leave(node: *mut c_void);
    fn ieee80211_empty_txq(interface: u32);
    #[link_name = "clear_mac_queue"]
    fn clear_mac_queue_external(queue: u32);
    fn hal_disable_softap_tsf();
    fn ic_disable_crypto(interface: u32, espnow: u32);
    fn ic_del_key_all(interface: u32, mask: u32);
    fn clear_ic_key(index: u32);
    fn ic_set_vif(a0: u32, a1: u32, a2: u32, a3: u32, a4: u32, a5: u32);
    fn wifi_event_post(event: u32, data: *mut c_void, length: u32);
    fn cnx_node_is_existing(node: *mut c_void) -> i32;
    fn ap_sa_query_timeout_process(node: *mut u8);
    fn ieee80211_send_action(node: *mut c_void, category: u32, action: u32, data: *mut c_void);
}

#[cfg(port_name = "wifi_softap_cur_max_ap_bss_num")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_softap_cur_max_ap_bss_num() -> u32 {
    trace_entry!(wifi_softap_cur_max_ap_bss_num);
    // SAFETY: g_wifi_nvs points to the pinned NVS layout; ap_max_conn is +0x3f6.
    u32::from(unsafe { ptr::read(ptr::read(&raw const g_wifi_nvs).add(0x3f6)) }).wrapping_add(1)
}

#[inline(always)]
unsafe fn load8(base: *const u8, offset: usize) -> u8 {
    // SAFETY: callers establish a readable pinned-ABI byte.
    unsafe { ptr::read_volatile(base.add(offset)) }
}

#[inline(always)]
unsafe fn load16(base: *const u8, offset: usize) -> u16 {
    // SAFETY: callers establish a readable pinned-ABI halfword.
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    // SAFETY: callers establish a readable pinned-ABI word.
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn pointer(base: *const u8, offset: usize) -> *mut u8 {
    // SAFETY: the pinned RV32 slot contains a 32-bit pointer.
    unsafe { load32(base, offset) as usize as *mut u8 }
}

#[inline(always)]
unsafe fn store8(base: *mut u8, offset: usize, value: u8) {
    // SAFETY: callers establish a writable pinned-ABI byte.
    unsafe { ptr::write_volatile(base.add(offset), value) };
}

#[inline(always)]
unsafe fn store16(base: *mut u8, offset: usize, value: u16) {
    // SAFETY: callers establish a writable pinned-ABI halfword.
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
unsafe fn store32(base: *mut u8, offset: usize, value: u32) {
    // SAFETY: callers establish a writable pinned-ABI word.
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
unsafe fn osi() -> *const u8 {
    // SAFETY: the Wi-Fi runtime initializes the OSI callback table first.
    unsafe { ptr::read_volatile(&raw const g_osi_funcs_p) }
}

#[inline(always)]
unsafe fn netfuncs() -> *const u8 {
    // SAFETY: the Wi-Fi runtime publishes the callback table before starting an interface.
    unsafe { ptr::read_volatile(&raw const net80211_funcs) }
}

#[inline(always)]
unsafe fn callback<T: Copy>(table: *const u8, offset: usize) -> T {
    // SAFETY: every caller chooses T to match the ABI of the selected callback slot.
    unsafe { mem::transmute_copy(&load32(table, offset)) }
}

#[inline(always)]
unsafe fn timer_stop(timer: *mut u8) {
    // SAFETY: offsets 228 and 232 are the pinned timer disarm/done callbacks.
    let disarm: UnaryCallback = unsafe { callback(osi(), 228) };
    // SAFETY: as above.
    let done: UnaryCallback = unsafe { callback(osi(), 232) };
    // SAFETY: the node owns a live timer object.
    unsafe {
        disarm(timer.cast());
        done(timer.cast());
    }
}

#[cfg(port_name = "ieee80211_hostap_send_beacon")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_hostap_send_beacon(argument: *mut c_void) {
    trace_entry!(ieee80211_hostap_send_beacon);
    // SAFETY: fixed timer-dispatch ABI.
    unsafe { ieee80211_timer_process(7, 9, argument) };
}

#[cfg(port_name = "hostap_handle_timer")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hostap_handle_timer(argument: *mut c_void) {
    trace_entry!(hostap_handle_timer);
    // SAFETY: fixed timer-dispatch ABI.
    unsafe { ieee80211_timer_process(7, 12, argument) };
}

#[cfg(port_name = "ap_try_sa_query")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ap_try_sa_query(argument: *mut c_void) {
    trace_entry!(ap_try_sa_query);
    // SAFETY: fixed timer-dispatch ABI.
    unsafe { ieee80211_timer_process(7, 23, argument) };
}

#[cfg(port_name = "ap_sa_query_timeout")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ap_sa_query_timeout(argument: *mut c_void) {
    trace_entry!(ap_sa_query_timeout);
    // SAFETY: fixed timer-dispatch ABI.
    unsafe { ieee80211_timer_process(7, 24, argument) };
}

#[cfg(port_name = "free_mac_info")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn free_mac_info(info: *mut c_void) {
    trace_entry!(free_mac_info);
    if info.is_null() {
        const MESSAGE: &[u8] = b"freed mac is NULL\0";
        // SAFETY: fixed variadic logger ABI and static NUL-terminated string.
        unsafe { wifi_log(1, 8, 4, MESSAGE.as_ptr()) };
        return;
    }
    // SAFETY: slot 176 is the pinned allocator free callback.
    let release: UnaryCallback = unsafe { callback(osi(), 176) };
    // SAFETY: the list node came from the matching allocator.
    unsafe { release(info) };
}

#[cfg(port_name = "clear_mac_queue")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn clear_mac_queue(queue_id: u32) {
    trace_entry!(clear_mac_queue);
    const MESSAGE: &[u8] = b"clear deauth mac list\0";
    // SAFETY: fixed variadic logger ABI and static NUL-terminated string.
    unsafe { wifi_log(1, 8, 4, MESSAGE.as_ptr()) };
    // SAFETY: externally owned lock slot.
    let lock = unsafe { ptr::read_volatile(&raw const mac_list_lock) };
    if lock.is_null() {
        return;
    }
    let queue = match queue_id {
        0 => &raw mut g_deauth_mac_list,
        1 => &raw mut g_sa_query_mac_list,
        2 => &raw mut g_auth_mac_list,
        3 => &raw mut g_assoc_mac_list,
        _ => return,
    };
    // SAFETY: offsets 84/88 are the pinned lock/unlock callbacks.
    let acquire: UnaryCallback = unsafe { callback(osi(), 84) };
    // SAFETY: as above.
    let release: UnaryCallback = unsafe { callback(osi(), 88) };
    // SAFETY: the queue is a three-word intrusive list protected by this lock.
    unsafe {
        acquire(lock);
        while load32(queue, 0) != 0 {
            let node = pointer(queue, 0);
            let next = load32(node, 0);
            store32(queue, 0, next);
            if next == 0 {
                store32(queue, 4, queue as usize as u32);
            }
            free_mac_info_external(node.cast());
        }
        store32(queue, 8, 0);
        release(lock);
    }
}

#[cfg(port_name = "ieee80211_hostapd_ps_txcb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_hostapd_ps_txcb(packet: *mut u8) {
    trace_entry!(ieee80211_hostapd_ps_txcb);
    // SAFETY: g_ic.ap_vif is an externally initialized RV32 pointer slot.
    if packet.is_null() || unsafe { pointer((&raw const g_ic).cast::<u8>(), 0x14) }.is_null() {
        return;
    }
    // SAFETY: the packet, descriptor, frame, and metadata follow pinned layouts.
    unsafe {
        let descriptor = pointer(packet, 4);
        let frame = pointer(descriptor, 4);
        let metadata = pointer(packet, 44);
        let address_offset = if load32(metadata, 0) & 0x0004_0000 != 0 {
            12
        } else {
            4
        };
        let node = cnx_node_search(frame.add(address_offset));
        if !node.is_null() {
            ieee80211_pwrsave_txcb(node, packet);
        }
    }
}

#[cfg(port_name = "hostap_delete_ptk")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hostap_delete_ptk() {
    trace_entry!(hostap_delete_ptk);
    // SAFETY: NVS is initialized and byte 0x3f6 is ap_max_conn.
    let configured = i32::from(unsafe {
        load8(
            ptr::read_volatile(&raw const g_wifi_nvs).cast_const(),
            0x3f6,
        )
    });
    // SAFETY: fixed runtime query ABI.
    let count = if unsafe { wifi_softap_max_support_num() } < configured {
        // SAFETY: retail performs the query again on the limiting branch.
        unsafe { wifi_softap_max_support_num() }
    } else {
        configured
    };
    let mut index = 0i32;
    while index < count {
        // SAFETY: hardware PTK slots begin at eight.
        unsafe { ic_del_key(index.wrapping_add(8)) };
        index = index.wrapping_add(1);
    }
}

#[cfg(port_name = "hostap_deliver_data")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hostap_deliver_data(_context: *mut c_void, packet: *mut u8) {
    trace_entry!(hostap_deliver_data);
    if packet.is_null() {
        return;
    }
    // SAFETY: all packet and global slots below use pinned byte offsets.
    unsafe {
        if load32((&raw const g_ic).cast::<u8>(), 0x74) != 0 && load32(packet, 0x1c) & 0x1_0000 != 0 {
            let raw = ptr::read_volatile(&raw const mesh_rxcb);
            if !raw.is_null() {
                let receive: MeshReceiveCallback = mem::transmute(raw);
                let data = pointer(pointer(packet, 4), 4);
                receive(
                    1,
                    data,
                    load16(packet, 0x16),
                    data.add(6),
                    load16(packet, 0x1c),
                );
            }
            ic_ebuf_recycle_rx(packet);
            return;
        }
        let raw = ptr::read_volatile(&raw const ap_rxcb);
        if raw.is_null() {
            ic_ebuf_recycle_rx(packet);
            return;
        }
        let data = pointer(pointer(packet, 4), 4);
        if load8(data, 0) & 1 != 0
            || memcmp(data.cast(), (&raw const g_ic).cast::<u8>().add(0x208).cast(), 6) != 0
        {
            ieee80211_output(1, data.cast(), u32::from(load16(packet, 0x16)));
        }
        let data = pointer(pointer(packet, 4), 4);
        let receive: ApReceiveCallback = mem::transmute(raw);
        receive(data, load16(packet, 0x16), packet);
    }
}

#[cfg(port_name = "ieee80211_hostapd_data_txcb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_hostapd_data_txcb(packet: *mut u8) {
    trace_entry!(ieee80211_hostapd_data_txcb);
    // SAFETY: fixed global and packet layouts.
    unsafe {
        if packet.is_null()
            || pointer((&raw const g_ic).cast::<u8>(), 0x14).is_null()
            || load32((&raw const g_ic).cast::<u8>(), 0x74) == 0
        {
            return;
        }
        let frame = pointer(pointer(packet, 4), 4);
        let node = cnx_node_search(frame.add(4));
        if node.is_null() || (load16(node, 0x26) == 0 && load32(node, 0x0c) & 0x2_0000 != 0) {
            return;
        }
        let status = pointer(packet, 44);
        if load8(status, 19) == 1 {
            store32(
                node,
                0x150,
                ptr::read_volatile(0x6003_5000usize as *const u32),
            );
        }
    }
}

#[cfg(port_name = "ap_rx_cb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ap_rx_cb(a0: *mut c_void, a1: *mut c_void, a2: *mut c_void) -> i32 {
    trace_entry!(ap_rx_cb);
    // SAFETY: +0x84 is hostap_input in net80211_funcs and +0x14 is g_ic.ap_vif.
    let receive: HostapInputCallback = unsafe { callback(netfuncs(), 0x84) };
    // SAFETY: callback and interface are initialized by the radio runtime.
    unsafe { receive(pointer((&raw const g_ic).cast::<u8>(), 0x14).cast(), a0, a1, a2, 0) }
}

#[cfg(port_name = "create_new_bss_for_sa_query_failed_sta")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn create_new_bss_for_sa_query_failed_sta(address: *const u8) {
    trace_entry!(create_new_bss_for_sa_query_failed_sta);
    // SAFETY: pinned g_ic SoftAP slot and node allocation ABI.
    unsafe {
        let ap = pointer((&raw const g_ic).cast::<u8>(), 0x14);
        let node = cnx_node_alloc(address);
        if node.is_null() {
            const MESSAGE: &[u8] = b"max connection, deauth!\0";
            wifi_log(1, 4, 1, MESSAGE.as_ptr());
            ieee80211_send_deauth_no_bss(pointer(ap, 0xec).cast(), address, 5);
            return;
        }
        store8(node, 0x136, 1);
        store32(
            node,
            0x150,
            ptr::read_volatile(0x6003_5000usize as *const u32),
        );
        store8(node, 0x2f9, 0);
        memcpy(node.add(4).cast(), address.cast(), 6);
        ieee80211_psq_init(node.add(0x108).cast(), 0);
        let timer = node.add(0x13c);
        timer_stop(timer);
        let setfn: TimerSetCallback = callback(osi(), 236);
        let arm: TimerArmCallback = callback(osi(), 224);
        setfn(
            timer.cast(),
            hostap_handle_timer_external as *const c_void,
            node.cast(),
        );
        arm(timer.cast(), 2000, 1);
        store32(node, 0x0c, load32(node, 0x0c) | 0x0002_0020);
    }
}

#[cfg(port_name = "ieee80211_hostapd_beacon_txcb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_hostapd_beacon_txcb() {
    trace_entry!(ieee80211_hostapd_beacon_txcb);
    // SAFETY: all global state and callback slots below are fixed by the pinned ABI.
    unsafe {
        let old = ptr::read_volatile(&raw const beacon_send_start_flag);
        ptr::write_volatile(&raw mut beacon_send_start_flag, old & 0xfe);
        let closing = ptr::read_volatile(&raw const TmpSTAAPCloseAP);
        let ap = pointer((&raw const g_ic).cast::<u8>(), 0x14);
        if closing != 0 {
            if old & 2 != 0 {
                ptr::write_volatile(&raw mut beacon_send_start_flag, old & 0xfc);
                let raw = load32(netfuncs(), 200);
                if raw != 0 {
                    let complete: unsafe extern "C" fn() = mem::transmute(raw as usize);
                    complete();
                }
            }
        } else if !(load32((&raw const g_ic).cast::<u8>(), 0x74) != 0
            && ptr::read_volatile(&raw const g_mesh_init_ps_type) != 0
            && ieee80211_sta_is_connected() != 0
            && ptr::read_volatile(&raw const g_mesh_is_root) == 0
            && pm_is_open() != 0)
        {
            let next = ic_get_next_tbtt();
            ptr::write_volatile(&raw mut BcnIntvl, next);
            let disarm: UnaryCallback = callback(osi(), 228);
            let arm: TimerArmCallback = callback(osi(), 224);
            disarm((&raw mut beacon_timer).cast());
            arm((&raw mut beacon_timer).cast(), next, 0);
        }
        if !ap.is_null() {
            let queue = pointer(ap, 236);
            if !queue.is_null() && ptr::read_volatile(&raw const g_beacon_dtim_send_mc) != 0 {
                pwrsave_flushq(queue.cast(), 0);
            }
        }
    }
}

#[cfg(port_name = "ieee80211_hostap_attach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_hostap_attach(ic: *mut u8) {
    trace_entry!(ieee80211_hostap_attach);
    // SAFETY: all offsets below are the pinned ieee80211com/VAP/node/ebuf layouts.
    unsafe {
        let ap = pointer(ic, 0x14);
        let bss = pointer(ap, 0xec);
        let mut mac = [0u8; 8];
        let mut beacon_offsets = [0u32; 15];
        hostap_delete_ptk_external();
        let nvs = ptr::read_volatile(&raw const g_wifi_nvs).cast_const();
        let mode = u32::from(load8(nvs, 0x3f4));
        if mode <= 9 && (732u32 >> mode) & 1 != 0 {
            let global_ap = pointer((&raw const g_ic).cast::<u8>(), 0x14);
            if !global_ap.is_null() {
                store32(global_ap, 0xa4, load32(global_ap, 0xa4) | 0x10);
                store8(global_ap, 0xa8, 3);
                let global_bss = pointer(global_ap, 0xec);
                store32(global_bss, 0x0c, load32(global_bss, 0x0c) | 1);
            }
            let wpa = pointer((&raw const g_ic).cast::<u8>(), 0x1b4);
            if !wpa.is_null() && load32(global_ap, 0x13c) == 0 {
                let init: unsafe extern "C" fn() -> *mut c_void = callback(wpa, 28);
                store32(global_ap, 0x13c, init() as usize as u32);
            }
        }
        let _ = wifi_get_macaddr(1, mac.as_mut_ptr());
        ieee80211_gpsq_init(ap.add(0x11c).cast());
        store16(ic, 0x1ac, 0);
        store32(ap, 0x98, 5);
        ic_register_tx_cb(hostapd_beacon_txcb_external as *const c_void, 4, 0);
        ic_register_tx_cb(hostapd_ps_txcb_external as *const c_void, 12, 0);
        if ptr::read_volatile(&raw const g_beacon_eb_allocated) == 0 {
            ptr::write_volatile(&raw mut g_beacon_idx, 0);
            let first = ieee80211_beacon_alloc(bss.cast(), beacon_offsets.as_mut_ptr().cast());
            ptr::write_volatile((&raw mut g_beacon_eb).cast::<*mut u8>(), first);
            ptr::write_volatile(&raw mut g_beacon_idx, 1);
            let second = ieee80211_beacon_alloc(bss.cast(), beacon_offsets.as_mut_ptr().cast());
            ptr::write_volatile((&raw mut g_beacon_eb).cast::<*mut u8>().add(1), second);
            ptr::write_volatile(&raw mut g_beacon_eb_allocated, 1);
            let packet = second;
            let descriptor = pointer(packet, 44);
            let buffer = pointer(packet, 4);
            let header_len = if load32(descriptor, 0) & 0x40000 != 0 {
                32
            } else {
                24
            };
            let tim = ptr::read(beacon_offsets.as_ptr().add(3));
            ptr::write_volatile(
                &raw mut tim_offset,
                tim.wrapping_sub(load32(buffer, 4).wrapping_add(header_len)) as u8,
            );
        }
        let beacon_slots = (&raw const g_beacon_eb).cast::<*mut u8>();
        if ptr::read_volatile(beacon_slots).is_null()
            || ptr::read_volatile(beacon_slots.add(1)).is_null()
        {
            const MESSAGE: &[u8] = b"b a f\n\0";
            wifi_log(1, 0x20040, 2, MESSAGE.as_ptr());
        }
        let timer = (&raw mut beacon_timer).cast::<c_void>();
        let disarm: UnaryCallback = callback(osi(), 228);
        let done: UnaryCallback = callback(osi(), 232);
        let setfn: TimerSetCallback = callback(osi(), 236);
        let arm: TimerArmCallback = callback(osi(), 224);
        disarm(timer);
        done(timer);
        setfn(
            timer,
            hostap_send_beacon_external as *const c_void,
            ptr::null_mut(),
        );
        ic_reset_tbtt();
        let interval = ic_get_next_tbtt();
        ptr::write_volatile(&raw mut BcnIntvl, interval);
        arm(timer, interval, 0);
    }
}

#[cfg(port_name = "wifi_softap_stop")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_softap_stop() -> i32 {
    trace_entry!(wifi_softap_stop);
    // SAFETY: all fields and callbacks below use pinned retail layouts.
    unsafe {
        let ap = pointer((&raw const g_ic).cast::<u8>(), 0x14);
        let saved_mode = load8((&raw const g_ic).cast::<u8>(), 0x1d4);
        if ap.is_null() || load8(ap, 0x141) & 1 == 0 {
            return 0;
        }
        ftm_responder_cleanup();
        let nvs = ptr::read_volatile(&raw const g_wifi_nvs).cast_const();
        let maximum = load8(nvs, 0x3f6);
        let mut index = 1u8;
        while index <= maximum {
            let slot = if index <= 10 {
                0xecusize.wrapping_add(usize::from(index).wrapping_mul(4))
            } else {
                0x204usize.wrapping_add(usize::from(index).wrapping_mul(4))
            };
            let node = pointer(ap, slot);
            if !node.is_null() {
                pwrsave_flushq(node.cast(), 1);
                let _ = ieee80211_send_mgmt(node.cast(), 160, 2);
                let _ = ieee80211_send_mgmt(node.cast(), 192, 2);
                store16(node, 0x3b0, 2);
                pwrsave_flushq(node.cast(), 0);
                cnx_node_leave(node.cast());
            }
            index = index.wrapping_add(1);
        }
        ieee80211_empty_txq(1);
        clear_mac_queue_external(0);
        clear_mac_queue_external(1);
        clear_mac_queue_external(2);
        clear_mac_queue_external(3);
        ptr::write_volatile((&raw const TmpSTAAPCloseAP).cast_mut(), 1);
        timer_stop((&raw mut beacon_timer).cast());
        hal_disable_softap_tsf();
        let espnow = u32::from(load8((&raw const g_ic).cast::<u8>(), 0x1d0));
        ic_disable_crypto(1, espnow);
        ic_del_key_all(1, load32((&raw const g_ic).cast::<u8>(), 0x1cc));
        clear_ic_key(2);
        clear_ic_key(3);
        ic_set_vif(1, 1, 0, 1, u32::from((saved_mode >> 5) & 1), espnow);
        let current_ap = pointer((&raw const g_ic).cast::<u8>(), 0x14);
        let hostap = pointer(current_ap, 0x13c);
        store32(current_ap, 0xa4, load32(current_ap, 0xa4) & !0x10);
        store8(current_ap, 0xa8, 0);
        store32(pointer(current_ap, 0xec), 0x0c, 0);
        if !hostap.is_null() {
            let wpa = pointer((&raw const g_ic).cast::<u8>(), 0x1b4);
            if !wpa.is_null() {
                let deinit: unsafe extern "C" fn(*mut c_void) = callback(wpa, 32);
                deinit(hostap.cast());
                store32(current_ap, 0x13c, 0);
            }
        }
        store8(ap, 0x141, load8(ap, 0x141) & !1);
        wifi_event_post(13, ptr::null_mut(), 0);
    }
    0
}

#[cfg(port_name = "ap_try_sa_query_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ap_try_sa_query_process(node: *mut u8) {
    trace_entry!(ap_try_sa_query_process);
    // SAFETY: fixed connection-manager and logger ABIs.
    if unsafe { cnx_node_is_existing(node.cast()) } == 0 {
        const MESSAGE: &[u8] = b"BSS already removed, simply leave...\0";
        // SAFETY: static NUL-terminated format.
        unsafe { wifi_log(1, 0x10004, 2, MESSAGE.as_ptr()) };
        return;
    }
    // SAFETY: the node and timer fields use pinned layouts.
    unsafe {
        let count = load32(node, 0x300);
        if count == 0 {
            const MESSAGE: &[u8] =
                b"starting SA query procedure with STA(%02x:%02x:%02x:%02x:%02x:%02x)\0";
            let mac = node.add(4);
            wifi_log(
                1,
                64,
                3,
                MESSAGE.as_ptr(),
                u32::from(load8(mac, 0)),
                u32::from(load8(mac, 1)),
                u32::from(load8(mac, 2)),
                u32::from(load8(mac, 3)),
                u32::from(load8(mac, 4)),
                u32::from(load8(mac, 5)),
            );
            store8(node, 0x2fc, 1);
            let timeout = node.add(0x318);
            timer_stop(timeout);
            let setfn: TimerSetCallback = callback(osi(), 236);
            let arm: TimerArmCallback = callback(osi(), 224);
            setfn(
                timeout.cast(),
                ap_sa_query_timeout_external as *const c_void,
                node.cast(),
            );
            arm(timeout.cast(), 1024, 0);
            let retry = node.add(0x304);
            timer_stop(retry);
            setfn(
                retry.cast(),
                ap_try_sa_query_external as *const c_void,
                node.cast(),
            );
            arm(retry.cast(), 200, 1);
        }
        let transaction = if count == 0 {
            type RandomCallback = unsafe extern "C" fn(*mut u8, usize) -> i32;
            let random: RandomCallback = callback(osi(), 0x13c);
            let _ = random(node.add(0x2fe), 2);
            load16(node, 0x2fe) % 65525
        } else if count == 10 {
            timer_stop(node.add(0x318));
            ap_sa_query_timeout_process(node);
            return;
        } else {
            load16(node, 0x2fe).wrapping_add(1)
        };
        store16(node, 0x2fe, transaction);
        ieee80211_send_action(node.cast(), 8, 0, node.add(0x2fe).cast());
        store32(node, 0x300, count.wrapping_add(1));
    }
}
