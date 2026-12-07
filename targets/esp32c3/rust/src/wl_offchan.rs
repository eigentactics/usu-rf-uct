// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Remain-on-channel and off-channel action-frame state machines.

use core::{ffi::c_void, mem, ptr};

unsafe extern "C" {
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static mut g_chm: *mut u8;
    static mut g_offchan_ctx: u8;
    static mut g_offchan_current_op_id: u8;
    static mut g_offchan_packet_lifetime: u32;
    static mut offchan_tx_progress_in: u8;
    static mut g_osi_funcs_p: *mut u8;
    static g_mt: u8;
    static mut g_wifi_global_lock: *mut c_void;
    static ieee80211_ethbroadcast: u8;
    static mut s_global_offchan_seq: u16;

    fn memset(destination: *mut c_void, value: i32, count: usize) -> *mut c_void;
    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
    fn wifi_log(first: u32, module: u32, level: u32, format: *const u8, ...);
    fn offchan_in_progress() -> i32;
    fn wifi_check_chan_param(channel: u8, secondary: u32) -> i32;
    fn chm_acquire_lock(priority: u32, callback: *const (), context: *mut c_void) -> i32;
    fn chm_release_lock();
    fn chm_cancel_op();
    fn chm_get_current_channel() -> *mut u8;
    fn chm_get_home_channel() -> *mut u8;
    fn chm_return_home_channel();
    fn chm_start_op(
        channel: *const u8,
        minimum: u32,
        maximum: u32,
        start: *const (),
        end: *const (),
        argument: *mut c_void,
    ) -> i32;
    fn pm_wake_up();
    fn pm_wake_done();
    fn pm_on_channel();
    fn pm_offchan_ready_or_defer(callback: *const (), argument: *mut c_void) -> i32;
    fn pm_offchan_is_waiting() -> i32;
    fn pm_offchan_execute_ready_cb(status: u32);
    fn sta_reset_beacon_timeout();
    fn wifi_set_rx_policy(policy: u32) -> i32;
    fn ieee80211_sta_is_connected() -> i32;
    fn ftm_initiator_offchan_negotiate_sess() -> i32;
    fn wifi_event_post(event: u32, data: *mut c_void, size: u32);
    fn offchan_send_action_tx_status(interface: u32, status: u32);
    fn ic_ebuf_recycle_tx(buffer: *mut u8);
    fn memcmp(first: *const c_void, second: *const c_void, count: usize) -> i32;
    fn mt_get_peer_info(address: *mut u8) -> *mut u8;
    fn ieee80211_construct_action_vendor_spec(
        interface: u32,
        address: *mut u8,
        data: *mut u8,
        length: u32,
        enabled: u32,
        peer_value: u32,
        output: *mut *mut c_void,
    ) -> i32;
    fn wifi_get_macaddr(interface: u32, address: *mut u8) -> i32;
    fn cnx_node_search(address: *const u8) -> *mut u8;
    fn ieee80211_get_robustmgtframe(
        body: *mut *mut u8,
        headroom: u32,
        length: u32,
        node: *mut u8,
    ) -> *mut u8;
    fn ieee80211_getmgtframe(body: *mut *mut u8, headroom: u32, length: u32) -> *mut u8;
    fn ieee80211_set_tx_desc(
        node: *mut u8,
        buffer: *mut u8,
        kind: u32,
        flags: u32,
        final_value: u32,
    );
    fn ieee80211_setup_robust_mgmtframe(node: *mut u8, buffer: *mut u8);
    fn ieee80211_post_hmac_tx(buffer: *mut c_void);
    #[link_name = "roc_op_start"]
    fn roc_op_start_external();
    #[link_name = "roc_op_end"]
    fn roc_op_end_external(argument: *mut c_void, status: u32);
    #[link_name = "offchan_txop_start"]
    fn offchan_txop_start_external(request: *mut u8);
    #[link_name = "offchan_txop_end"]
    fn offchan_txop_end_external(argument: *mut c_void, status: u32);
    #[link_name = "offchan_action_tx_sess_handler"]
    fn action_tx_session_external(session: *mut u8, status: u32);
}

#[inline(always)]
unsafe fn load8(base: *const u8, offset: usize) -> u8 {
    unsafe { ptr::read(base.add(offset)) }
}

#[inline(always)]
unsafe fn load16(base: *const u8, offset: usize) -> u16 {
    unsafe { ptr::read_unaligned(base.add(offset).cast::<u16>()) }
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_unaligned(base.add(offset).cast::<u32>()) }
}

#[inline(always)]
unsafe fn store8(base: *mut u8, offset: usize, value: u8) {
    unsafe { ptr::write(base.add(offset), value) };
}

#[inline(always)]
unsafe fn store16(base: *mut u8, offset: usize, value: u16) {
    unsafe { ptr::write_unaligned(base.add(offset).cast::<u16>(), value) };
}

#[inline(always)]
unsafe fn store32(base: *mut u8, offset: usize, value: u32) {
    unsafe { ptr::write_unaligned(base.add(offset).cast::<u32>(), value) };
}

#[inline(always)]
fn ctx() -> *mut u8 {
    (&raw mut g_offchan_ctx).cast()
}

#[inline(always)]
unsafe fn osi() -> *mut u8 {
    unsafe { ptr::read(&raw const g_osi_funcs_p) }
}

#[inline(always)]
unsafe fn osi_fn<T: Copy>(offset: usize) -> T {
    let address = unsafe { load32(osi(), offset) };
    unsafe { mem::transmute_copy::<usize, T>(&(address as usize)) }
}

#[cfg(port_name = "offchan_trigger_in_progress")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn offchan_trigger_in_progress(trigger: u8) -> i32 {
    trace_entry!(offchan_trigger_in_progress);
    i32::from(unsafe { offchan_in_progress() } != 0 && unsafe { load8(ctx(), 0x18) } == trigger)
}

#[cfg(port_name = "offchan_action_tx_sess_handler")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn offchan_action_tx_sess_handler(session: *mut u8, state: u32) {
    trace_entry!(offchan_action_tx_sess_handler);
    if state > 1 {
        unsafe {
            wifi_log(
                1,
                2,
                4,
                c"Offchan action tx operation was cancelled".as_ptr().cast(),
            )
        };
        if session.is_null() {
            return;
        }
    } else {
        let channel = [unsafe { load8(session, 4) }, unsafe { load32(session, 12) }
            as u8];
        let wait = unsafe { load32(session, 8) };
        unsafe { store8(ctx(), 0, 1) };
        let request = unsafe { load32(session, 0) as usize as *mut c_void };
        if unsafe {
            chm_start_op(
                channel.as_ptr(),
                0,
                wait,
                offchan_txop_start_external as *const (),
                offchan_txop_end_external as *const (),
                request,
            )
        } != 0
        {
            unsafe {
                offchan_txop_end_external(request, 4);
                wifi_log(
                    1,
                    2,
                    1,
                    c"Offchan action tx operation start failed".as_ptr().cast(),
                );
            }
        } else {
            unsafe {
                wifi_log(
                    1,
                    2,
                    4,
                    c"Offchan action tx operation started".as_ptr().cast(),
                )
            };
        }
    }
    let free: unsafe extern "C" fn(*mut c_void) = unsafe { osi_fn(176) };
    unsafe { free(session.cast()) };
}

#[cfg(port_name = "roc_sess_handler")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn roc_sess_handler(session: *mut u8, result: u32) {
    trace_entry!(roc_sess_handler);
    if result > 1 {
        unsafe { wifi_log(1, 2, 4, c"ROC operation was cancelled".as_ptr().cast()) };
        if session.is_null() {
            return;
        }
    } else {
        let channel = [unsafe { load8(session, 0) }, unsafe { load32(session, 12) }
            as u8];
        unsafe { store8(ctx(), 1, 1) };
        let argument = unsafe { load32(session, 8) as usize as *mut c_void };
        if unsafe {
            chm_start_op(
                channel.as_ptr(),
                0,
                load32(session, 4),
                roc_op_start_external as *const (),
                roc_op_end_external as *const (),
                argument,
            )
        } == 0
        {
            unsafe { wifi_log(1, 2, 4, c"ROC operation started!".as_ptr().cast()) };
        } else {
            unsafe { chm_release_lock() };
            let mut event = [0u8; 12];
            unsafe {
                store32(event.as_mut_ptr(), 0, load32(ctx(), 4));
                store32(event.as_mut_ptr(), 4, 1);
                store8(event.as_mut_ptr(), 8, load8(ctx(), 12));
                store8(event.as_mut_ptr(), 9, load8(ctx(), 2));
            }
            let callback = unsafe { load32(ctx(), 0x10) };
            if callback != 0 {
                unsafe {
                    wifi_log(
                        1,
                        2,
                        4,
                        c"ROC: Running registered roc done cb for ROC operation with ID %d"
                            .as_ptr()
                            .cast(),
                        u32::from(event[8]),
                    )
                };
                let done: unsafe extern "C" fn(u32, u8, u32) =
                    unsafe { mem::transmute(callback as usize) };
                unsafe { done(load32(event.as_ptr(), 0), event[8], 1) };
                unsafe { store32(ctx(), 0x10, 0) };
            } else {
                unsafe {
                    wifi_log(
                        1,
                        2,
                        4,
                        c"ROC: Posting ROC done event for ROC operation with ID %d"
                            .as_ptr()
                            .cast(),
                        u32::from(event[8]),
                    );
                    wifi_event_post(20, event.as_mut_ptr().cast(), 12);
                }
            }
            unsafe {
                if load8(ctx(), 0x1b) == 0 {
                    pm_on_channel();
                }
                pm_wake_done();
                memset(ctx().cast(), 0, 28);
                wifi_log(1, 2, 1, c"ROC operation start failed".as_ptr().cast());
            }
        }
    }
    let free: unsafe extern "C" fn(*mut c_void) = unsafe { osi_fn(176) };
    unsafe { free(session.cast()) };
}

#[cfg(port_name = "roc_op_start")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn roc_op_start() {
    trace_entry!(roc_op_start);
    let sta = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    if !sta.is_null() && unsafe { load8(sta, 0x94) } != 0 {
        unsafe {
            wifi_log(
                1,
                2,
                2,
                c"ROC: probe recovery in progress, cancelling operation"
                    .as_ptr()
                    .cast(),
            );
            chm_cancel_op();
        }
        return;
    }
    unsafe {
        wifi_log(1, 12, 4, c"filter: set rx policy=%d".as_ptr().cast(), 13u32);
        let _ = wifi_set_rx_policy(13);
    }
    if !sta.is_null()
        && unsafe { load32(sta, 0xe4) } != 0
        && unsafe { ieee80211_sta_is_connected() } != 0
    {
        let disarm: unsafe extern "C" fn(*mut c_void) = unsafe { osi_fn(228) };
        unsafe { disarm(sta.add(0x18).cast()) };
    }
    let mut now = [0u8; 16];
    let get_time: unsafe extern "C" fn(*mut u8) -> i32 = unsafe { osi_fn(320) };
    unsafe {
        let _ = chm_get_current_channel();
        let _ = get_time(now.as_mut_ptr());
    }
    if unsafe { load8(ctx(), 0x18) } == 2 {
        let status = unsafe { ftm_initiator_offchan_negotiate_sess() };
        if status != 0 {
            unsafe {
                wifi_log(
                    1,
                    2,
                    1,
                    c"ROC: FTM negotiation failed with error 0x%x, canceling operation"
                        .as_ptr()
                        .cast(),
                    status,
                );
                chm_cancel_op();
            }
        }
    }
}

#[cfg(port_name = "roc_op_end")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn roc_op_end(_argument: *mut c_void, status: u32) {
    trace_entry!(roc_op_end);
    if unsafe { pm_offchan_is_waiting() } != 0 {
        unsafe { pm_offchan_execute_ready_cb(4) };
    }
    let mut now = [0u8; 16];
    let get_time: unsafe extern "C" fn(*mut u8) -> i32 = unsafe { osi_fn(320) };
    unsafe {
        let _ = chm_get_home_channel();
        let _ = get_time(now.as_mut_ptr());
        chm_return_home_channel();
        chm_release_lock();
    }
    if unsafe { load8(ctx(), 0x1b) } == 0 {
        unsafe { pm_on_channel() };
    }
    unsafe {
        pm_wake_done();
        sta_reset_beacon_timeout();
    }
    if unsafe { load8((&raw const g_ic).cast::<u8>(), 0x2b0) } == 13 {
        let saved = unsafe { load8(ctx(), 0x1a) };
        unsafe {
            wifi_log(
                1,
                12,
                4,
                c"filter: set rx policy=%d".as_ptr().cast(),
                u32::from(saved),
            );
            let _ = wifi_set_rx_policy(u32::from(saved));
        }
    }
    if unsafe { load8(ctx(), 0x18) } != 2 {
        let id = unsafe { load8(ctx(), 12) };
        let callback = unsafe { load32(ctx(), 0x10) };
        if callback != 0 {
            unsafe {
                wifi_log(
                    1,
                    2,
                    4,
                    c"ROC: Running registered roc done cb for ROC operation with ID %d"
                        .as_ptr()
                        .cast(),
                    u32::from(id),
                )
            };
            let done: unsafe extern "C" fn(u32, u8, bool) =
                unsafe { mem::transmute(callback as usize) };
            unsafe { done(load32(ctx(), 4), id, status != 0) };
        } else {
            let mut event = [0u8; 12];
            unsafe {
                store32(event.as_mut_ptr(), 0, load32(ctx(), 4));
                store32(event.as_mut_ptr(), 4, u32::from(status != 0));
                store8(event.as_mut_ptr(), 8, id);
                store8(event.as_mut_ptr(), 9, load8(ctx(), 2));
            }
            unsafe {
                wifi_log(
                    1,
                    2,
                    4,
                    c"ROC: Posting ROC done event for ROC operation with ID %d"
                        .as_ptr()
                        .cast(),
                    u32::from(id),
                );
                wifi_event_post(20, event.as_mut_ptr().cast(), 12);
            }
        }
    }
    unsafe { memset(ctx().cast(), 0, 28) };
}

#[cfg(port_name = "offchan_txop_end")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn offchan_txop_end(argument: *mut c_void, reason: u32) {
    trace_entry!(offchan_txop_end);
    if unsafe { pm_offchan_is_waiting() } != 0 {
        unsafe { pm_offchan_execute_ready_cb(4) };
    }
    let home = unsafe { chm_get_home_channel() };
    let mut now = [0u8; 16];
    let get_time: unsafe extern "C" fn(*mut u8) -> i32 = unsafe { osi_fn(320) };
    unsafe {
        let _ = get_time(now.as_mut_ptr());
        wifi_log(
            1,
            2,
            4,
            c"OFFCHAN-Tx: Ending op at %llu.%llu, returning to Channel %u"
                .as_ptr()
                .cast(),
            load32(now.as_ptr(), 0),
            load32(now.as_ptr(), 4),
            load32(now.as_ptr(), 8),
            load32(now.as_ptr(), 12),
            u32::from(load8(home, 0)),
        );
    }
    let head = (&raw mut g_ic).cast::<u8>().wrapping_add(420);
    let tail = (&raw mut g_ic).cast::<u8>().wrapping_add(424);
    let mut node = unsafe { load32(head, 0) as usize as *mut u8 };
    while !node.is_null() {
        let descriptor = unsafe { load32(node, 44) as usize as *const u8 };
        if unsafe { load32(descriptor, 0) } & 0x10000 != 0 {
            let first = unsafe { load32(head, 0) as usize as *mut u8 };
            if node == first {
                let next = unsafe { load32(first, 40) };
                unsafe {
                    store32(head, 0, next);
                }
                if next == 0 {
                    unsafe { store32(tail, 0, head as usize as u32) };
                }
            } else {
                let mut previous = first;
                while unsafe { load32(previous, 40) as usize as *mut u8 } != node {
                    previous = unsafe { load32(previous, 40) as usize as *mut u8 };
                }
                let next = unsafe { load32(node, 40) };
                unsafe {
                    store32(previous, 40, next);
                }
                if next == 0 {
                    unsafe { store32(tail, 0, previous.add(40) as usize as u32) };
                }
            }
            unsafe { ic_ebuf_recycle_tx(node) };
        }
        node = unsafe { load32(node, 40) as usize as *mut u8 };
    }
    unsafe {
        ptr::write_volatile(&raw mut offchan_tx_progress_in, 0);
        chm_return_home_channel();
    }
    if unsafe { load8(ctx(), 0x1b) } == 0 {
        unsafe { pm_on_channel() };
    }
    unsafe {
        pm_wake_done();
        sta_reset_beacon_timeout();
    }
    if reason == 4 {
        unsafe { offchan_send_action_tx_status(u32::from(load8(ctx(), 8)), 3) };
    } else if reason == 0 {
        unsafe { offchan_send_action_tx_status(u32::from(load8(ctx(), 8)), 2) };
    }
    unsafe { chm_release_lock() };
    if !argument.is_null() {
        let free: unsafe extern "C" fn(*mut c_void) = unsafe { osi_fn(176) };
        unsafe { free(argument) };
    }
    unsafe {
        memset(ctx().cast(), 0, 28);
        ptr::write_volatile(&raw mut g_offchan_packet_lifetime, 0);
    }
}

#[cfg(port_name = "offchan_action_tx_req")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn offchan_action_tx_req(request: *mut u8, trigger: u8) -> i32 {
    trace_entry!(offchan_action_tx_req);
    let kind = unsafe { load32(request, 0x0c) };
    let chm = unsafe { ptr::read(&raw const g_chm) };
    if kind == 0 {
        if unsafe { load32(chm, 0x1c) } == offchan_txop_end_external as usize as u32 {
            unsafe { chm_cancel_op() };
        }
        return 0;
    }
    if kind != 1 && kind != 2 {
        unsafe { wifi_log(1, 2, 1, c"Unknown type of action".as_ptr().cast()) };
        return -1;
    }
    let channel = unsafe { load8(request, 0x10) };
    let secondary = unsafe { load32(request, 0x14) };
    let wait = unsafe { load32(request, 0x18) };
    if unsafe { wifi_check_chan_param(channel, secondary) } == 0 {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"Offchan TX channel validation failed: primary=%d second=%d"
                    .as_ptr()
                    .cast(),
                u32::from(channel),
                secondary,
            )
        };
        return 0x102;
    }
    if wait == 0 {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"Offchan action tx wait_time_ms cannot be zero"
                    .as_ptr()
                    .cast(),
            )
        };
        return 0x102;
    }
    let sta = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    if kind == 1
        && unsafe { load32(request, 0) } == 0
        && !sta.is_null()
        && unsafe { load8(sta, 0x140) } == 1
    {
        unsafe {
            wifi_log(
                1,
                4,
                1,
                c"Do not req offchan action tx when sta is connecting, return error"
                    .as_ptr()
                    .cast(),
            )
        };
        return -1;
    }
    let zalloc: unsafe extern "C" fn(usize) -> *mut u8 = unsafe { osi_fn(372) };
    let free: unsafe extern "C" fn(*mut c_void) = unsafe { osi_fn(176) };
    let session = unsafe { zalloc(16) };
    if session.is_null() {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"failed to allocate memory during offchan action tx"
                    .as_ptr()
                    .cast(),
            )
        };
        return 0x101;
    }
    let size = usize::from(48u16).wrapping_add(unsafe { load32(request, 0x2c) } as usize);
    let copy = unsafe { zalloc(size) };
    if copy.is_null() {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"failed to allocate memory for offchan action tx req"
                    .as_ptr()
                    .cast(),
            );
            free(session.cast());
        }
        return 0x101;
    }
    if unsafe { chm_acquire_lock(3, offchan_txop_end_external as *const (), copy.cast()) } != 0 {
        unsafe {
            wifi_log(1, 2, 1, c"fail to get chan lock".as_ptr().cast());
            free(session.cast());
            free(copy.cast());
        }
        return -1;
    }
    unsafe {
        wifi_log(
            1,
            2,
            4,
            c"Send frame on channel %d(%d) to %02x:%02x:%02x:%02x:%02x:%02x\n"
                .as_ptr()
                .cast(),
            u32::from(channel),
            secondary,
            u32::from(load8(request, 4)),
            u32::from(load8(request, 5)),
            u32::from(load8(request, 6)),
            u32::from(load8(request, 7)),
            u32::from(load8(request, 8)),
            u32::from(load8(request, 9)),
        );
        memcpy(copy.cast(), request.cast(), size);
    }
    let id = unsafe { ptr::read_volatile(&raw const g_offchan_current_op_id) }.wrapping_add(1);
    unsafe {
        store8(copy, 0x24, id);
        ptr::write_volatile(&raw mut g_offchan_current_op_id, id);
        memset(ctx().cast(), 0, 28);
        store32(ctx(), 4, load32(copy, 0x20));
        store8(ctx(), 0x18, trigger);
        store8(request, 0x24, id);
        store32(ctx(), 8, load32(copy, 0));
        store8(ctx(), 12, id);
        store32(ctx(), 0x14, secondary);
        store8(ctx(), 2, channel);
        ptr::write_volatile(&raw mut g_offchan_packet_lifetime, wait);
        store32(session, 0, copy as usize as u32);
        store8(session, 4, channel);
        store32(session, 8, wait);
        store32(session, 12, secondary);
    }
    let current = unsafe { chm_get_current_channel() };
    let same = unsafe { load8(current, 0) } == channel;
    unsafe {
        store8(ctx(), 0x1b, u8::from(same));
        pm_wake_up();
    }
    if same {
        unsafe { action_tx_session_external(session, 0) };
        return 0;
    }
    let ready = unsafe {
        pm_offchan_ready_or_defer(action_tx_session_external as *const (), session.cast())
    };
    if ready == 0 {
        unsafe { action_tx_session_external(session, 0) };
    }
    if ready != 2 {
        return 0;
    }
    unsafe {
        wifi_log(1, 2, 1, c"fail to go offchannel".as_ptr().cast());
        free(session.cast());
        free(copy.cast());
        chm_release_lock();
        pm_wake_done();
        memset(ctx().cast(), 0, 28);
        ptr::write_volatile(&raw mut g_offchan_packet_lifetime, 0);
    }
    -1
}

#[inline(always)]
unsafe fn global_lock() {
    let lock: unsafe extern "C" fn(*mut c_void) = unsafe { osi_fn(84) };
    unsafe { lock(ptr::read(&raw const g_wifi_global_lock)) };
}

#[inline(always)]
unsafe fn global_unlock() {
    let unlock: unsafe extern "C" fn(*mut c_void) = unsafe { osi_fn(88) };
    unsafe { unlock(ptr::read(&raw const g_wifi_global_lock)) };
}

#[cfg(port_name = "offchan_txop_start")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn offchan_txop_start(request: *mut u8) {
    trace_entry!(offchan_txop_start);
    let mut output: *mut c_void = ptr::null_mut();
    let mut sta = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
    if !sta.is_null() {
        if unsafe { load8(sta, 0x94) } != 0 {
            unsafe {
                wifi_log(
                    1,
                    2,
                    2,
                    c"OFFCHAN-Tx: probe recovery in progress, cancelling operation"
                        .as_ptr()
                        .cast(),
                );
                chm_cancel_op();
            }
            return;
        }
        if unsafe { load32(sta, 0xe4) } != 0 && unsafe { ieee80211_sta_is_connected() } != 0 {
            let disarm: unsafe extern "C" fn(*mut c_void) = unsafe { osi_fn(228) };
            unsafe { disarm(sta.add(0x18).cast()) };
        }
    }

    if unsafe { load8(ctx(), 0x18) } == 1 {
        let peer = unsafe { mt_get_peer_info(request.add(4)) };
        if peer.is_null() {
            unsafe {
                wifi_log(
                    1,
                    2,
                    1,
                    c"ActTx: Could not find the espnow peer!".as_ptr().cast(),
                );
                chm_cancel_op();
            }
            return;
        }
        let enabled = u32::from(unsafe { load32(&raw const g_mt, 52) } != 0);
        let result = unsafe {
            ieee80211_construct_action_vendor_spec(
                u32::from(load8(peer, 9)),
                peer.add(10),
                request.add(0x30),
                u32::from(load16(request, 0x2c)),
                enabled,
                load32(peer, 24),
                &raw mut output,
            )
        };
        if !output.is_null() {
            let descriptor = unsafe { load32(output.cast(), 0x2c) as usize as *mut u8 };
            unsafe { store32(descriptor, 0, load32(descriptor, 0) | 0x10000) };
        }
        if result != 0 {
            unsafe { chm_cancel_op() };
            return;
        }
    } else {
        let mut mac = [0u8; 8];
        let zero = [0u8; 8];
        let interface = u32::from(unsafe { load8(request, 0) });
        unsafe {
            let _ = wifi_get_macaddr(interface, mac.as_mut_ptr());
            global_lock();
        }
        let mut node: *mut u8;
        if interface == 0 {
            sta = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x10) as usize as *mut u8 };
            if sta.is_null() {
                unsafe {
                    global_unlock();
                    chm_cancel_op();
                }
                return;
            }
            node = unsafe { load32(sta, 0xe4) as usize as *mut u8 };
            if node.is_null()
                || unsafe { memcmp(node.add(4).cast(), request.add(4).cast(), 6) } != 0
            {
                node = unsafe { load32(sta, 0xe8) as usize as *mut u8 };
            }
        } else if interface == 1 && unsafe { load32((&raw const g_ic).cast::<u8>(), 0x14) } != 0 {
            node = unsafe { cnx_node_search(request.add(4)) };
            if node.is_null() {
                let ap = unsafe { load32((&raw const g_ic).cast::<u8>(), 0x14) as usize as *mut u8 };
                node = unsafe { load32(ap, 0xec) as usize as *mut u8 };
            }
        } else {
            unsafe {
                global_unlock();
                chm_cancel_op();
            }
            return;
        }

        let mut robust = false;
        let mut security: *mut u8 = ptr::null_mut();
        let length = unsafe { load32(request, 0x2c) };
        if length != 0
            && !node.is_null()
            && unsafe { load8(node, 0x2fb) } != 0
            && unsafe { load8(request, 4) } & 1 == 0
        {
            let category = u32::from(unsafe { load8(request, 0x30) });
            let excluded = category == 127
                || (category >= 4 && category <= 22 && ((0x708890u32 >> category) & 1) != 0);
            if !excluded && unsafe { memcmp(node.add(4).cast(), request.add(4).cast(), 6) } == 0 {
                robust = true;
                let key_index = usize::from(unsafe { load8(node, 0x134) });
                security = unsafe {
                    load32(
                        (&raw const g_ic).cast::<u8>(),
                        0x140usize.wrapping_add(key_index.wrapping_mul(4)),
                    ) as usize as *mut u8
                };
            }
        }
        unsafe { global_unlock() };

        let mut body: *mut u8 = ptr::null_mut();
        let cipher = !security.is_null() && unsafe { load32(security, 0xa0) } != 0;
        let buffer = if robust && cipher {
            unsafe { ieee80211_get_robustmgtframe(&raw mut body, 24, length, node) }
        } else {
            unsafe { ieee80211_getmgtframe(&raw mut body, 24, length) }
        };
        if buffer.is_null() {
            unsafe {
                wifi_log(
                    1,
                    2,
                    1,
                    c"ActTx: Could not allocate tx frame to tx buffer!"
                        .as_ptr()
                        .cast(),
                );
                chm_cancel_op();
            }
            return;
        }
        if robust && cipher {
            let txdesc = unsafe { load32(buffer, 0x2c) as usize as *mut u8 };
            unsafe { store32(txdesc, 0, load32(txdesc, 0) | 1) };
        }
        unsafe {
            store16(buffer, 0x14, 24);
            if length != 0 {
                memcpy(body.cast(), request.add(0x30).cast(), length as usize);
            }
            store16(buffer, 0x16, length as u16);
        }
        let mut flags = if unsafe { load8(request, 4) } & 1 != 0 {
            0x14012
        } else {
            0x14010
        };
        if unsafe { load8(request, 0x1c) } != 0 {
            flags |= 0x400;
        }
        unsafe { ieee80211_set_tx_desc(node, buffer, 7, flags, 0) };
        let txdesc = unsafe { load32(buffer, 0x2c) as usize as *mut u8 };
        let descriptor = unsafe { load32(buffer, 4) as usize as *mut u8 };
        let mut header = unsafe { load32(descriptor, 4) as usize as *mut u8 };
        if unsafe { load32(txdesc, 0) } & 0x40000 != 0 {
            header = unsafe { header.add(8) };
        }
        unsafe {
            store16(header, 0, 0x00d0);
            store16(header, 2, 0);
            memcpy(header.add(4).cast(), request.add(4).cast(), 6);
            memcpy(header.add(10).cast(), mac.as_ptr().cast(), 6);
        }
        let mut third = unsafe { request.add(0x25) };
        if unsafe { memcmp(third.cast(), zero.as_ptr().cast(), 6) } == 0 {
            third = (&raw const ieee80211_ethbroadcast).cast_mut();
        }
        unsafe { memcpy(header.add(16).cast(), third.cast(), 6) };
        if robust && cipher {
            unsafe {
                store8(header, 1, 0x40);
                ieee80211_setup_robust_mgmtframe(node, buffer);
            }
        }
        let descriptor = unsafe { load32(buffer, 4) as usize as *mut u8 };
        let combined = u32::from(unsafe { load16(buffer, 0x14) })
            .wrapping_add(u32::from(unsafe { load16(buffer, 0x16) }));
        let mut control = unsafe { load32(descriptor, 0) };
        control |= 0x8000_0000;
        control |= 0x4000_0000;
        control &= !0x2000_0000;
        control = (control & !0x00ff_f000) | ((combined & 0xfff) << 12);
        unsafe {
            store32(descriptor, 0, control);
            store32(txdesc, 0x14, 4);
        }
        let sequence = if !node.is_null() {
            let value = unsafe { load16(node, 0xce) };
            unsafe { store16(node, 0xce, value.wrapping_add(1)) };
            value
        } else {
            let value = unsafe { ptr::read_volatile(&raw const s_global_offchan_seq) };
            unsafe { ptr::write_volatile(&raw mut s_global_offchan_seq, value.wrapping_add(1)) };
            value
        };
        unsafe { store16(header, 22, sequence << 4) };
        output = buffer.cast();
    }

    unsafe {
        ptr::write_volatile(&raw mut offchan_tx_progress_in, 1);
        global_lock();
        ieee80211_post_hmac_tx(output);
        global_unlock();
    }
}
