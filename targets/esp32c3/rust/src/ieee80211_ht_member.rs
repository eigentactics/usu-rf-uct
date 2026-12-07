// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! HT and block-ack member bodies over the pinned net80211 byte layouts.

#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, mem, ptr};

unsafe extern "C" {
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static mut g_osi_funcs_p: *mut u8;
    static mut g_wifi_nvs: *mut u8;
    static g_wifi_menuconfig: u8;
    static g_phy_cap_rx_stbc: u8;
    static mut net80211_funcs: *mut u8;
    static mut g_hmac_cnt: u8;
    static mut gScanStruct: u8;

    fn memset(destination: *mut c_void, value: i32, count: usize) -> *mut c_void;
    fn wifi_log(first: u32, module: u32, level: u32, format: *const u8, ...);
    fn ieee80211_timer_process(kind: u32, operation: u32, argument: *mut c_void);
    fn ieee80211_set_tx_desc(node: *mut u8, frame: *mut u8, kind: u32, fourth: u32, fifth: u32);
    fn ieee80211_mgmt_output(node: *mut u8, frame: *mut u8, subtype: u32) -> i32;
    #[link_name = "ieee80211_add_htcap_body"]
    fn add_htcap_body_external(output: *mut u8, argument: *mut u8) -> *mut u8;
    #[link_name = "ieee80211_add_htinfo_body"]
    fn add_htinfo_body_external(output: *mut u8, argument: *mut u8) -> *mut u8;
    #[link_name = "ampdu_tx_stop"]
    fn ampdu_tx_stop_external(node: *mut u8, tid: u8);
    fn ampdu_rx_stop(node: *mut u8, tid: u8);
    fn ic_ampdu_op(interface: u32, index: u32, tid: u32, operation: u32, address: *mut u8);
    #[link_name = "addba_stop_timeout"]
    fn addba_stop_timeout_external(state: *mut u8);
    #[link_name = "ieee80211_ht_node_cleanup"]
    fn ht_node_cleanup_external(node: *mut u8);
    #[link_name = "ieee80211_ampdu_stop_age_timer.isra.0"]
    fn stop_age_timer_external();
    fn chm_get_current_band() -> u32;
    #[link_name = "ieee80211_parse_htcap"]
    fn parse_htcap_external(node: *mut u8, element: *const u8);
    fn ieee80211_set_phy_bw(interface: u32, bandwidth: u32, band: u32);
    #[link_name = "ieee80211_update_channel"]
    fn update_channel_external(channel: *mut u8);
    fn chm_get_home_channel() -> *mut u8;
    fn ieee80211_ampdu_start_age_timer(delay: u32);
    fn __ctzsi2(value: u32) -> i32;
    #[link_name = "ieee80211_ampdu_age_bss.isra.0"]
    fn ampdu_age_bss_external(node: *mut u8, age: *mut i32);
    fn ampdu_rx_start(node: *mut u8, params: u16, sequence: u16, token: u8) -> i32;
    fn ieee80211_send_action(node: *mut u8, category: u32, action: u32, data: *mut c_void) -> i32;
    fn ieee80211_max_bandwidth_negotiation_process(node: *mut u8);
    fn ic_set_sta(interface: u32, node: *mut u8);
    fn ic_register_tx_cb(callback: unsafe extern "C" fn(), slot: u32, enabled: u32);
    fn ieee80211_recv_action_register(category: u32, action: u32, callback: unsafe extern "C" fn());
    fn ieee80211_send_action_register(category: u32, action: u32, callback: unsafe extern "C" fn());
    fn ieee80211_is_40mhz_valid_bw(channel: u32) -> i32;
    fn ht_send_action_ba_delba();
    fn public_recv_action_ht2040_coex();
    fn addba_timeout(argument: *mut c_void);
    fn ieee80211_get_robustmgtframe(
        cursor: *mut *mut u8,
        header: u32,
        body: u32,
        node: *mut u8,
    ) -> *mut u8;
    fn cnx_node_search(address: *mut u8) -> *mut u8;
    fn ic_add_rx_ba(interface: u8, index: u8, address: *mut u8, tid: u8, start: u16, window: u32);
    #[link_name = "ht_action_output"]
    fn ht_action_output_external(node: *mut u8, frame: *mut u8) -> i32;
    #[link_name = "addba_get_rap_from_private"]
    fn addba_get_rap_external(
        node: *mut u8,
        private_data: *mut c_void,
        output: *mut *mut u8,
    ) -> i32;
    fn sta_input(interface: *mut c_void, buffer: *mut c_void, third: u32, fourth: u32);
    #[link_name = "ieee80211_ampdu_timeout"]
    fn ampdu_timeout_callback();
    #[link_name = "addba_response_txcb"]
    fn addba_response_callback();
    #[link_name = "ht_recv_action_ba_delba"]
    fn recv_delba_callback();
    #[link_name = "ht_recv_action_ba_addba_request"]
    fn recv_addba_request_callback();
    #[link_name = "ht_recv_action_ba_addba_response"]
    fn recv_addba_response_callback();
    #[link_name = "ht_send_action_ba_addba"]
    fn send_addba_callback();
    fn ampdu_dispatch_upto(node: *mut u8, state: *mut u8, sequence: u16);
    #[link_name = "ampdu_dispatch"]
    fn ampdu_dispatch_external(node: *mut u8, buffer: *mut u8);
    fn ampdu_dispatch_as_many_as_possible(state: *mut u8, node: *mut u8);
    fn ampdu_dispatch_all(node: *mut u8, state: *mut u8);
    fn ampdu_process_multicast_address_qos_frame(state: *mut u8, sequence: u16);
    fn ic_ebuf_recycle_rx(buffer: *mut c_void);
    fn ic_reset_rx_ba(index: u8, tid: u8, sequence: u16, window: u32);
    fn chm_set_snd_chan(channel: *mut u8);
    fn chm_set_home_channel(channel: *mut u8);
    fn chm_set_current_channel(channel: *mut u8);
    fn ieee80211_phy_init(interface: *mut u8, band: u32, mode: u32);
    #[link_name = "ieee80211_ht_deattach"]
    fn ht_deattach_external(interface: *mut u8);
    #[link_name = "ieee80211_ht_attach"]
    fn ht_attach_external(interface: *mut u8);
    fn ieee80211_phy_type_get(node: *mut u8) -> u32;
    fn ic_update_trc_params(interface: u32, index: u32, phy: u32, parameter: u32);
    #[link_name = "ieee80211_has_ht40_bss"]
    fn has_ht40_bss_external() -> i32;
    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn store32(base: *mut u8, offset: usize, value: u32) {
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
unsafe fn load16(base: *const u8, offset: usize) -> u16 {
    unsafe { ptr::read_unaligned(base.add(offset).cast()) }
}

#[inline(always)]
unsafe fn store16(base: *mut u8, offset: usize, value: u16) {
    unsafe { ptr::write_unaligned(base.add(offset).cast(), value) };
}

#[inline(always)]
unsafe fn osi_one(offset: usize, value: *mut c_void) {
    let table = unsafe { ptr::read(&raw const g_osi_funcs_p) };
    let raw = unsafe { ptr::read_unaligned(table.add(offset).cast::<u32>()) };
    let callback: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(raw as usize) };
    unsafe { callback(value) };
}

#[inline(always)]
unsafe fn osi_pointer(offset: usize) -> usize {
    let table = unsafe { ptr::read(&raw const g_osi_funcs_p) };
    unsafe { ptr::read_unaligned(table.add(offset).cast::<u32>()) as usize }
}

#[cfg(port_name = "ieee80211_ampdu_enable")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_ampdu_enable(_argument: *mut c_void, value: u32) -> i32 {
    trace_entry!(ieee80211_ampdu_enable);
    i32::from(value < 6)
}

#[cfg(port_name = "ieee80211_ampdu_timeout")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ampdu_timeout(argument: *mut c_void) {
    trace_entry!(ieee80211_ampdu_timeout);
    unsafe { ieee80211_timer_process(7, 18, argument) };
}

#[cfg(port_name = "addba_stop_timeout")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn addba_stop_timeout(state: *mut u8) {
    trace_entry!(addba_stop_timeout);
    let timer = unsafe { state.add(4).cast() };
    unsafe {
        osi_one(0xe4, timer);
        osi_one(0xe8, timer);
    }
}

#[cfg(port_name = "ampdu_free_rx_ba_index")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ampdu_free_rx_ba_index(index: u8) {
    trace_entry!(ampdu_free_rx_ba_index);
    if index > 7 {
        unsafe {
            wifi_log(
                1,
                1024,
                2,
                c"invalid free ba index=%d".as_ptr().cast(),
                u32::from(index),
            )
        };
        return;
    }
    unsafe {
        ptr::write(
            (&raw mut g_ic).cast::<u8>().add(0x1d6 + usize::from(index)),
            0,
        )
    };
}

#[cfg(port_name = "ht_action_output")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ht_action_output(node: *mut u8, frame: *mut u8) -> i32 {
    trace_entry!(ht_action_output);
    unsafe {
        ieee80211_set_tx_desc(node, frame, 7, 0, 0);
        ieee80211_mgmt_output(node, frame, 208)
    }
}

#[cfg(port_name = "ieee80211_add_htcap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_htcap(output: *mut u8, argument: *mut u8) -> *mut u8 {
    trace_entry!(ieee80211_add_htcap);
    if argument.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                2809u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    unsafe {
        ptr::write(output, 45);
        ptr::write(output.add(1), 26);
        add_htcap_body_external(output.add(2), argument)
    }
}

#[cfg(port_name = "ieee80211_add_htinfo")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_htinfo(output: *mut u8, argument: *mut u8) -> *mut u8 {
    trace_entry!(ieee80211_add_htinfo);
    if argument.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                2904u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    unsafe {
        ptr::write(output, 61);
        ptr::write(output.add(1), 22);
        add_htinfo_body_external(output.add(2), argument)
    }
}

#[cfg(port_name = "ieee80211_ht_node_cleanup")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ht_node_cleanup(node: *mut u8) {
    trace_entry!(ieee80211_ht_node_cleanup);
    if node.is_null() {
        return;
    }
    for tid in 0u8..8 {
        unsafe {
            ampdu_tx_stop_external(node, tid);
            ampdu_rx_stop(node, tid);
        }
    }
    unsafe {
        ptr::write_unaligned(node.add(0x15c).cast::<u16>(), 0);
        store32(node, 0x0c, load32(node, 0x0c) & !0x40);
    }
}

#[cfg(port_name = "ampdu_tx_stop")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ampdu_tx_stop(node: *mut u8, tid: u8) {
    trace_entry!(ampdu_tx_stop);
    if tid > 7 {
        unsafe {
            wifi_log(
                1,
                1024,
                2,
                c"invalid tid=%d".as_ptr().cast(),
                u32::from(tid),
            )
        };
        return;
    }
    let slot = unsafe { node.add(0x244 + usize::from(tid) * 4) };
    let state = unsafe { load32(slot, 0) as usize as *mut u8 };
    if state.is_null() {
        return;
    }
    let interface = unsafe { load32(node, 0) };
    let primary = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) };
    let nonprimary = u32::from(interface != primary);
    let selector = if nonprimary != 0
        && unsafe {
            interface == load32((&raw const g_ic).cast::<u8>(), 0x14)
                || interface == load32((&raw const g_ic).cast::<u8>(), 0x294)
        } {
        u32::from(unsafe { ptr::read(node.add(0x26)) })
    } else {
        0
    };
    unsafe {
        ic_ampdu_op(
            nonprimary,
            selector,
            u32::from(ptr::read(state.add(0x2f))),
            0,
            node.add(4),
        );
        addba_stop_timeout_external(state);
        osi_one(0xb0, state.cast());
        store32(slot, 0, 0);
    }
}

#[cfg(port_name = "ampdu_alloc_rx_ba_index")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ampdu_alloc_rx_ba_index(interface: *mut u8) -> i8 {
    trace_entry!(ampdu_alloc_rx_ba_index);
    if interface.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                274u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let (mut index, end) = if unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) } == interface as usize as u32
    {
        (0usize, 2usize)
    } else if unsafe { load32((&raw const g_ic).cast::<u8>(), 0x14) } == interface as usize as u32 {
        (2usize, 8usize)
    } else {
        return -1;
    };
    while index < end {
        let slot = unsafe { (&raw mut g_ic).cast::<u8>().add(0x1d6 + index) };
        if unsafe { ptr::read(slot) } == 0 {
            unsafe { ptr::write(slot, 1) };
            return index as i8;
        }
        index += 1;
    }
    -1
}

#[cfg(port_name = "ieee80211_ht_node_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ht_node_init(node: *mut u8) {
    trace_entry!(ieee80211_ht_node_init);
    if node.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                1982u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let mut flags = unsafe { load32(node, 0x0c) };
    let interface = unsafe { load32(node, 0) as usize as *mut u8 };
    if flags & 0x40 != 0 {
        unsafe { ht_node_cleanup_external(node) };
    }
    flags = unsafe { load32(node, 0x0c) };
    unsafe { store32(node, 0x0c, flags | 0x40) };
    let interface_flags = unsafe { load32(interface, 0x144) };
    if interface_flags & 0x0010_0000 != 0
        && (unsafe { load32(interface, 0x138) } != 0
            || unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1fe)) } != 1)
    {
        unsafe { store32(node, 0x0c, flags | 0x40 | 0x0c00) };
    }
    if interface_flags & 0x0040_0000 != 0 {
        unsafe { store32(node, 0x0c, load32(node, 0x0c) | 0x0008_0000) };
    }
}

#[cfg(port_name = "hostap_ht_operation_update")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn hostap_ht_operation_update(interface: *mut u8) -> i32 {
    trace_entry!(hostap_ht_operation_update);
    let previous = unsafe { ptr::read(interface.add(0x1a4)) };
    unsafe {
        wifi_log(
            1,
            0x40000,
            4,
            c"%s current operation mode=0x%X".as_ptr().cast(),
            c"hostap_ht_operation_update".as_ptr(),
            u32::from(previous),
        )
    };
    let count = u16::from(unsafe { ptr::read(interface.add(0x22c)) })
        | (u16::from(unsafe { ptr::read(interface.add(0x22d)) }) << 8);
    let operation = if count == 0 { 0 } else { 3 };
    if operation == previous {
        0
    } else {
        unsafe { ptr::write(interface.add(0x1a4), operation) };
        1
    }
}

#[cfg(port_name = "ieee80211_ht_updatehtcap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ht_updatehtcap(node: *mut u8, element: *const u8) {
    trace_entry!(ieee80211_ht_updatehtcap);
    let interface = unsafe { load32(node, 0) as usize as *mut u8 };
    let band = unsafe { chm_get_current_band() };
    unsafe { parse_htcap_external(node, element) };
    if unsafe { load32(interface, 0x144) } & 0x0100_0000 != 0 {
        let capability = unsafe { ptr::read_unaligned(node.add(0x15c).cast::<u16>()) };
        if capability & 0x4000 != 0 {
            unsafe {
                ptr::write(node.add(0xac), 0);
                let count = ptr::read(interface.add(0x22e));
                ptr::write(interface.add(0x22e), count.wrapping_add(1));
                wifi_log(
                    1,
                    4,
                    4,
                    c"ht40 intolerant sta bss->bss_channel prim %d second %d \n"
                        .as_ptr()
                        .cast(),
                    u32::from(ptr::read(node.add(0xab))),
                    0u32,
                );
                ieee80211_set_phy_bw(1, 1, band);
            }
        } else if capability & 2 != 0 {
            unsafe { ptr::write(node.add(0xac), ptr::read(interface.add(0x143))) };
        }
    }
    unsafe { update_channel_external(node.add(0xab)) };
}

#[cfg(port_name = "ieee80211_ht_deattach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ht_deattach(interface: *mut u8) {
    trace_entry!(ieee80211_ht_deattach);
    if interface.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                333u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    unsafe {
        store32(interface, 0x144, 0);
        store32(interface, 0x14c, 0);
        ptr::write_unaligned(interface.add(0x148).cast::<u16>(), 0);
    }
    let active = unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x248)) };
    if active == 0 {
        return;
    }
    let primary = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) };
    let bit = u32::from(primary != interface as usize as u32);
    let remaining = active & !(1u8 << bit);
    unsafe { ptr::write((&raw mut g_ic).cast::<u8>().add(0x248), remaining) };
    if remaining == 0 {
        unsafe {
            stop_age_timer_external();
            osi_one(0xe8, (&raw mut g_ic).cast::<u8>().add(0x24c).cast());
        }
    }
}

#[cfg(port_name = "ieee80211_has_ht40_bss")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_has_ht40_bss() -> i32 {
    trace_entry!(ieee80211_has_ht40_bss);
    let nvs = unsafe { ptr::read(&raw const g_wifi_nvs) };
    let mode = u32::from(unsafe { ptr::read(nvs) });
    if mode & 0xfd == 1 {
        let station = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
        if !station.is_null() {
            let bss = unsafe { load32(station, 0xe4) as usize as *mut u8 };
            if unsafe { has_ht40_channel(bss) } {
                return 1;
            }
        }
    }
    if mode.wrapping_sub(2) > 1 {
        return 0;
    }
    let access_point = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x14) as usize as *mut u8 };
    if access_point.is_null() {
        return 0;
    }
    let limit = unsafe { ptr::read(nvs.add(0x3f6)) };
    let mut index = 1u8;
    while index <= limit {
        let offset = if index <= 10 { 0xec } else { 0x204 } + usize::from(index) * 4;
        let node = unsafe { load32(access_point, offset) as usize as *mut u8 };
        if !node.is_null()
            && unsafe { ptr::read_unaligned(node.add(0x26).cast::<u16>()) } != 0
            && unsafe { has_ht40_channel(node) }
        {
            return 1;
        }
        index = index.wrapping_add(1);
    }
    0
}

unsafe fn has_ht40_channel(node: *const u8) -> bool {
    if node.is_null() {
        return false;
    }
    let secondary = unsafe { ptr::read(node.add(0xac)) };
    let first = match secondary {
        1 => 1,
        2 => 5,
        _ => return false,
    };
    unsafe { ptr::read(node.add(0xab)) }.wrapping_sub(first) <= 8
}

#[cfg(port_name = "ieee80211_ampdu_age_all")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ampdu_age_all() {
    trace_entry!(ieee80211_ampdu_age_all);
    let station = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    let access_point = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x14) as usize as *mut u8 };
    let mut minimum = 600_000i32;
    let mut age = 0i32;
    if !station.is_null() {
        let bss = unsafe { load32(station, 0xe4) as usize as *mut u8 };
        unsafe { ampdu_age_bss_external(bss, &raw mut age) };
        minimum = age;
    }
    if !access_point.is_null() {
        let mut pending = unsafe { load32(access_point, 0x118) };
        while pending != 0 {
            let bit = unsafe { __ctzsi2(pending) as u32 };
            let offset = (if bit <= 10 { 0xecusize } else { 0x204usize })
                .wrapping_add((bit as usize).wrapping_mul(4));
            let node = unsafe { load32(access_point, offset) as usize as *mut u8 };
            unsafe { ampdu_age_bss_external(node, &raw mut age) };
            if age < minimum {
                minimum = age;
            }
            pending &= !1u32.wrapping_shl(bit);
        }
    }
    unsafe { stop_age_timer_external() };
    if minimum != 600_000 {
        if minimum < 100_000 {
            minimum = 100_000;
        }
        unsafe { ieee80211_ampdu_start_age_timer(minimum as u32) };
    }
}

#[cfg(port_name = "ieee80211_add_htcap_body")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_htcap_body(output: *mut u8, node: *mut u8) -> *mut u8 {
    trace_entry!(ieee80211_add_htcap_body);
    let interface = if node.is_null() {
        ptr::null_mut()
    } else {
        unsafe { load32(node, 0) as usize as *mut u8 }
    };
    if interface.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                0xa99u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let flags = unsafe { load32(interface, 0x144) };
    let mut caps = u32::from(unsafe { ptr::read_unaligned(interface.add(0x14c).cast::<u16>()) });
    let mut factor = 0u32;
    let mut density = 0u32;
    caps &= !2;
    if flags & 0x0100_0000 != 0 {
        caps |= 2;
    }
    if unsafe { load32(interface, 0x138) } == 0 {
        let peer = u32::from(unsafe { ptr::read(node.add(0x15e)) });
        let local = u32::from(unsafe { ptr::read_unaligned(interface.add(0x148).cast::<u16>()) });
        factor = peer & 3;
        if local & 3 < factor {
            factor = local & 3;
        }
        density = if (local >> 2) & 28 < (peer >> 2) & 28 {
            (peer >> 2) & 7
        } else {
            (local >> 2) & 7
        };
    }
    caps &= !(0x20 | 0x40);
    if flags & 0x0400_0000 != 0 {
        caps |= 0x20;
    }
    if flags & 0x0800_0000 != 0 && caps & 2 != 0 {
        caps |= 0x40;
    }
    unsafe {
        ptr::write(output, caps as u8);
        ptr::write(output.add(1), (caps >> 8) as u8);
        ptr::write(output.add(2), ((density << 2) | factor) as u8);
        memset(output.add(3).cast(), 0, 23);
    }
    let mcs = unsafe { output.add(3) };
    let rx_streams = unsafe { ptr::read(interface.add(0x152)) };
    let mut bit = 0u32;
    while bit < u32::from(rx_streams) * 8 {
        unsafe { set_mcs_bit(mcs, bit) };
        bit = bit.wrapping_add(1);
    }
    let htcaps = unsafe { load32(interface, 0x14c) };
    if flags & 0x0100_0000 != 0 && htcaps & 0x0040_0000 != 0 {
        unsafe { ptr::write(output.add(7), ptr::read(output.add(7)) | 1) };
    }
    if htcaps & 0x0020_0000 != 0 {
        if rx_streams > 1 {
            unsafe { ptr::write(output.add(7), ptr::read(output.add(7)) | 126) };
        }
        if rx_streams > 2 {
            bit = 39;
            while bit < 53 {
                unsafe { set_mcs_bit(mcs, bit) };
                bit = bit.wrapping_add(1);
            }
        }
        let tx_streams = unsafe { ptr::read(interface.add(0x153)) };
        if tx_streams > 3 {
            bit = 53;
            while bit < 77 {
                unsafe { set_mcs_bit(mcs, bit) };
                bit = bit.wrapping_add(1);
            }
        }
    }
    let tx_streams = unsafe { ptr::read(interface.add(0x153)) };
    let mut tx_mcs = 1u8;
    if rx_streams != tx_streams {
        tx_mcs = tx_streams.wrapping_sub(1).wrapping_shl(2) | 3;
        if htcaps & 0x0080_0000 != 0 {
            tx_mcs |= 16;
        }
    }
    unsafe {
        ptr::write(output.add(15), tx_mcs);
        let ext = ptr::read_unaligned(interface.add(0x150).cast::<u16>());
        ptr::write(output.add(19), ext as u8);
        ptr::write(output.add(20), (ext >> 8) as u8);
        output.add(26)
    }
}

unsafe fn set_mcs_bit(mask: *mut u8, bit: u32) {
    let slot = unsafe { mask.add((bit >> 3) as usize) };
    unsafe { ptr::write(slot, ptr::read(slot) | (1u8 << (bit & 7))) };
}

#[cfg(port_name = "ieee80211_add_htinfo_body")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_add_htinfo_body(output: *mut u8, argument: *mut u8) -> *mut u8 {
    trace_entry!(ieee80211_add_htinfo_body);
    let initial = if argument.is_null() {
        ptr::null_mut()
    } else {
        unsafe { load32(argument, 0) as usize as *mut u8 }
    };
    if initial.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                2863u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    unsafe {
        memset(output.cast(), 0, 22);
        ptr::write(output, ptr::read(chm_get_home_channel()));
    }
    let flags = ((unsafe { load32(initial, 0x144) } >> 26) & 8) as u8;
    unsafe { ptr::write(output.add(1), flags) };
    let side = unsafe { ptr::read(initial.add(0x143)) };
    let primary = unsafe { ptr::read(initial.add(0x142)) };
    if side == 1 && primary.wrapping_sub(1) <= 8 {
        unsafe { ptr::write(output.add(1), flags | 1) };
    } else if side == 2 && primary.wrapping_sub(5) <= 8 {
        unsafe { ptr::write(output.add(1), flags | 3) };
    }
    if (side == 1 && primary.wrapping_sub(1) <= 8) || (side == 2 && primary.wrapping_sub(5) <= 8) {
        unsafe { ptr::write(output.add(1), ptr::read(output.add(1)) | 4) };
    }
    unsafe { ptr::write(output.add(2), ptr::read(initial.add(0x1a4))) };
    let count = unsafe { ptr::read(initial.add(0x1a5)) };
    let mut index = 0u8;
    while index < count {
        let entry = unsafe { ptr::read(initial.add(0x1a6 + usize::from(index))) };
        let rate = entry & 127;
        if entry & 128 != 0 && rate != 127 {
            let slot = unsafe { output.add(6 + usize::from(rate >> 3)) };
            unsafe { ptr::write(slot, ptr::read(slot) | (1u8 << (rate & 7))) };
        }
        index = index.wrapping_add(1);
    }
    unsafe { output.add(22) }
}

#[cfg(port_name = "addba_get_rap_from_private")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn addba_get_rap_from_private(
    node: *mut u8,
    private_data: *mut c_void,
    output: *mut *mut u8,
) -> i32 {
    trace_entry!(addba_get_rap_from_private);
    if node.is_null() || private_data.is_null() {
        return -1;
    }
    let mut tid = 0usize;
    while tid < 8 {
        let state = unsafe { load32(node, 0x268 + tid * 4) as usize as *mut u8 };
        if !state.is_null() && unsafe { load32(state, 0x1c) } == private_data as usize as u32 {
            unsafe { ptr::write(output, state) };
            return tid as i32;
        }
        tid += 1;
    }
    -1
}

#[cfg(port_name = "ht_recv_action_ba_delba")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ht_recv_action_ba_delba(
    node: *mut u8,
    _first: *const u8,
    frame: *const u8,
    _fourth: *const u8,
) -> i32 {
    trace_entry!(ht_recv_action_ba_delba);
    if node.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                3200u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let reason =
        unsafe { u32::from(ptr::read(frame.add(4))) | (u32::from(ptr::read(frame.add(5))) << 8) };
    let params =
        unsafe { u32::from(ptr::read(frame.add(2))) | (u32::from(ptr::read(frame.add(3))) << 8) };
    let tid = (params >> 12) as u8;
    let initiator = (params >> 11) & 1;
    let label = if initiator != 0 {
        c"originator"
    } else {
        c"recipient"
    };
    unsafe {
        wifi_log(
            1,
            1024,
            3,
            c"[ADDBA]RX DELBA, reason:%d, delete tid:%d, initiator:%d(%s)"
                .as_ptr()
                .cast(),
            reason,
            u32::from(tid),
            initiator,
            label.as_ptr(),
        );
        if initiator != 0 {
            ampdu_rx_stop(node, tid);
        } else {
            ampdu_tx_stop_external(node, tid);
        }
    }
    0
}

#[cfg(port_name = "ieee80211_parse_htcap")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_parse_htcap(node: *mut u8, mut element: *const u8) {
    trace_entry!(ieee80211_parse_htcap);
    if node.is_null() || element.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                0x82fu32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let mut flags = unsafe { load32(node, 0x0c) };
    if unsafe { ptr::read(element) } == 221 {
        flags |= 0x80;
        unsafe {
            store32(node, 0x0c, flags);
            element = element.add(4);
        }
    } else if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x1fe)) } != 1 {
        flags |= 0x40;
        unsafe {
            store32(node, 0x0c, flags);
        }
    }
    let cap = unsafe { load16(element, 2) };
    unsafe {
        store16(node, 0x15c, cap);
        ptr::write(node.add(0x15e), ptr::read(element.add(4)));
    }
    let owner = unsafe { load32(node, 0) as usize as *mut u8 };
    flags = unsafe { load32(node, 0x0c) } & !(0x8000 | 0x1_0000);
    unsafe {
        store32(node, 0x0c, flags);
    }
    if cap & 0x20 != 0 && unsafe { load32(owner, 0x144) } & 0x0400_0000 != 0 {
        flags |= 0x8000;
        unsafe {
            store32(node, 0x0c, flags);
        }
    }
    if cap & 0x40 != 0 && unsafe { load32(owner, 0x144) } & 0x0800_0000 != 0 {
        flags = unsafe { load32(node, 0x0c) } | 0x1_0000;
        unsafe {
            store32(node, 0x0c, flags);
        }
    }
    let mcs = unsafe { ptr::read(element.add(5)) };
    let rates = [7u8, 130, 6, 117, 5, 104, 4, 78, 3, 52, 2, 39, 1, 26, 0, 13];
    if mcs <= 128 {
        unsafe { ptr::write(node.add(0x2f2), 1) };
    }
    let mut index = 0usize;
    while index < 8 {
        if (mcs >> (7 - index)) & 1 != 0 {
            if index == 0 {
                let sgi = if !owner.is_null()
                    && unsafe { load32(owner, 0x144) } & 0x0100_0000 != 0
                    && cap & 2 != 0
                {
                    0x1_0000
                } else {
                    0x8000
                };
                if unsafe { load32(node, 0x0c) } & sgi != 0 {
                    unsafe { ptr::write(node.add(0x2ee), 144) };
                    return;
                }
            }
            unsafe { ptr::write(node.add(0x2ee), *rates.as_ptr().add(index * 2 + 1)) };
            return;
        }
        index += 1;
    }
    unsafe { ptr::write(node.add(0x2ee), 0) };
}

#[cfg(port_name = "ieee80211_ht_updateparams")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ht_updateparams(
    node: *mut u8,
    htcap: *const u8,
    mut htinfo: *const u8,
) {
    trace_entry!(ieee80211_ht_updateparams);
    let home = unsafe { chm_get_home_channel() };
    let interface = if node.is_null() {
        ptr::null_mut()
    } else {
        unsafe { load32(node, 0) as usize as *mut u8 }
    };
    if interface.is_null() {
        unsafe {
            wifi_log(
                1,
                0x800,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                0x9d7u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    unsafe {
        parse_htcap_external(node, htcap);
    }
    if unsafe { load32(interface, 0x14c) } & 0x0c != 0 {
        let smps = unsafe { ptr::read(node.add(0x15c)) } & 0x0c;
        let mut flags = unsafe { load32(node, 0x0c) };
        flags = if smps == 0 {
            (flags & !0x2000) | 0x1000
        } else if smps == 4 {
            flags | 0x3000
        } else {
            flags & !0x3000
        };
        unsafe {
            store32(node, 0x0c, flags);
        }
    }
    if unsafe { ptr::read(htinfo) } == 221 {
        htinfo = unsafe { htinfo.add(4) };
    }
    unsafe {
        ptr::write(node.add(0x15f), ptr::read(htinfo.add(2)));
        ptr::write(node.add(0x160), ptr::read(htinfo.add(3)) & 3);
        ptr::write(node.add(0x161), ptr::read(htinfo.add(4)) & 3);
        ptr::write(node.add(0x162), ptr::read(htinfo.add(6)) & 0x7f);
        store32(node, 0x0c, load32(node, 0x0c) | 0xc0);
        ieee80211_max_bandwidth_negotiation_process(node);
    }
    let info = unsafe { ptr::read(htinfo.add(3)) };
    let mut secondary = 0u8;
    if info & 4 != 0 && unsafe { load32(interface, 0x144) } & 0x0100_0000 != 0 {
        secondary = match unsafe { ptr::read(node.add(0x160)) } {
            1 => 1,
            3 => 2,
            _ => 0,
        };
    }
    let mut flags = unsafe { load32(node, 0x0c) };
    if info & 8 != 0 && unsafe { load32(interface, 0x144) } & 0x2000_0000 != 0 {
        flags |= 0x4000;
    } else {
        flags &= !0x4000;
    }
    unsafe {
        store32(node, 0x0c, flags);
    }
    if unsafe { ptr::read(node.add(0xac)) } != secondary {
        unsafe {
            ptr::write(node.add(0xac), secondary);
        }
        if unsafe { load32(interface, 0xe4) } == node as usize as u32 {
            unsafe {
                wifi_log(1, 8, 5, c"update channel".as_ptr().cast());
                ptr::write(interface.add(0x143), secondary);
                update_channel_external(node.add(0xab));
                ic_set_sta(1, node);
            }
        }
    }
    if unsafe { ptr::read(home.add(1)) } != secondary && secondary != 0 {
        unsafe {
            wifi_log(
                1,
                8,
                5,
                c"home channel=%d, new channel=%d".as_ptr().cast(),
                u32::from(ptr::read(home.add(1))),
                u32::from(secondary),
            );
        }
    }
}

#[cfg(port_name = "ht_recv_action_ba_addba_response")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ht_recv_action_ba_addba_response(
    node: *mut u8,
    _first: *const u8,
    body: *const u8,
    _fourth: *const u8,
) -> i32 {
    trace_entry!(ht_recv_action_ba_addba_response);
    let status =
        unsafe { u32::from(ptr::read(body.add(3))) | (u32::from(ptr::read(body.add(4))) << 8) };
    let params =
        unsafe { u32::from(ptr::read(body.add(5))) | (u32::from(ptr::read(body.add(6))) << 8) };
    let token = unsafe { ptr::read(body.add(2)) };
    let tid = (params >> 2) & 15;
    let state = unsafe { load32(node, 0x244 + tid as usize * 4) as usize as *mut u8 };
    if state.is_null() {
        unsafe {
            wifi_log(
                1,
                1024,
                2,
                c"[ADDBA]RX addba response, tid:%d, ba not setup"
                    .as_ptr()
                    .cast(),
                tid,
            )
        };
        return 0;
    }
    let mut flags = u32::from(unsafe { load16(state, 0x2c) });
    if flags & 2 == 0 {
        unsafe {
            wifi_log(
                1,
                1024,
                2,
                c"[ADDBA]RX addba response, tid:%d, txa_attempts:%d, state wrong txa_flags:0x%x"
                    .as_ptr()
                    .cast(),
                tid,
                u32::from(ptr::read(state.add(0x4c))),
                flags,
            )
        };
        return 0;
    }
    let expected = unsafe { ptr::read(state.add(0x30)) };
    if expected != token {
        let suffix = if status == 37 { c"(declined)" } else { c"" };
        unsafe {
            wifi_log(1, 1024, 2, c"[ADDBA]RX addba response, tid:%d, txa_attempts:%d, token mismatch, expect:%d(rx:%d), status:%d%s".as_ptr().cast(), tid, u32::from(ptr::read(state.add(0x4c))), u32::from(expected), u32::from(token), status, suffix.as_ptr())
        };
        return 0;
    }
    if ((params >> 1) & 1) != (flags & 1) {
        return 0;
    }
    unsafe {
        addba_stop_timeout_external(state);
    }
    if status != 0 {
        unsafe {
            store16(state, 0x2c, load16(state, 0x2c) | 0x10);
        }
        return 0;
    }
    let mut window = params >> 6;
    if window == 0 || window > 64 {
        window = 64;
    }
    unsafe {
        store16(state, 0x4a, window as u16);
    }
    let tx_type = unsafe { load32(&raw const g_wifi_menuconfig, 8) } as i32;
    if tx_type == 0 {
        let count = unsafe { load32(&raw const g_wifi_menuconfig, 12) } as i32;
        if count > 5 && ((count / 2) as u32) < window {
            unsafe {
                store16(state, 0x4a, (count / 2) as u16);
            }
        }
    }
    let interface = unsafe { load32(node, 0) };
    let station = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) };
    let mut index = 0u32;
    if interface == unsafe { load32((&raw const g_ic).cast::<u8>(), 0x14) }
        || interface == unsafe { load32((&raw const g_ic).cast::<u8>(), 0x294) }
    {
        index = u32::from(unsafe { ptr::read(node.add(0x26)) });
    }
    unsafe {
        ic_ampdu_op(u32::from(interface != station), index, tid, 1, node.add(4));
    }
    flags = u32::from(unsafe { load16(state, 0x2c) });
    unsafe {
        ptr::write(state.add(0x4c), 0);
        store16(state, 0x2c, (flags | 4) as u16);
        ptr::write(
            node.add(0x264),
            ptr::read(node.add(0x264)) | 1u8.wrapping_shl(tid),
        );
    }
    if unsafe { load32(node, 0x0c) } & 0x80000 != 0 && params & 1 != 0 {
        unsafe {
            store16(state, 0x2c, (flags | 0x84) as u16);
        }
    }
    0
}

#[cfg(port_name = "ht_recv_action_ba_addba_request")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ht_recv_action_ba_addba_request(
    node: *mut u8,
    _first: *const u8,
    action: *const u8,
    _fourth: *const u8,
) -> i32 {
    trace_entry!(ht_recv_action_ba_addba_request);
    let limit = unsafe { load32(&raw const g_wifi_menuconfig, 48) } as u8;
    if node.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                2952u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let params = unsafe { load16(action, 3) };
    let tid = u32::from((params >> 2) & 15);
    if tid & 8 != 0 {
        return 0;
    }
    let slot = unsafe { node.add(0x268 + tid as usize * 4) };
    let mut state = unsafe { load32(slot, 0) as usize as *mut u8 };
    if !state.is_null() && unsafe { load32(state, 0) } & 2 != 0 {
        return 0;
    }
    let sequence = unsafe { load16(action, 7) };
    let token = unsafe { ptr::read(action.add(2)) };
    let mut response = [0u16; 5];
    unsafe {
        ptr::write(response.as_mut_ptr(), u16::from(token));
    }
    let mut status = 1u16;
    let interface = unsafe { load32(node, 0) as usize as *mut u8 };
    if unsafe { load32(interface, 0x144) } & 0x0020_0000 != 0 {
        let mut result = unsafe { ampdu_rx_start(node, params, sequence, token) };
        if result == 1
            && interface as usize as u32 == unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) }
            && tid == 0
        {
            let mut active = unsafe { load16(node, 0x288) };
            while active != 0 {
                let other = unsafe { __ctzsi2(u32::from(active)) } as u32;
                if other == 0 {
                    active &= !1;
                    continue;
                }
                let mut delba = [other as u16, 0, 1];
                unsafe {
                    ampdu_rx_stop(node, other as u8);
                    ieee80211_send_action(node, 3, 2, delba.as_mut_ptr().cast());
                }
                break;
            }
            result = unsafe { ampdu_rx_start(node, params, sequence, token) };
        }
        if result != 1 {
            status = 0;
        }
    }
    state = unsafe { load32(slot, 0) as usize as *mut u8 };
    unsafe {
        ptr::write(response.as_mut_ptr().add(1), status);
    }
    if !state.is_null() {
        unsafe { ptr::write(state.add(0x25), status as u8) };
    }
    let mut window = u32::from(params >> 6);
    if window == 0 || window > u32::from(limit) {
        window = u32::from(limit);
    }
    unsafe {
        ptr::write(
            response.as_mut_ptr().add(2),
            ((window << 6) | (tid << 2) | 2) as u16,
        );
    }
    unsafe {
        ieee80211_send_action(node, 3, 1, response.as_mut_ptr().cast());
    }
    0
}

#[cfg(port_name = "ht_send_action_ba_addba")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ht_send_action_ba_addba(
    node: *mut u8,
    category: u8,
    action: u8,
    params: *const u16,
) -> i32 {
    trace_entry!(ht_send_action_ba_addba);
    if node.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                3109u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let mut cursor = ptr::null_mut();
    let frame = unsafe { ieee80211_get_robustmgtframe(&raw mut cursor, 24, 9, node) };
    if frame.is_null() {
        if action == 1 {
            unsafe { ampdu_rx_stop(node, ((ptr::read(params.add(2)) >> 2) & 15) as u8) };
        }
        unsafe { wifi_log(1, 1024, 2, c"mem fail".as_ptr().cast()) };
        return 1;
    }
    if unsafe { ptr::read(node.add(763)) } != 0 {
        let word = unsafe { load32(frame, 44) as usize as *mut u8 };
        unsafe {
            store32(word, 0, load32(word, 0) | 1);
        }
    }
    unsafe {
        ptr::write(cursor, category);
        ptr::write(cursor.add(1), action);
        ptr::write(cursor.add(2), ptr::read(params) as u8);
        cursor = cursor.add(3);
    }
    if action == 1 {
        unsafe {
            store16(cursor, 0, ptr::read(params.add(1)));
            cursor = cursor.add(2);
        }
    }
    unsafe {
        store16(cursor, 0, ptr::read(params.add(2)));
        cursor = cursor.add(2);
        store16(cursor, 0, ptr::read(params.add(3)));
        cursor = cursor.add(2);
    }
    if action == 0 {
        unsafe {
            store16(cursor, 0, ptr::read(params.add(4)));
        }
    }
    unsafe {
        store32(frame, 20, 0x0009_0018);
    }
    if action == 1 {
        let state = unsafe {
            load32(node, 0x268 + usize::from(ptr::read(params.add(2)) & 0x3c)) as usize as *mut u8
        };
        if !state.is_null() {
            unsafe {
                store32(state, 0x1c, frame as usize as u32);
            }
        }
        let desc = unsafe { load32(frame, 44) as usize as *mut u8 };
        unsafe {
            store32(desc, 20, load32(desc, 20) | 0x2000);
        }
    }
    unsafe { ht_action_output_external(node, frame) }
}

#[cfg(port_name = "ieee80211_ampdu_request")]
static mut ADDBA_DIALOG_TOKEN: i32 = 0;

#[cfg(port_name = "ieee80211_ampdu_request")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ampdu_request(node: *mut u8, tid: u8) -> i32 {
    trace_entry!(ieee80211_ampdu_request);
    unsafe {
        ptr::read_volatile(0x6003_5000usize as *const u32);
    }
    if node.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                974u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let scaled = u32::from(tid) * 4;
    let slot = unsafe { node.add(580 + scaled as usize) };
    let mut state = unsafe { load32(slot, 0) as usize as *mut u8 };
    if state.is_null() {
        let allocate: unsafe extern "C" fn(usize) -> *mut u8 =
            unsafe { mem::transmute(osi_pointer(0x174)) };
        state = unsafe { allocate(120) };
        if state.is_null() {
            return 1;
        }
        unsafe {
            store32(state, 0, node as usize as u32);
            ptr::write(state.add(47), tid);
            store32(slot, 0, state as usize as u32);
        }
    }
    let mut flags = unsafe { load16(state, 44) };
    if flags & 8 == 0 {
        unsafe {
            store16(state, 44, flags | 8);
        }
    }
    let current = unsafe { ptr::read(&raw const ADDBA_DIALOG_TOKEN) };
    let token = current % 63 + 1;
    let sequence = unsafe { load16(node, 174 + usize::from(tid) * 2) };
    flags = unsafe { load16(state, 44) };
    unsafe {
        store16(state, 70, sequence);
    }
    let mut params = 0x1002u16 | ((scaled & 0x3c) as u16);
    if unsafe { load32(node, 12) } & 0x80000 != 0 {
        params |= 1;
    }
    let mut action = [token as u16, 0, params, 0, 0];
    unsafe {
        store16(state, 44, (flags & 0xffef) | 1);
        store16(state, 74, params >> 6);
        ptr::write(state.add(48), token as u8);
    }
    let timer = unsafe { state.add(4) };
    let disarm: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(osi_pointer(0xe4)) };
    let done: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(osi_pointer(0xe8)) };
    let set: unsafe extern "C" fn(*mut c_void, *const (), *mut c_void) =
        unsafe { mem::transmute(osi_pointer(0xec)) };
    let arm: unsafe extern "C" fn(*mut c_void, u32, bool) =
        unsafe { mem::transmute(osi_pointer(0xe0)) };
    unsafe {
        disarm(timer.cast());
        done(timer.cast());
        set(timer.cast(), addba_timeout as *const (), state.cast());
    }
    let delay = if unsafe { ptr::read(state.add(76)) } > 2 {
        10_000
    } else {
        1_000
    };
    unsafe {
        arm(timer.cast(), delay, false);
        store16(state, 44, load16(state, 44) | 2);
        ptr::write(&raw mut ADDBA_DIALOG_TOKEN, token);
        ptr::write(action.as_mut_ptr().add(4), load16(state, 70) << 4);
        ieee80211_send_action(node, 3, 0, action.as_mut_ptr().cast())
    }
}

#[cfg(port_name = "ampdu_dispatch")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ampdu_dispatch(node: *mut u8, buffer: *mut u8) {
    trace_entry!(ampdu_dispatch);
    let interface = if node.is_null() {
        ptr::null_mut()
    } else {
        unsafe { load32(node, 0) as usize as *mut u8 }
    };
    if interface.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                1291u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let descriptor = unsafe { load32(buffer, 0x2c) as usize as *mut u8 };
    unsafe {
        store32(descriptor, 0, load32(descriptor, 0) | 0x20);
    }
    if interface as usize as u32 == unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) } {
        unsafe {
            sta_input(interface.cast(), buffer.cast(), 0, 0);
        }
    } else {
        let table = unsafe { ptr::read(&raw const net80211_funcs) };
        let raw = unsafe { load32(table, 0x84) };
        let input: unsafe extern "C" fn(*mut c_void, *mut c_void, u32, u32, *mut u8) =
            unsafe { mem::transmute(raw as usize) };
        unsafe {
            input(interface.cast(), buffer.cast(), 0, 0, node);
        }
    }
}

#[cfg(port_name = "ieee80211_ht_attach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ht_attach(interface: *mut u8) {
    trace_entry!(ieee80211_ht_attach);
    let product = unsafe { load32(&raw const g_wifi_menuconfig, 0) }
        .wrapping_sub(1)
        .wrapping_mul(3);
    let window = (product as i32 / 2) as u8;
    let window_class = if window <= 15 {
        0
    } else if window <= 31 {
        1
    } else if window <= 63 {
        2
    } else {
        3
    };
    if interface.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                120u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let mut flags = if unsafe { ptr::read(&raw const g_phy_cap_rx_stbc) } == 1 {
        0x8408_0000
    } else {
        0x0408_0000
    };
    unsafe { ptr::write_volatile(interface.add(0x144).cast::<u32>(), flags) };
    let band = unsafe { chm_get_current_band() };
    let offset = if interface as usize as u32 == unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) } {
        0x29e
    } else {
        0x29a
    } + usize::from(band != 1);
    if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(offset)) } == 1 {
        flags &= !(0x0100_0000 | 0x0800_0000);
    } else if unsafe { ieee80211_is_40mhz_valid_bw(1) } != 0 {
        flags |= 0x0100_0000 | 0x0800_0000;
    }
    unsafe { ptr::write_volatile(interface.add(0x144).cast::<u32>(), flags) };
    if unsafe { load32(&raw const g_wifi_menuconfig, 28) } != 0 {
        flags |= 0x0020_0000;
        unsafe { ptr::write_volatile(interface.add(0x144).cast::<u32>(), flags) };
        let nonstation =
            u32::from(interface as usize as u32 != unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) });
        if unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x248)) } == 0 {
            let set: unsafe extern "C" fn(*mut c_void, *const (), *mut c_void) =
                unsafe { mem::transmute(osi_pointer(0xec)) };
            unsafe {
                set(
                    (&raw mut g_ic).cast::<u8>().add(0x24c).cast(),
                    ampdu_timeout_callback as *const (),
                    ptr::null_mut(),
                );
            }
        }
        let mask =
            unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x248)) } | 1u8.wrapping_shl(nonstation);
        unsafe {
            ptr::write((&raw mut g_ic).cast::<u8>().add(0x248), mask);
        }
    }
    if unsafe { load32(&raw const g_wifi_menuconfig, 32) } != 0 {
        flags |= 0x0010_0000;
    }
    if unsafe { load32(&raw const g_wifi_menuconfig, 76) } != 0 {
        flags |= 0x0040_0000;
    }
    unsafe {
        store32(interface, 0x144, flags | 0x0080_0000);
    }
    let mut caps = 0x100c | if flags & 0x8000_0000 != 0 { 0x100 } else { 0 };
    if flags & 0x0008_0000 != 0 {
        caps |= 0x0004_0000;
    }
    if flags & 0x0030_0000 != 0 {
        caps |= 0x0001_0000;
    }
    caps |= 0x0002_0000;
    unsafe {
        store32(interface, 0x14c, caps);
        store32(interface, 0x150, 0x0101_0000);
        store16(interface, 0x148, window_class);
    }
    unsafe {
        ic_register_tx_cb(addba_response_callback, 13, 1);
        ieee80211_recv_action_register(3, 2, recv_delba_callback);
        ieee80211_recv_action_register(3, 0, recv_addba_request_callback);
        ieee80211_send_action_register(3, 1, send_addba_callback);
        ieee80211_send_action_register(3, 0, send_addba_callback);
        ieee80211_recv_action_register(3, 1, recv_addba_response_callback);
        ieee80211_send_action_register(3, 2, ht_send_action_ba_delba);
        ieee80211_recv_action_register(4, 0, public_recv_action_ht2040_coex);
    }
}

#[cfg(port_name = "addba_response_txcb")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn addba_response_txcb(buffer: *mut u8) {
    trace_entry!(addba_response_txcb);
    if buffer.is_null() {
        unsafe { wifi_log(1, 1024, 1, c"addba response invalid param".as_ptr().cast()) };
        return;
    }
    let descriptor = unsafe { load32(buffer, 0x2c) as usize as *mut u8 };
    let interface = (unsafe { load32(descriptor, 16) } >> 19) & 1;
    let link = unsafe { load32(buffer, 4) as usize as *mut u8 };
    let frame = unsafe { load32(link, 4) as usize as *mut u8 };
    let address = unsafe { frame.add(4) };
    let node = if interface == 0 {
        let vap = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
        if vap.is_null() {
            unsafe {
                wifi_log(
                    1,
                    1024,
                    1,
                    c"addba response cb: sta conn deleted".as_ptr().cast(),
                )
            };
            return;
        }
        let candidate = unsafe { load32(vap, 0xe4) as usize as *mut u8 };
        if candidate.is_null() {
            unsafe {
                wifi_log(
                    1,
                    1024,
                    1,
                    c"addba response cb: sta bss deleted".as_ptr().cast(),
                )
            };
            return;
        }
        let mut position = 0usize;
        while position < 6 {
            if unsafe { ptr::read(address.add(position)) != ptr::read(candidate.add(4 + position)) }
            {
                unsafe {
                    let peer = candidate.add(4);
                    wifi_log(
                        1,
                        1024,
                        1,
                        c"addba response cb: bssid change from %02x:%02x:%02x:%02x:%02x:%02x to %02x:%02x:%02x:%02x:%02x:%02x"
                            .as_ptr()
                            .cast(),
                        u32::from(ptr::read(address)),
                        u32::from(ptr::read(address.add(1))),
                        u32::from(ptr::read(address.add(2))),
                        u32::from(ptr::read(address.add(3))),
                        u32::from(ptr::read(address.add(4))),
                        u32::from(ptr::read(address.add(5))),
                        u32::from(ptr::read(peer)),
                        u32::from(ptr::read(peer.add(1))),
                        u32::from(ptr::read(peer.add(2))),
                        u32::from(ptr::read(peer.add(3))),
                        u32::from(ptr::read(peer.add(4))),
                        u32::from(ptr::read(peer.add(5))),
                    )
                };
                return;
            }
            position += 1;
        }
        candidate
    } else {
        if unsafe { load32((&raw const g_ic).cast::<u8>(), 0x14) } == 0 {
            unsafe {
                wifi_log(
                    1,
                    1024,
                    1,
                    c"addba response cb: ap conn deleted".as_ptr().cast(),
                )
            };
            return;
        }
        let candidate = unsafe { cnx_node_search(address) };
        if candidate.is_null() {
            unsafe {
                wifi_log(
                    1,
                    1024,
                    1,
                    c"addba response cb: ap bss deleted".as_ptr().cast(),
                )
            };
            return;
        }
        candidate
    };
    let mut state = ptr::null_mut();
    let tid = unsafe { addba_get_rap_external(node, buffer.cast(), &raw mut state) };
    if state.is_null() || tid == -1 {
        return;
    }
    let flags = unsafe { load32(state, 0) };
    if flags & 2 == 0 {
        return;
    }
    let status = unsafe { ptr::read(state.add(0x25)) };
    if status != 0 {
        unsafe {
            wifi_log(
                1,
                1024,
                1,
                c"addba response cb: status %d not success, no need to configure hardware"
                    .as_ptr()
                    .cast(),
                u32::from(status),
            )
        };
        return;
    }
    let index = unsafe { load32(state, 0x20) as u8 };
    let hardware = unsafe { ptr::read(descriptor.add(19)) };
    unsafe {
        store32(state, 0, (flags & !2) | 0x44);
        ptr::write(state.add(0x24), hardware);
        store32(state, 0x1c, 0);
        ic_add_rx_ba(
            interface as u8,
            index,
            node.add(4),
            tid as u8,
            load16(state, 0x0c),
            64,
        );
    }
}

#[cfg(port_name = "ieee80211_ampdu_reorder")]
unsafe fn recycle_reordered(buffer: *mut u8) -> i32 {
    unsafe { ic_ebuf_recycle_rx(buffer.cast()) };
    1
}

#[cfg(port_name = "ieee80211_ampdu_reorder")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ampdu_reorder(node: *mut u8, receive: *mut u8) -> i32 {
    trace_entry!(ieee80211_ampdu_reorder);
    if node.is_null() || receive.is_null() {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                1690u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let descriptor = unsafe { load32(receive, 4) as usize as *mut u8 };
    let frame = unsafe { load32(descriptor, 4) as usize as *mut u8 };
    if unsafe { ptr::read(frame) } != 0x88 {
        return 0;
    }
    let fc1 = unsafe { ptr::read(frame.add(1)) };
    let tid = unsafe { ptr::read(frame.add(if fc1 & 3 == 3 { 30 } else { 24 })) } & 15;
    if tid & 8 != 0 {
        unsafe {
            wifi_log(
                1,
                1024,
                2,
                c"discard, invalid tid=%d".as_ptr().cast(),
                u32::from(tid),
            );
        }
        return unsafe { recycle_reordered(receive) };
    }
    let state = unsafe { load32(node, 616 + usize::from(tid) * 4) as usize as *mut u8 };
    if state.is_null() {
        return 0;
    }
    let mut flags = unsafe { load32(state, 0) };
    if flags & 4 == 0 {
        return 0;
    }
    let sequence_control = unsafe { load16(frame, 22) };
    if sequence_control & 15 != 0 || fc1 & 4 != 0 {
        unsafe {
            wifi_log(
                1,
                1024,
                2,
                c"discard: fragments not support, i_seq:0x%x, frag:0x%x"
                    .as_ptr()
                    .cast(),
                u32::from(sequence_control),
                u32::from(sequence_control & 15),
            );
        }
        return unsafe { recycle_reordered(receive) };
    }
    let sequence = sequence_control >> 4;
    if unsafe { ptr::read(frame.add(4)) } & 1 != 0 {
        unsafe {
            ampdu_process_multicast_address_qos_frame(state, sequence);
        }
        return 0;
    }
    unsafe {
        store32(state, 20, load32(state, 20).wrapping_add(1));
    }
    let metadata = unsafe { load32(receive, 44) as usize as *mut u8 };
    let mut reset_pending = false;
    if unsafe { load32(metadata, 0) } & 16 != 0 && flags & 64 != 0 {
        flags &= !64;
        unsafe {
            store32(state, 0, flags);
        }
        reset_pending = true;
    }
    loop {
        let start = unsafe { load16(state, 12) };
        if start == sequence {
            if unsafe { load16(state, 8) } != 0 {
                unsafe {
                    ampdu_dispatch_external(node, receive);
                    ampdu_dispatch_as_many_as_possible(state, node);
                }
                return 1;
            }
            unsafe {
                store16(state, 12, sequence.wrapping_add(1) & 0xfff);
            }
            return 0;
        }
        let window = unsafe { load16(state, 14) };
        let delta = u32::from(sequence)
            .wrapping_add(4096)
            .wrapping_sub(u32::from(start))
            & 0xfff;
        if delta < u32::from(window) {
            let offset = delta.wrapping_mul(4) as usize;
            let queue = unsafe { load32(state, 24) as usize as *mut u8 };
            if unsafe { load32(queue, offset) } != 0 {
                return unsafe { recycle_reordered(receive) };
            }
            if unsafe { load16(state, 8) } == 0 {
                unsafe {
                    ieee80211_ampdu_start_age_timer(300_000);
                }
            }
            unsafe {
                store32(queue, offset, receive as usize as u32);
                store16(state, 8, load16(state, 8).wrapping_add(1));
                store32(
                    state,
                    4,
                    load32(state, 4).wrapping_add(u32::from(load16(receive, 22))),
                );
            }
            return 1;
        }
        if delta & 0x800 == 0 {
            let next = u32::from(sequence)
                .wrapping_add(4097)
                .wrapping_sub(u32::from(window))
                & 0xfff;
            unsafe {
                ampdu_dispatch_upto(node, state, next as u16);
            }
            continue;
        }
        if reset_pending {
            unsafe {
                ampdu_dispatch_all(node, state);
            }
            let initial = unsafe { load16(state, 10) };
            unsafe {
                store16(state, 12, initial);
            }
            if u32::from(sequence)
                .wrapping_add(4096)
                .wrapping_sub(u32::from(initial))
                & 0x800
                != 0
            {
                let next = u32::from(sequence)
                    .wrapping_add(4097)
                    .wrapping_sub(u32::from(unsafe { load16(state, 14) }))
                    & 0xfff;
                unsafe {
                    store16(state, 12, next as u16);
                }
            }
            unsafe {
                ic_reset_rx_ba(ptr::read(state.add(32)), tid, load16(state, 12), 64);
            }
            reset_pending = false;
            continue;
        }
        if unsafe { load32(metadata, 0) } & 16 == 0 && unsafe { load32(state, 0) } & 64 != 0 {
            unsafe {
                ampdu_dispatch_all(node, state);
                store16(state, 12, sequence);
            }
            continue;
        }
        unsafe {
            store16(
                (&raw mut g_hmac_cnt),
                56,
                load16(&raw const g_hmac_cnt, 56).wrapping_add(1),
            );
        }
        return unsafe { recycle_reordered(receive) };
    }
}

#[cfg(port_name = "ieee80211_update_channel")]
fn secondary_fits(primary: u8, secondary: u8) -> bool {
    match secondary {
        1 => primary.wrapping_sub(1) <= 8,
        2 => primary.wrapping_sub(5) <= 8,
        _ => false,
    }
}

#[cfg(port_name = "ieee80211_update_channel")]
unsafe fn ap_peer(access_point: *mut u8, index: u32) -> *mut u8 {
    let offset =
        (if index <= 10 { 0xecusize } else { 0x204usize }).wrapping_add(index as usize * 4);
    unsafe { load32(access_point, offset) as usize as *mut u8 }
}

#[cfg(port_name = "ieee80211_update_channel")]
unsafe fn update_ap_channel(access_point: *mut u8, channel: *mut u8) {
    let mut primary = unsafe { ptr::read(channel) };
    let saved_mode = unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x2a2)) };
    if primary.wrapping_sub(1) > 13 {
        unsafe {
            wifi_log(
                1,
                2048,
                1,
                c"%s %d\n".as_ptr().cast(),
                c"ieee80211_ht.c".as_ptr(),
                2225u32,
            )
        };
        loop {
            core::hint::spin_loop();
        }
    }
    let old_primary = unsafe { ptr::read(access_point.add(0x142)) };
    let old_secondary = unsafe { ptr::read(access_point.add(0x143)) };
    let changed = primary != old_primary;
    if changed {
        unsafe {
            ptr::write(access_point.add(0x142), primary);
        }
    }
    if old_secondary != 0 {
        let secondary = unsafe { ptr::read(channel.add(1)) };
        if secondary == 0 {
            if !changed {
                return;
            }
            unsafe {
                chm_set_snd_chan(access_point.add(0x142));
            }
        } else if secondary == old_secondary {
            if !changed {
                return;
            }
        } else {
            unsafe {
                ptr::write(access_point.add(0x143), secondary);
            }
        }
    } else if !changed {
        return;
    }
    unsafe {
        wifi_log(
            1,
            16384,
            3,
            c"ap channel adjust o:%u,%u n:%u,%u".as_ptr().cast(),
            u32::from(old_primary),
            u32::from(old_secondary),
            u32::from(ptr::read(access_point.add(0x142))),
            u32::from(ptr::read(access_point.add(0x143))),
        );
    }
    if unsafe { ptr::read(access_point.add(0x142)) } == 14 {
        unsafe {
            ptr::write(access_point.add(0x154), 1);
            ptr::write(access_point.add(0x143), 0);
            ieee80211_phy_init(access_point, 1, 1);
            ht_deattach_external(access_point);
            ieee80211_set_phy_bw(1, 1, 1);
        }
    }
    primary = unsafe { ptr::read(access_point.add(0x142)) };
    if old_primary == 14 && saved_mode != 1 {
        let band = 1 + u32::from(primary > old_primary);
        unsafe {
            ptr::write(access_point.add(0x154), saved_mode);
            ieee80211_phy_init(access_point, band, u32::from(saved_mode));
        }
        if saved_mode == 3 {
            unsafe {
                ht_attach_external(access_point);
            }
        }
        let secondary = unsafe { ptr::read(channel.add(1)) };
        if secondary != 0 {
            unsafe {
                ptr::write(access_point.add(0x143), secondary);
                ieee80211_set_phy_bw(1, 2, band);
            }
        }
    }
    if unsafe { ieee80211_is_40mhz_valid_bw(u32::from(ptr::read(access_point.add(0x142)))) } == 0 {
        unsafe {
            wifi_log(
                1,
                4,
                3,
                c"40Mhz not supported, updated bw to 20Mhz".as_ptr().cast(),
            );
            ptr::write(access_point.add(0x143), 0);
        }
    }
    let nvs = unsafe { ptr::read(&raw const g_wifi_nvs) };
    let limit = unsafe { ptr::read(nvs.add(0x3f6)) };
    let mut index = 1u32;
    while index <= u32::from(limit) {
        let peer = unsafe { ap_peer(access_point, index) };
        if !peer.is_null() && unsafe { load16(peer, 0x26) } != 0 {
            let ap_primary = unsafe { ptr::read(access_point.add(0x142)) };
            let peer_secondary = unsafe { ptr::read(peer.add(0xac)) };
            unsafe {
                ptr::write(peer.add(0xab), ap_primary);
            }
            let ap_secondary = unsafe { ptr::read(access_point.add(0x143)) };
            if secondary_fits(ap_primary, peer_secondary) {
                unsafe {
                    ptr::write(peer.add(0xac), ap_secondary);
                }
                if ap_secondary == 0 {
                    let phy = unsafe { ieee80211_phy_type_get(peer) } as u8;
                    unsafe {
                        ic_update_trc_params(
                            1,
                            u32::from(ptr::read(peer.add(0x26))),
                            u32::from(phy),
                            u32::from(ptr::read(peer.add(0x15e))),
                        );
                    }
                }
            }
        }
        index += 1;
    }
}

#[cfg(port_name = "ieee80211_update_channel")]
unsafe fn reconcile_ap_peers(access_point: *mut u8) {
    let nvs = unsafe { ptr::read(&raw const g_wifi_nvs) };
    let limit = unsafe { ptr::read(nvs.add(0x3f6)) };
    let mut index = 1u32;
    while index <= u32::from(limit) {
        let peer = unsafe { ap_peer(access_point, index) };
        if !peer.is_null() && unsafe { load16(peer, 0x26) } != 0 {
            let secondary = unsafe { ptr::read(peer.add(0xac)) };
            if (secondary == 1 || secondary == 2)
                && secondary_fits(unsafe { ptr::read(peer.add(0xab)) }, secondary)
                && unsafe { ptr::read(access_point.add(0x143)) } == 0
            {
                unsafe {
                    ptr::write(peer.add(0xac), 0);
                }
            } else if unsafe { load16(peer, 0x15c) } & 2 != 0 && secondary == 0 {
                let ap_secondary = unsafe { ptr::read(access_point.add(0x143)) };
                if (ap_secondary == 1 || ap_secondary == 2)
                    && secondary_fits(unsafe { ptr::read(access_point.add(0x142)) }, ap_secondary)
                {
                    unsafe {
                        ptr::write(peer.add(0xac), ap_secondary);
                    }
                }
            }
        }
        index += 1;
    }
}

#[cfg(port_name = "ieee80211_update_channel")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_update_channel(requested: *mut u8) {
    trace_entry!(ieee80211_update_channel);
    let home = unsafe { chm_get_home_channel() };
    let mut next_home = [0u8; 2];
    let saved_ap = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x14) as usize as *mut u8 };
    let saved_station = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    if !requested.is_null()
        && unsafe { ptr::read(requested.add(1)) } != 0
        && unsafe { ieee80211_is_40mhz_valid_bw(u32::from(ptr::read(requested))) } == 0
    {
        unsafe {
            wifi_log(
                1,
                4,
                2,
                c"40Mhz not supported, updated bw to 20Mhz".as_ptr().cast(),
            );
            ptr::write(requested.add(1), 0);
        }
    }
    if !saved_ap.is_null() {
        let mut channel = requested;
        if channel.is_null() && !saved_station.is_null() {
            let bss = unsafe { load32(saved_station, 0xe4) as usize as *mut u8 };
            if !bss.is_null() && unsafe { load32(saved_station, 0x98) } != 0 {
                channel = unsafe { bss.add(0xab) };
            }
        }
        if !channel.is_null() {
            unsafe {
                update_ap_channel(saved_ap, channel);
            }
        }
    }
    if !saved_ap.is_null() {
        unsafe {
            reconcile_ap_peers(saved_ap);
        }
    }
    let callback_primary;
    if !saved_ap.is_null() {
        unsafe {
            ptr::write(next_home.as_mut_ptr(), ptr::read(saved_ap.add(0x142)));
        }
        callback_primary = unsafe { ptr::read(next_home.as_ptr()) };
    } else if !saved_station.is_null() {
        unsafe {
            ptr::write(next_home.as_mut_ptr(), ptr::read(saved_station.add(0x142)));
        }
        callback_primary = if requested.is_null() {
            0
        } else {
            unsafe { ptr::read(next_home.as_ptr()) }
        };
    } else {
        return;
    }
    if unsafe { has_ht40_bss_external() } != 0 {
        let ap_secondary = if saved_ap.is_null() {
            0
        } else {
            unsafe { ptr::read(saved_ap.add(0x143)) }
        };
        if !saved_ap.is_null()
            && (ap_secondary == 1 || ap_secondary == 2)
            && secondary_fits(unsafe { ptr::read(saved_ap.add(0x142)) }, ap_secondary)
        {
            unsafe {
                ptr::write(next_home.as_mut_ptr().add(1), ap_secondary);
            }
        } else if !saved_station.is_null() {
            let bss = unsafe { load32(saved_station, 0xe4) as usize as *mut u8 };
            if !bss.is_null() {
                unsafe {
                    ptr::write(next_home.as_mut_ptr().add(1), ptr::read(bss.add(0xac)));
                }
            }
        }
    } else if !requested.is_null() {
        let secondary = unsafe { ptr::read(requested.add(1)) };
        if (secondary == 1 || secondary == 2)
            && secondary_fits(unsafe { ptr::read(requested) }, secondary)
        {
            unsafe {
                ptr::write(next_home.as_mut_ptr().add(1), secondary);
            }
        }
    }
    let callback: unsafe extern "C" fn(u8, u8) -> i32 =
        unsafe { mem::transmute(osi_pointer(0x1a0)) };
    unsafe {
        callback(
            callback_primary,
            if callback_primary == 0 {
                0
            } else {
                ptr::read(next_home.as_ptr().add(1))
            },
        );
    }
    let new_primary = unsafe { ptr::read(next_home.as_ptr()) };
    let new_secondary = unsafe { ptr::read(next_home.as_ptr().add(1)) };
    if new_primary == unsafe { ptr::read(home) }
        && new_secondary == unsafe { ptr::read(home.add(1)) }
    {
        return;
    }
    let nvs = unsafe { ptr::read(&raw const g_wifi_nvs) };
    let ap_primary = if saved_ap.is_null() {
        255
    } else {
        unsafe { ptr::read(saved_ap.add(0x142)) }
    };
    let ap_secondary = if saved_ap.is_null() {
        255
    } else {
        unsafe { ptr::read(saved_ap.add(0x143)) }
    };
    let sta_primary = if saved_station.is_null() {
        255
    } else {
        unsafe { ptr::read(saved_station.add(0x142)) }
    };
    let sta_secondary = if saved_station.is_null() {
        255
    } else {
        unsafe { ptr::read(saved_station.add(0x143)) }
    };
    unsafe {
        wifi_log(
            1,
            4,
            3,
            c"new:<%d,%d>, old:<%d,%d>, ap:<%d,%d>, sta:<%d,%d>, prof:%d, snd_ch_cfg:0x%x"
                .as_ptr()
                .cast(),
            u32::from(new_primary),
            u32::from(new_secondary),
            u32::from(ptr::read(home)),
            u32::from(ptr::read(home.add(1))),
            u32::from(ap_primary),
            u32::from(ap_secondary),
            u32::from(sta_primary),
            u32::from(sta_secondary),
            u32::from(ptr::read(nvs.add(0x3f3))),
            0u32,
        );
        chm_set_home_channel(next_home.as_mut_ptr());
    }
    if unsafe { ptr::read((&raw const gScanStruct).add(0x46)) } & 1 != 0 {
        unsafe {
            wifi_log(
                1,
                8,
                3,
                c"scan in process, ignore set current channel"
                    .as_ptr()
                    .cast(),
            );
        }
    } else {
        unsafe {
            chm_set_current_channel(next_home.as_mut_ptr());
        }
    }
}
