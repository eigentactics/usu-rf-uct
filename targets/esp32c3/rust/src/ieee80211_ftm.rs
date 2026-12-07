// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Fine Timing Measurement session lifecycle and report processing.

#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, mem, ptr};

unsafe extern "C" {
    static mut s_ftm_initiator: *mut u8;
    static mut ftm_resp_ctx: [*mut u8; 3];
    static mut g_ftm_report_data: *mut u8;
    static mut g_ftm_report_num_entries: u8;
    static ftmr_timer: u8;
    static ftm_req_expiry_timer: u8;
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static g_wifi_menuconfig: u8;
    static mut g_wifi_nvs: *mut u8;
    static mut g_osi_funcs_p: *mut u8;

    fn memcmp(left: *const c_void, right: *const c_void, count: usize) -> i32;
    fn memset(destination: *mut c_void, value: i32, count: usize) -> *mut c_void;
    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
    fn wifi_log(first: u32, module: u32, level: u32, format: *const u8, ...);
    fn wifi_event_post(event: u32, data: *mut c_void, size: u32) -> i32;
    fn pm_wake_up();
    fn pm_wake_done();
    fn ieee80211_send_action(
        node: *mut c_void,
        category: u32,
        action: u32,
        argument: *mut c_void,
    ) -> i32;
    fn ftm_request_timeout(argument: *mut c_void);
    fn offchan_roc_req(request: *mut u8, trigger: u32) -> i32;
    fn ic_rx_enable_bssid_check(enabled: u32);
    fn ftm_free_resp_session(session: *mut u8);
    fn ieee80211_register_ftm_timer();
    fn ieee80211_send_action_register(category: u32, action: u32, callback: *const ());
    fn ieee80211_recv_action_register(category: u32, action: u32, callback: *const ());
    fn ic_register_tx_cb(callback: *const (), kind: u32, enabled: u32);
    fn ic_register_ftm_callbacks(first: *const (), second: *const (), third: *const ());
    fn public_send_action_ftm_req();
    fn public_send_action_ftm_resp();
    fn public_recv_action_ftm_req();
    fn public_recv_action_ftm_resp();
    fn ieee80211_ftm_request_txcb(argument: *mut c_void);
    fn ieee80211_ftm_measurement_txcb(argument: *mut c_void);
    fn ftm_record_t1t4_cb();
    fn ftm_record_t2t3_cb();
    fn ftm_set_t1t4_cb();
    #[link_name = "ftm_initiator_post_event"]
    fn post_event_external(status: u32);
    #[link_name = "ftm_initiator_session_end"]
    fn session_end_external();
    #[link_name = "ftm_get_resp_session_for_peer"]
    fn get_resp_session_external(peer: *const u8) -> *mut u8;
    #[link_name = "ftm_parse_data"]
    fn parse_data_external(retained_a0: u32, retained_a1: u32, retained_a2: u32) -> i32;
    fn __divdi3(left: i64, right: i64) -> i64;
    fn __moddi3(left: i64, right: i64) -> i64;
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
unsafe fn load64(base: *const u8, offset: usize) -> u64 {
    unsafe { ptr::read_unaligned(base.add(offset).cast::<u64>()) }
}

#[inline(always)]
unsafe fn osi() -> *mut u8 {
    unsafe { ptr::read(&raw const g_osi_funcs_p) }
}

unsafe fn osi_call1(offset: usize, argument: *mut c_void) {
    let raw = unsafe { load32(osi(), offset) };
    let callback: unsafe extern "C" fn(*mut c_void) = unsafe { mem::transmute(raw as usize) };
    unsafe { callback(argument) };
}

unsafe fn timer_finish(timer: *const u8) {
    unsafe {
        osi_call1(228, timer.cast_mut().cast());
        osi_call1(232, timer.cast_mut().cast());
    }
}

#[cfg(port_name = "ftm_get_resp_session_for_peer")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_get_resp_session_for_peer(peer: *const u8) -> *mut u8 {
    trace_entry!(ftm_get_resp_session_for_peer);
    for index in 0..3 {
        let session = unsafe { ptr::read((&raw const ftm_resp_ctx).cast::<*mut u8>().add(index)) };
        if !session.is_null() && unsafe { memcmp(peer.cast(), session.cast(), 6) } == 0 {
            return session;
        }
    }
    ptr::null_mut()
}

#[cfg(port_name = "ftm_initiator_cleanup")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_initiator_cleanup() {
    trace_entry!(ftm_initiator_cleanup);
    let session = unsafe { ptr::read(&raw const s_ftm_initiator) };
    if !session.is_null() {
        unsafe {
            timer_finish(&raw const ftmr_timer);
            timer_finish(&raw const ftm_req_expiry_timer);
            post_event_external(6);
            osi_call1(176, session.cast());
            ptr::write(&raw mut s_ftm_initiator, ptr::null_mut());
        }
    }
    let report = unsafe { ptr::read(&raw const g_ftm_report_data) };
    if !report.is_null() {
        unsafe {
            osi_call1(176, report.cast());
            ptr::write(&raw mut g_ftm_report_data, ptr::null_mut());
        }
    }
}

#[cfg(port_name = "ftm_initiator_negotiate_session")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_initiator_negotiate_session(session: *mut u8) -> i32 {
    trace_entry!(ftm_initiator_negotiate_session);
    unsafe { pm_wake_up() };
    let node = unsafe { load32(session, 0x0c) as usize as *mut c_void };
    let _ = unsafe { ieee80211_send_action(node, 4, 32, ptr::null_mut()) };
    let count = unsafe { ptr::read(session.add(0x24)) };
    unsafe { ptr::write(session.add(0x24), count.wrapping_add(1)) };
    unsafe { timer_finish(&raw const ftm_req_expiry_timer) };
    let raw_setfn = unsafe { load32(osi(), 236) };
    let setfn: unsafe extern "C" fn(*const u8, *const (), *mut u8) =
        unsafe { mem::transmute(raw_setfn as usize) };
    unsafe {
        setfn(
            &raw const ftm_req_expiry_timer,
            ftm_request_timeout as *const (),
            session,
        )
    };
    let raw_arm = unsafe { load32(osi(), 224) };
    let arm: unsafe extern "C" fn(*const u8, u32, u32) =
        unsafe { mem::transmute(raw_arm as usize) };
    unsafe { arm(&raw const ftm_req_expiry_timer, 500, 0) };
    let global = unsafe { ptr::read(&raw const s_ftm_initiator) };
    unsafe { store32(global, 0x10, 1) };
    0
}

#[cfg(port_name = "ftm_initiator_on_disconnect")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_initiator_on_disconnect() {
    trace_entry!(ftm_initiator_on_disconnect);
    if !unsafe { ptr::read(&raw const s_ftm_initiator) }.is_null() {
        unsafe { session_end_external() };
    }
}

#[cfg(port_name = "ftm_initiator_post_event")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_initiator_post_event(status: u32) {
    trace_entry!(ftm_initiator_post_event);
    let mut event = [0u8; 28];
    let session = unsafe { ptr::read(&raw const s_ftm_initiator) };
    unsafe {
        memcpy(event.as_mut_ptr().cast(), session.add(3).cast(), 6);
        store32(event.as_mut_ptr(), 8, status);
    }
    if status == 0 {
        let count = unsafe { ptr::read(session.add(0x50)) };
        if count != 0 {
            let rtt = unsafe { load32(session, 0x34) };
            let distance = rtt.wrapping_mul(15);
            unsafe {
                ptr::write(event.as_mut_ptr().add(0x18), count);
                store32(event.as_mut_ptr(), 0x0c, rtt);
                store32(event.as_mut_ptr(), 0x10, distance / 15);
                store32(event.as_mut_ptr(), 0x14, distance);
                ptr::write(session.add(0x50), 0);
            }
        }
    }
    let _ = unsafe { wifi_event_post(17, event.as_mut_ptr().cast(), 28) };
}

unsafe fn finish_channel(session: *const u8) {
    if unsafe { ptr::read(session.add(1)) } != 0 {
        let mut request = [0u8; 36];
        let _ = unsafe { offchan_roc_req(request.as_mut_ptr(), 2) };
    } else {
        unsafe { pm_wake_done() };
        let sta = unsafe { load32((&raw const g_ic).cast::<u8>(), 16) as usize as *const u8 };
        if !sta.is_null() && unsafe { load32(sta, 0xe4) } != 0 {
            unsafe { ic_rx_enable_bssid_check(0) };
        }
    }
}

unsafe fn finish_session(status: u32, parse: bool, retained_a1: u32, retained_a2: u32) {
    let session = unsafe { ptr::read(&raw const s_ftm_initiator) };
    if session.is_null() {
        return;
    }
    unsafe {
        finish_channel(session);
        timer_finish(&raw const ftmr_timer);
        timer_finish(&raw const ftm_req_expiry_timer);
    }
    let result = if parse {
        let offchan = unsafe { ptr::read(session.add(1)) } != 0;
        let (a1, a2) = if offchan {
            (2, 0)
        } else {
            (retained_a1, retained_a2)
        };
        unsafe { parse_data_external(0, a1, a2) as u32 }
    } else {
        status
    };
    unsafe {
        post_event_external(result);
        osi_call1(176, session.cast());
        ptr::write(&raw mut s_ftm_initiator, ptr::null_mut());
    }
}

#[cfg(port_name = "ftm_initiator_session_abort")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_initiator_session_abort(status: u32) {
    trace_entry!(ftm_initiator_session_abort);
    unsafe { finish_session(status, false, 0, 0) };
}

#[cfg(port_name = "ftm_initiator_session_end")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_initiator_session_end(
    _retained_a0: u32,
    retained_a1: u32,
    retained_a2: u32,
) {
    trace_entry!(ftm_initiator_session_end);
    unsafe { finish_session(0, true, retained_a1, retained_a2) };
}

#[cfg(port_name = "ftm_is_initiator_supported")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_is_initiator_supported() -> i32 {
    trace_entry!(ftm_is_initiator_supported);
    i32::from(unsafe { load32(&raw const g_wifi_menuconfig, 64) } & 4 != 0)
}

#[cfg(port_name = "ftm_is_responder_supported")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_is_responder_supported() -> i32 {
    trace_entry!(ftm_is_responder_supported);
    if unsafe { load32(&raw const g_wifi_menuconfig, 64) } & 8 == 0 {
        return 0;
    }
    let nvs = unsafe { ptr::read(&raw const g_wifi_nvs) };
    i32::from(unsafe { ptr::read(nvs.add(1024)) } != 0)
}

#[cfg(port_name = "ftm_parse_data")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_parse_data() -> i32 {
    trace_entry!(ftm_parse_data);
    let session = unsafe { ptr::read(&raw const s_ftm_initiator) };
    let samples = unsafe { load32(session, 0x54) as usize as *mut u8 };
    if samples.is_null() {
        unsafe { wifi_log(1, 2, 1, c"FTM report data is NULL!".as_ptr()) };
        return 5;
    }
    let limit = unsafe { load32(session, 0x30) }.wrapping_sub(1);
    let mut accepted = 0u32;
    let mut rssi_sum = 0u32;
    let mut rtt_sum = 0u64;
    let mut index = 0u32;
    while index < limit {
        let sample = unsafe { samples.add((index as usize).wrapping_mul(48)) };
        let t1 = unsafe { load64(sample, 8) };
        let t2 = unsafe { load64(sample, 16) };
        let t3 = unsafe { load64(sample, 24) };
        let t4 = unsafe { load64(sample, 32) };
        let rtt = t4.wrapping_add(t2).wrapping_sub(t1).wrapping_sub(t3);
        let valid = t1 != 0
            && t2 != 0
            && t3 != 0
            && t4 != 0
            && t4 >= t1
            && !(t2 > t3 && t2.wrapping_sub(t3) > 12496)
            && !(rtt > 10_000_000 && rtt < u64::MAX - 24_991);
        if valid {
            unsafe { store32(sample, 4, rtt as u32) };
            rtt_sum = rtt_sum.wrapping_add(rtt);
            rssi_sum =
                rssi_sum.wrapping_add(unsafe { ptr::read(sample.add(1)) } as i8 as i32 as u32);
            accepted = accepted.wrapping_add(1);
        } else {
            unsafe { store32(sample, 4, u32::MAX) };
        }
        index = index.wrapping_add(1);
    }
    let report_count = unsafe { ptr::read(session.add(0x50)) };
    if report_count == 0 {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"No FTM Measurements received from responder!".as_ptr(),
            );
            osi_call1(176, samples.cast());
            store32(session, 0x54, 0);
        }
        return 5;
    }
    let old = unsafe { ptr::read(&raw const g_ftm_report_data) };
    if !old.is_null() {
        unsafe { osi_call1(176, old.cast()) };
    }
    unsafe {
        ptr::write(&raw mut g_ftm_report_data, samples);
        store32(session, 0x54, 0);
        ptr::write(&raw mut g_ftm_report_num_entries, report_count);
    }
    if accepted == 0 {
        unsafe {
            wifi_log(
                1,
                2,
                1,
                c"No valid FTM Measurements found out of %d received measurements!".as_ptr(),
                u32::from(report_count),
            );
            osi_call1(176, samples.cast());
            ptr::write(&raw mut g_ftm_report_data, ptr::null_mut());
        }
        return 5;
    }
    let count = i64::from(accepted as i32);
    let mean_rssi = (rssi_sum as i32).wrapping_div(accepted as i32);
    let nonnegative = if rtt_sum <= i64::MAX as u64 {
        rtt_sum as i64
    } else {
        0
    };
    let mean_ps = unsafe { __divdi3(nonnegative, count) };
    let mean_ns = unsafe { __divdi3(mean_ps, 1000) };
    let remainder = unsafe { __moddi3(mean_ps, 1000) };
    unsafe {
        wifi_log(
            5,
            0x2000,
            2,
            c"FTM session ends with %d valid readings out of %d readings received, Avg raw RTT: %lld.%lld nSec, Avg RSSI: %d".as_ptr(),
            accepted,
            u32::from(report_count),
            mean_ns,
            remainder,
            mean_rssi,
        );
        store32(session, 0x34, mean_ns as u32);
    }
    0
}

#[cfg(port_name = "ftm_responder_cleanup")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_responder_cleanup() {
    trace_entry!(ftm_responder_cleanup);
    for index in 0..3 {
        let slot = unsafe { (&raw mut ftm_resp_ctx).cast::<*mut u8>().add(index) };
        let session = unsafe { ptr::read(slot) };
        if session.is_null() {
            continue;
        }
        unsafe {
            timer_finish(session.add(0x4c));
            timer_finish(session.add(0x60));
            store32(session, 8, 0);
            osi_call1(176, session.cast());
            ptr::write(slot, ptr::null_mut());
        }
    }
}

#[cfg(port_name = "ftm_responder_on_peer_leave")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ftm_responder_on_peer_leave(peer: *const u8) {
    trace_entry!(ftm_responder_on_peer_leave);
    let session = unsafe { get_resp_session_external(peer) };
    if !session.is_null() {
        unsafe { ftm_free_resp_session(session) };
    }
}

#[cfg(port_name = "ieee80211_ftm_attach")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_ftm_attach() -> i32 {
    trace_entry!(ieee80211_ftm_attach);
    unsafe {
        ieee80211_register_ftm_timer();
        ieee80211_send_action_register(4, 32, public_send_action_ftm_req as *const ());
        ieee80211_send_action_register(4, 33, public_send_action_ftm_resp as *const ());
        ieee80211_recv_action_register(4, 32, public_recv_action_ftm_req as *const ());
        ieee80211_recv_action_register(4, 33, public_recv_action_ftm_resp as *const ());
        ic_register_tx_cb(ieee80211_ftm_request_txcb as *const (), 15, 1);
        ic_register_tx_cb(ieee80211_ftm_measurement_txcb as *const (), 14, 1);
        ic_register_ftm_callbacks(
            ftm_record_t1t4_cb as *const (),
            ftm_record_t2t3_cb as *const (),
            ftm_set_t1t4_cb as *const (),
        );
    }
    0
}

#[cfg(port_name = "ieee80211_ftm_detach")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_ftm_detach() -> i32 {
    trace_entry!(ieee80211_ftm_detach);
    0
}
