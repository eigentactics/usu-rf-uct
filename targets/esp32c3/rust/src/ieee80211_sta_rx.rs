// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! The remaining `ieee80211_sta.o` bodies: station timers, SA query, control-frame and
//! management-element handling. Raw ABI access is confined to the small documented accessors
//! below; the logic between them is checked integer code.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{ffi::c_void, ptr};

unsafe extern "C" {
    static mut g_ic: u8;
    static g_wifi_menuconfig: u8;
    static mut g_osi_funcs_p: *mut u8;
    static mut g_dynamic_cs: u8;

    fn wifi_log(first: u32, module: u32, level: u32, format: *const u8, ...);
    fn ieee80211_timer_process(group: u32, event: u32, argument: *mut c_void);
    fn is_off_channel() -> i32;
    fn pm_enable_send_wake_null_on_channel();
    fn pm_send_nullfunc(argument: u32);
    fn ieee80211_recv_bar(node: *mut u8, buffer: *mut u8);
    fn memcpy(destination: *mut c_void, source: *const c_void, length: usize) -> *mut c_void;
    #[link_name = "ieee80211_sta_new_state"]
    fn sta_new_state_external(ic: *const u8, state: u32, reason: u32);
    #[link_name = "sta_is_wpa3_enabled"]
    fn wpa3_enabled_external() -> u32;
    #[link_name = "sta_sa_query_timeout"]
    fn sa_query_timeout_external();
    #[link_name = "sta_try_sa_query"]
    fn try_sa_query_external();
    #[link_name = "sta_sa_query_process_timeout"]
    fn sa_query_process_timeout_external();
    fn ieee80211_send_action(node: *mut u8, category: u32, action: u32, argument: *mut c_void) -> i32;
    fn set_rx_sense(value: i32);
    fn ieee80211_send_mgmt(node: *mut u8, subtype: u32, argument: u32) -> i32;
    fn ieee80211_alloc_challenge(vap: *mut u8) -> i32;
    static g_misc_nvs: *mut u8;
    static mut send_wake_null_timer: u8;
}

/// Station state numbers passed to `ieee80211_sta_new_state`.
const STATE_INIT: u32 = 0;
const STATE_AUTH: u32 = 2;
const STATE_ASSOC: u32 = 3;
/// SA query procedure limits and timers (milliseconds).
const SA_QUERY_MAX_ATTEMPTS: u32 = 10;
const SA_QUERY_TIMEOUT_MS: u32 = 1024;
const SA_QUERY_RETRY_MS: u32 = 200;
const SA_QUERY_ID_MODULUS: u16 = 0xfff5;

/// Station timer group of `ieee80211_timer_process`.
const STA_TIMER_GROUP: u32 = 7;

#[inline(always)]
unsafe fn load8(base: *const u8, offset: usize) -> u8 {
    // SAFETY: callers pass a pointer to a retail object at least `offset + 1` bytes long.
    unsafe { ptr::read(base.wrapping_add(offset)) }
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    // SAFETY: callers pass a retail object holding a (possibly unaligned) word at `offset`.
    unsafe { ptr::read_unaligned(base.wrapping_add(offset).cast()) }
}

#[inline(always)]
unsafe fn store8(base: *mut u8, offset: usize, value: u8) {
    // SAFETY: callers pass a writable retail object at least `offset + 1` bytes long.
    unsafe { ptr::write(base.wrapping_add(offset), value) }
}

#[inline(always)]
unsafe fn load16(base: *const u8, offset: usize) -> u16 {
    // SAFETY: callers pass a retail object holding a (possibly unaligned) halfword at `offset`.
    unsafe { ptr::read_unaligned(base.wrapping_add(offset).cast()) }
}

#[inline(always)]
unsafe fn store32(base: *mut u8, offset: usize, value: u32) {
    // SAFETY: callers pass a writable retail object holding a word at `offset`.
    unsafe { ptr::write_unaligned(base.wrapping_add(offset).cast(), value) }
}

/// The station VAP's BSS node (g_ic +16 -> vap, vap +228 -> bss), or null.
#[inline(always)]
fn station_bss() -> *mut u8 {
    // SAFETY: g_ic holds the station VAP pointer at +16, and the VAP its BSS node at +228.
    unsafe {
        let vap = load32(&raw const g_ic, 16) as usize as *const u8;
        load32(vap, 228) as usize as *mut u8
    }
}

/// The OSI function table word at `offset`.
#[inline(always)]
fn osi_word(offset: usize) -> usize {
    // SAFETY: g_osi_funcs_p points to the retail OSI function table.
    unsafe { load32(ptr::read(&raw const g_osi_funcs_p).cast_const(), offset) as usize }
}

fn timer_stop(timer: *mut u8) {
    // SAFETY: OSI +228 is _timer_disarm and +232 _timer_done; both take the timer.
    unsafe {
        let disarm: unsafe extern "C" fn(*mut u8) = core::mem::transmute(osi_word(228));
        disarm(timer);
        let done: unsafe extern "C" fn(*mut u8) = core::mem::transmute(osi_word(232));
        done(timer);
    }
}

fn timer_start(timer: *mut u8, function: unsafe extern "C" fn(), milliseconds: u32, repeat: u32) {
    // SAFETY: OSI +236 is _timer_setfn(timer, fn, arg) and +224 _timer_arm(timer, ms, repeat).
    unsafe {
        let setfn: unsafe extern "C" fn(*mut u8, unsafe extern "C" fn(), *mut c_void) =
            core::mem::transmute(osi_word(236));
        setfn(timer, function, ptr::null_mut());
        let arm: unsafe extern "C" fn(*mut u8, u32, u32) = core::mem::transmute(osi_word(224));
        arm(timer, milliseconds, repeat);
    }
}

fn new_state(state: u32, reason: u32) {
    // SAFETY: the station state machine takes g_ic, a state number and a reason code.
    unsafe { sta_new_state_external(&raw const g_ic, state, reason) }
}

#[inline(always)]
unsafe fn store16(base: *mut u8, offset: usize, value: u16) {
    // SAFETY: callers pass a writable retail object holding a halfword at `offset`.
    unsafe { ptr::write_unaligned(base.wrapping_add(offset).cast(), value) }
}

#[inline(always)]
fn station_timer(event: u32) {
    // SAFETY: the station timer group takes a null argument for these events, as retail does.
    unsafe { ieee80211_timer_process(STA_TIMER_GROUP, event, ptr::null_mut()) }
}

#[cfg(port_name = "send_wake_null_timeout")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn send_wake_null_timeout() {
    trace_entry!(send_wake_null_timeout);
    station_timer(26);
}

#[cfg(port_name = "sta_sa_query_timeout")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_sa_query_timeout() {
    trace_entry!(sta_sa_query_timeout);
    station_timer(15);
}

#[cfg(port_name = "sta_try_sa_query")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_try_sa_query() {
    trace_entry!(sta_try_sa_query);
    station_timer(14);
}

#[cfg(port_name = "sta_assoc_comeback")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_assoc_comeback() {
    trace_entry!(sta_assoc_comeback);
    station_timer(16);
}

#[cfg(port_name = "send_wake_null_timeout_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn send_wake_null_timeout_process() {
    trace_entry!(send_wake_null_timeout_process);
    // SAFETY: argument-free power-management entry points of the retail image.
    unsafe {
        if is_off_channel() != 0 {
            pm_enable_send_wake_null_on_channel();
        } else {
            pm_send_nullfunc(0);
        }
    }
}

#[cfg(port_name = "sta_is_11r_enabled")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_is_11r_enabled() -> u32 {
    trace_entry!(sta_is_11r_enabled);
    // SAFETY: g_wifi_menuconfig's feature word is at +64 in the pinned layout.
    let features = unsafe { load32(&raw const g_wifi_menuconfig, 64) };
    (features >> 6) & 1
}

#[cfg(port_name = "sta_recv_ctl")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_recv_ctl(node: *mut u8, buffer: *mut u8, subtype: u32) {
    trace_entry!(sta_recv_ctl);
    if subtype == 0x80 {
        // SAFETY: the receive path's node and buffer go to the block-ack request handler unchanged.
        unsafe { ieee80211_recv_bar(node, buffer) };
    }
}

#[cfg(port_name = "ieee80211_parse_obss_scan_param")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_parse_obss_scan_param(node: *mut u8, element: *const u8) {
    trace_entry!(ieee80211_parse_obss_scan_param);
    if node.is_null() || element.is_null() {
        return;
    }
    // SAFETY: the node's 16-byte OBSS scan parameter block starts at +697; the caller passes the
    // element's 16 bytes, as retail copies them.
    unsafe { memcpy(node.wrapping_add(697).cast(), element.cast(), 16) };
}

#[cfg(port_name = "ieee80211_set_bss_max_idle_period")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_set_bss_max_idle_period(node: *mut u8, element: *const u8) {
    trace_entry!(ieee80211_set_bss_max_idle_period);
    if element.is_null() {
        return;
    }
    // SAFETY: the BSS max idle period element holds the little-endian period at +2 and options
    // at +4; the node's period and keep-alive flag are at +818 and +820.
    unsafe {
        let period = u16::from(load8(element, 2)) | (u16::from(load8(element, 3)) << 8);
        store16(node, 818, period);
        store8(node, 820, load8(element, 4) & 1);
        let protected = if load8(element, 4) & 1 != 0 { c"TRUE" } else { c"FALSE" };
        wifi_log(
            1,
            1,
            3,
            c"BSS max idle period:%d(1000TU), protected keep alive:%s".as_ptr().cast(),
            u32::from(period),
            protected.as_ptr(),
        );
    }
}

#[cfg(port_name = "sta_michael_mic_failure")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_michael_mic_failure(address: *mut u8, first: u32, second: u32) -> i32 {
    trace_entry!(sta_michael_mic_failure);
    // SAFETY: g_ic's WPA callback table pointer is at +0x1b4; its Michael MIC failure hook is at
    // +68 and takes the three argument registers retail forwards.
    unsafe {
        let table = load32(&raw const g_ic, 0x1b4) as usize as *const u8;
        if !table.is_null() {
            let hook = load32(table, 68) as usize;
            if hook != 0 {
                let handler: unsafe extern "C" fn(*mut u8, u32, u32) -> i32 = core::mem::transmute(hook);
                return handler(address, first, second);
            }
        }
        wifi_log(1, 32, 1, c"wpa michael mic failure cb empty".as_ptr().cast());
    }
    -1
}

#[cfg(port_name = "sta_auth_ft")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_auth_ft(
    node: *mut u8,
    _first: u32,
    _second: u32,
    _third: u32,
    sequence: u32,
    status: u32,
) {
    trace_entry!(sta_auth_ft);
    // SAFETY: a node's VAP pointer is its first word.
    if node.is_null() || unsafe { load32(node, 0) } == 0 {
        return;
    }
    if sequence == 2 {
        new_state(STATE_ASSOC, 0);
    } else {
        // SAFETY: wifi_log is variadic; retail passes the sequence and status words.
        unsafe { wifi_log(1, 4, 4, c"invaild seq=%d or status %d".as_ptr().cast(), sequence, status) };
        new_state(STATE_INIT, 0xcab0);
    }
}

#[cfg(port_name = "sta_retry_assoc")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_retry_assoc() {
    trace_entry!(sta_retry_assoc);
    // SAFETY: g_ic +16 is the station VAP; +228 its BSS node; +84 its association comeback timer.
    let vap = unsafe { load32(&raw const g_ic, 16) as usize as *mut u8 };
    if unsafe { load32(vap, 228) } == 0 {
        return;
    }
    timer_stop(vap.wrapping_add(84));
    // SAFETY: argument-free retail query.
    let wpa3 = unsafe { wpa3_enabled_external() } != 0;
    // SAFETY: g_ic +508 is the station's 802.11 authentication mode byte (6 = SAE).
    if wpa3 && unsafe { load8(&raw const g_ic, 508) } == 6 {
        // SAFETY: g_ic +436 is the WPA callback table; +100 clears the current PMKSA.
        unsafe {
            let table = load32(&raw const g_ic, 436) as usize as *const u8;
            let clear: unsafe extern "C" fn() = core::mem::transmute(load32(table, 100) as usize);
            clear();
        }
        new_state(STATE_AUTH, 0xb0);
    } else {
        new_state(STATE_ASSOC, 0);
    }
}

#[cfg(port_name = "sta_sa_query_process_timeout")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_sa_query_process_timeout() {
    trace_entry!(sta_sa_query_process_timeout);
    let bss = station_bss();
    if bss.is_null() {
        // SAFETY: wifi_log with a constant format.
        unsafe { wifi_log(1, 0x10004, 2, c"BSS already removed, simply leave...".as_ptr().cast()) };
        return;
    }
    timer_stop(bss.wrapping_add(772));
    // SAFETY: the BSS node holds the SA query count at +768 and the pending flag at +764.
    unsafe {
        wifi_log(
            1,
            64,
            3,
            c"No response to %d SA Queries, reset connection sending disassoc".as_ptr().cast(),
            load32(bss, 768),
        );
        store32(bss, 768, 0);
        store8(bss, 764, 0);
    }
    new_state(STATE_INIT, 0xd100);
}

#[cfg(port_name = "sta_try_sa_query_process")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_try_sa_query_process() {
    trace_entry!(sta_try_sa_query_process);
    let bss = station_bss();
    if bss.is_null() {
        // SAFETY: wifi_log with a constant format.
        unsafe { wifi_log(1, 0x10004, 2, c"BSS already removed, simply leave...".as_ptr().cast()) };
        return;
    }
    let timeout_timer = bss.wrapping_add(792);
    let retry_timer = bss.wrapping_add(772);
    // SAFETY: the BSS node's SA query count is the word at +768.
    if unsafe { load32(bss, 768) } == 0 {
        // SAFETY: the node's MAC address is at +4..+10; the pending flag is the byte at +764.
        unsafe {
            wifi_log(
                1,
                64,
                3,
                c"starting SA query procedure with AP(%02x:%02x:%02x:%02x:%02x:%02x)".as_ptr().cast(),
                u32::from(load8(bss, 4)),
                u32::from(load8(bss, 5)),
                u32::from(load8(bss, 6)),
                u32::from(load8(bss, 7)),
                u32::from(load8(bss, 8)),
                u32::from(load8(bss, 9)),
            );
            store8(bss, 764, 1);
        }
        timer_stop(timeout_timer);
        timer_start(timeout_timer, sa_query_timeout_external, SA_QUERY_TIMEOUT_MS, 0);
        timer_stop(retry_timer);
        timer_start(retry_timer, try_sa_query_external, SA_QUERY_RETRY_MS, 1);
    }
    // SAFETY: as above; the transaction id is the halfword at +766.
    let count = unsafe { load32(bss, 768) };
    let id = if count == 0 {
        // SAFETY: OSI +316 is _get_random(buffer, length).
        unsafe {
            let random: unsafe extern "C" fn(*mut u8, u32) = core::mem::transmute(osi_word(316));
            random(bss.wrapping_add(766), 2);
            load16(bss, 766) % SA_QUERY_ID_MODULUS
        }
    } else if count == SA_QUERY_MAX_ATTEMPTS {
        timer_stop(timeout_timer);
        // SAFETY: argument-free retail handler.
        unsafe { sa_query_process_timeout_external() };
        return;
    } else {
        // SAFETY: as above.
        unsafe { load16(bss, 766) }.wrapping_add(1)
    };
    // SAFETY: as above; category 8 (SA query), action 0 (request), argument the id's address.
    unsafe {
        store16(bss, 766, id);
        ieee80211_send_action(bss, 8, 0, bss.wrapping_add(766).cast());
        store32(bss, 768, load32(bss, 768).wrapping_add(1));
    }
}

#[cfg(port_name = "update_cs_thres")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn update_cs_thres(sample: i32) {
    trace_entry!(update_cs_thres);
    // The dynamic carrier-sense block: lower +0, upper +1, average +2, margin +3 (signed bytes
    // except the margin), last update +4 (word), current threshold +8. The MAC timer is read
    // at 0x6003_5000 in retail's order and count.
    let cs = (&raw mut g_dynamic_cs).cast::<u8>();
    let timer = 0x6003_5000usize as *const u32;
    let sign = |value: u8| i32::from(value as i8);
    // SAFETY: g_dynamic_cs is the retail carrier-sense block described above; the MAC timer is
    // a readable MMIO word.
    unsafe {
        let previous = sign(load8(cs, 2));
        let filtered = if previous == 0 {
            sample
        } else {
            sign((previous.wrapping_mul(4).wrapping_add(sample).wrapping_div(5)) as u8)
        };
        store8(cs, 2, filtered as u8);
        let first = ptr::read_volatile(timer);
        let last = load32(cs, 4);
        if first < last {
            store32(cs, 4, ptr::read_volatile(timer));
            return;
        }
        if ptr::read_volatile(timer).wrapping_sub(last) <= 999_999 {
            return;
        }
        store32(cs, 4, ptr::read_volatile(timer));
        let threshold = sign(filtered.wrapping_sub(i32::from(load8(cs, 3))) as u8);
        let lower = sign(load8(cs, 0));
        store8(cs, 8, threshold as u8);
        if threshold < lower {
            store8(cs, 8, lower as u8);
        } else if sign(load8(cs, 1)) < threshold {
            store8(cs, 8, load8(cs, 1));
        }
        set_rx_sense(sign(load8(cs, 8)));
    }
}

/// Shared-key authentication (`sta_auth_shared`): element ID and fixed challenge length.
const ELEMENT_CHALLENGE: u8 = 16;
const CHALLENGE_LENGTH: u8 = 128;
/// VAP +0xa4 flag: privacy (WEP) is configured.
const VAP_FLAG_PRIVACY: u32 = 0x10;
/// Management subtype of an authentication frame.
const SUBTYPE_AUTH: u32 = 176;
/// Status 13: the AP does not support the requested authentication algorithm.
const STATUS_UNSUPPORTED_ALGORITHM: u32 = 13;
/// g_ic +0x1fc: the station's dot11 authentication mode byte (2 = shared key, 4 = auto).
const IC_DOT11_AUTHMODE: usize = 0x1fc;

/// The challenge-text element at `element`, if the frame body from `element` to `end` holds a
/// whole element; `Err(())` when it holds a truncated one (retail rejects the frame).
fn challenge_element(element: *const u8, end: *const u8) -> Result<Option<*const u8>, ()> {
    let span = (end as usize).wrapping_sub(element as usize) as i32;
    // Retail reads the length only once two bytes are present (start + 1 < end, unsigned).
    if (element as usize).wrapping_add(1) >= end as usize {
        return Ok(None);
    }
    // SAFETY: two bytes of the element are inside the frame body (checked above).
    let length = i32::from(unsafe { load8(element, 1) });
    if length.wrapping_add(1) >= span {
        return Err(());
    }
    // SAFETY: as above; the element ID is the first of those bytes.
    let id = unsafe { load8(element, 0) };
    Ok((id == ELEMENT_CHALLENGE).then_some(element))
}

fn shared_auth_reject(vap: *const u8) {
    // SAFETY: VAP +0x98 is its connection state.
    if unsafe { load32(vap, 0x98) } == STATE_AUTH {
        new_state(STATE_INIT, 1536);
    }
}

#[cfg(port_name = "sta_auth_shared")]
#[unsafe(no_mangle)]
#[allow(clippy::too_many_arguments)]
pub unsafe extern "C" fn sta_auth_shared(
    node: *mut u8,
    _first: u32,
    element: *const u8,
    end: *const u8,
    _fourth: u32,
    _fifth: u32,
    sequence: u32,
    status: u32,
) {
    trace_entry!(sta_auth_shared);
    if node.is_null() {
        return;
    }
    // SAFETY: a node's VAP pointer is its first word.
    let vap = unsafe { load32(node, 0) } as usize as *mut u8;
    if vap.is_null() {
        return;
    }
    if status == STATUS_UNSUPPORTED_ALGORITHM {
        // SAFETY: g_ic +0x1fc is the station's dot11 authentication mode byte; retail falls back to 2.
        unsafe { store8(&raw mut g_ic, IC_DOT11_AUTHMODE, 2) };
        // SAFETY: wifi_log is variadic; retail passes the status word.
        unsafe {
            wifi_log(
                1,
                4,
                4,
                c"invalid status %d in shared auth response, retry auth request".as_ptr().cast(),
                STATUS_UNSUPPORTED_ALGORITHM,
            )
        };
        // SAFETY: send_mgmt takes the node, the management subtype and the authentication sequence.
        let _ = unsafe { ieee80211_send_mgmt(node, SUBTYPE_AUTH, 1) };
        return;
    }
    // SAFETY: VAP +0xa4 is its flag word.
    let privacy = unsafe { load32(vap, 0xa4) } & VAP_FLAG_PRIVACY != 0;
    // SAFETY: g_ic +0x1fc is the station's dot11 authentication mode byte.
    let mode = unsafe { load8(&raw const g_ic, IC_DOT11_AUTHMODE) };
    if !privacy || (mode != 2 && mode != 4) {
        shared_auth_reject(vap);
        return;
    }
    let challenge = match challenge_element(element, end) {
        Err(()) => {
            shared_auth_reject(vap);
            return;
        }
        Ok(found) => found,
    };
    if challenge.is_none() && element == end && sequence == 2 && status == 0 {
        return;
    }
    if sequence == 2 || sequence == 3 {
        // SAFETY: a found challenge element has its two header bytes inside the frame.
        let whole = challenge.is_some_and(|c| unsafe { load8(c, 1) } == CHALLENGE_LENGTH);
        if !whole {
            shared_auth_reject(vap);
            return;
        }
    }
    if sequence == 2 {
        // SAFETY: alloc_challenge takes the VAP and allocates its 128-byte challenge buffer.
        if unsafe { ieee80211_alloc_challenge(vap) } != 0 {
            if let Some(text) = challenge {
                // SAFETY: VAP +0xb0 is the 128-byte challenge buffer just allocated; the element
                // holds 128 bytes after its header, inside the frame (length + 1 < span above).
                unsafe {
                    let buffer = load32(vap, 0xb0) as usize as *mut c_void;
                    memcpy(buffer, text.wrapping_add(2).cast(), usize::from(CHALLENGE_LENGTH));
                }
            }
            // SAFETY: wifi_log is variadic; retail passes the sequence number 3.
            unsafe { wifi_log(1, 4, 4, c"auth_shared: sta send auth, seq=%d".as_ptr().cast(), 3u32) };
            // SAFETY: send_mgmt takes the node, the management subtype and the authentication sequence.
            let _ = unsafe { ieee80211_send_mgmt(node, SUBTYPE_AUTH, 3) };
        }
    } else if sequence == 4 {
        // SAFETY: VAP +0xb0 is the challenge buffer pointer (or null).
        let buffer = unsafe { load32(vap, 0xb0) } as usize as *mut c_void;
        if !buffer.is_null() {
            // SAFETY: OSI +176 is _free; it takes the buffer ieee80211_alloc_challenge allocated.
            unsafe {
                let free: unsafe extern "C" fn(*mut c_void) = core::mem::transmute(osi_word(176));
                free(buffer);
                store32(vap, 0xb0, 0);
            }
        }
        if status == 0 {
            new_state(STATE_ASSOC, 0);
        }
    }
}

/// `sta_rx_eapol`: g_misc_nvs fields (WPS), g_ic callback tables and state, frame layout.
const MISC_WPS_TYPE: usize = 4;
const MISC_WPS_STATUS: usize = 8;
const IC_WPA_CB: usize = 436;
const IC_WPA2_CB: usize = 440;
const IC_WPS_CB: usize = 444;
const IC_AUTHMODE: usize = 509;
const IC_WPA2_ENT_STATE: usize = 576;
const IC_WAPI_CB: usize = 628;
/// Receive buffer: +4 its descriptor (whose +4 is the frame), +22 the frame length.
const EBUF_DESC: usize = 4;
const EBUF_LEN: usize = 22;
const LLDESC_BUF: usize = 4;
/// Ethernet header: source address at +6, EtherType at +12, 14 bytes.
const ETHER_SRC: usize = 6;
const ETHER_TYPE: usize = 12;
const ETHER_HEADER: usize = 14;
/// EtherTypes as loaded little-endian from the frame (EAPOL 0x888e, WAPI 0x88b4).
const ETHERTYPE_EAPOL_LE: u16 = 0x8e88;
const ETHERTYPE_WAPI_LE: u16 = 0xb488;
/// Node +36 security protocol (1 WPA, 2 WAPI), +4 MAC address, +12 flags (bit 0 connected).
const NODE_SECURITY_PROTOCOL: usize = 36;
const NODE_MACADDR: usize = 4;
const NODE_FLAGS: usize = 12;
const SECURITY_WPA: u8 = 1;
const SECURITY_WAPI: u8 = 2;
/// Enterprise authentication modes, which take the peer address callback.
const AUTH_WPA2_ENT: u8 = 4;
const AUTH_WPA2_ENT_SHA256: u8 = 10;
const AUTH_WPA2_ENT_SHA384_SUITE_B: u8 = 13;
/// Callback table slots: wpa_funcs +20 rx_eapol, +64 config_bss; wpa2_funcs +16 deinit; wps +8.
const WPA_STA_RX_EAPOL: usize = 20;
const WPA_CONFIG_BSS: usize = 64;
const WPA2_DEINIT: usize = 16;
const WPS_RX_EAPOL: usize = 8;
const WPA2_ENT_EAP_SUCCESS: u32 = 2;
/// OSI +412 `_coex_wifi_release`.
const OSI_COEX_WIFI_RELEASE: usize = 412;

type RxCallback = unsafe extern "C" fn(*mut u8, *mut u8, i32) -> i32;

/// The received frame: buffer +4 -> descriptor, descriptor +4 -> frame.
fn eapol_frame(rx: *const u8) -> *mut u8 {
    // SAFETY: a receive buffer holds its descriptor pointer at +4, the descriptor its frame at +4.
    unsafe { load32(load32(rx, EBUF_DESC) as usize as *const u8, LLDESC_BUF) as usize as *mut u8 }
}

/// The EAPOL payload length: the frame length less the Ethernet header (retail's signed int).
fn eapol_length(rx: *const u8) -> i32 {
    // SAFETY: a receive buffer holds the frame length at +22.
    i32::from(unsafe { load16(rx, EBUF_LEN) }).wrapping_sub(ETHER_HEADER as i32)
}

/// Bit 0 of the VAP's BSS node flags: the station is connected.
fn bss_connected(vap: *const u8) -> i32 {
    // SAFETY: VAP +228 is its BSS node, whose flags word is at +12.
    unsafe { (load32(load32(vap, 228) as usize as *const u8, NODE_FLAGS) & 1) as i32 }
}

fn enterprise_mode() -> bool {
    // SAFETY: g_ic +509 is the station's authentication mode byte.
    let mode = unsafe { load8(&raw const g_ic, IC_AUTHMODE) };
    mode == AUTH_WPA2_ENT || mode == AUTH_WPA2_ENT_SHA256 || mode == AUTH_WPA2_ENT_SHA384_SUITE_B
}

/// The callback-table pointer at g_ic `offset`.
fn ic_table(offset: usize) -> *const u8 {
    // SAFETY: g_ic holds the WPA/WPA2/WPS/WAPI callback-table pointers at these offsets.
    unsafe { load32(&raw const g_ic, offset) as usize as *const u8 }
}

/// The function word at `slot` of a callback table, 0 if the table is null.
fn table_entry(table: *const u8, slot: usize) -> usize {
    if table.is_null() {
        return 0;
    }
    // SAFETY: a non-null callback table holds function words at its documented slots.
    unsafe { load32(table, slot) as usize }
}

#[cfg(port_name = "sta_rx_eapol")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_rx_eapol(vap: *mut u8, node: *mut u8, rx: *mut u8) -> i32 {
    trace_entry!(sta_rx_eapol);
    let frame = eapol_frame(rx);
    // SAFETY: g_misc_nvs points to the NVS-backed misc configuration; +4 WPS type, +8 WPS status.
    let (wps_type, wps_status) = unsafe {
        let misc = ptr::read(&raw const g_misc_nvs).cast_const();
        (load32(misc, MISC_WPS_TYPE), load32(misc, MISC_WPS_STATUS))
    };
    if wps_type != 0 && wps_status == 2 {
        let entry = table_entry(ic_table(IC_WPS_CB), WPS_RX_EAPOL);
        if entry != 0 {
            // SAFETY: the WPS table's +8 slot is its EAPOL receive callback (source, payload, length).
            let result = unsafe {
                let callback: RxCallback = core::mem::transmute(entry);
                callback(frame.wrapping_add(ETHER_SRC), frame.wrapping_add(ETHER_HEADER), eapol_length(rx))
            };
            let message = if result == 0 { c"wps handle eapol succeed" } else { c"wps handle eapol fail" };
            // SAFETY: wifi_log takes a NUL-terminated format without arguments here.
            unsafe { wifi_log(1, 36, 4, message.as_ptr().cast()) };
        }
        return 1;
    }
    // SAFETY: the frame holds its 14-byte Ethernet header.
    let ethertype = unsafe { load16(frame, ETHER_TYPE) };
    if ethertype != ETHERTYPE_EAPOL_LE && ethertype != ETHERTYPE_WAPI_LE {
        return 1i32.wrapping_add(bss_connected(vap));
    }
    timer_stop(&raw mut send_wake_null_timer);
    // SAFETY: node +36 is its security protocol byte.
    let protocol = unsafe { load8(node, NODE_SECURITY_PROTOCOL) };
    if bss_connected(vap) == 0 && protocol.wrapping_sub(SECURITY_WPA) > SECURITY_WAPI - SECURITY_WPA {
        return 1;
    }
    if enterprise_mode() {
        let address = node.wrapping_add(NODE_MACADDR);
        let entry = table_entry(ic_table(IC_WPA2_CB), 0);
        if entry == 0 {
            return 1;
        }
        // SAFETY: the WPA2 table's first slot is its EAPOL receive callback, which also takes the
        // peer address.
        let result = unsafe {
            let callback: unsafe extern "C" fn(*mut u8, *mut u8, i32, *mut u8) -> i32 =
                core::mem::transmute(entry);
            callback(frame.wrapping_add(ETHER_SRC), eapol_frame(rx).wrapping_add(ETHER_HEADER), eapol_length(rx), address)
        };
        // SAFETY: g_ic +576 is the WPA2-Enterprise EAP state.
        match unsafe { load32(&raw const g_ic, IC_WPA2_ENT_STATE) } {
            2 => {
                let entry = table_entry(ic_table(IC_WPA_CB), WPA_CONFIG_BSS);
                if entry != 0 {
                    // SAFETY: wpa_funcs +64 is config_bss, which takes the peer address.
                    unsafe {
                        let callback: unsafe extern "C" fn(*mut u8) = core::mem::transmute(entry);
                        callback(address);
                    }
                }
            }
            3 => {
                let entry = table_entry(ic_table(IC_WPA2_CB), WPA2_DEINIT);
                if entry != 0 {
                    // SAFETY: wpa2_funcs +16 is deinit, which takes the receive callback's result.
                    unsafe {
                        let callback: unsafe extern "C" fn(i32) = core::mem::transmute(entry);
                        callback(result);
                    }
                }
            }
            _ => {}
        }
        return 1;
    }
    if protocol == SECURITY_WAPI {
        // SAFETY: as above, the frame holds its EtherType at +12.
        if unsafe { load16(frame, ETHER_TYPE) } == ETHERTYPE_WAPI_LE {
            let entry = table_entry(ic_table(IC_WAPI_CB), 0);
            if entry != 0 {
                // SAFETY: the WAPI table's first slot is its receive callback (source, payload, length).
                unsafe {
                    let callback: RxCallback = core::mem::transmute(entry);
                    callback(frame.wrapping_add(ETHER_SRC), eapol_frame(rx).wrapping_add(ETHER_HEADER), eapol_length(rx));
                }
            }
        }
        return 1;
    }
    // SAFETY: wifi_log takes a NUL-terminated format without arguments here.
    unsafe { wifi_log(1, 36, 5, c"wpa_psk start".as_ptr().cast()) };
    // SAFETY: g_ic +576 is the WPA2-Enterprise EAP state.
    if enterprise_mode() && unsafe { load32(&raw const g_ic, IC_WPA2_ENT_STATE) } != WPA2_ENT_EAP_SUCCESS {
        return 1;
    }
    // SAFETY: OSI +412 is _coex_wifi_release; retail releases event 40.
    unsafe {
        let release: unsafe extern "C" fn(u32) = core::mem::transmute(osi_word(OSI_COEX_WIFI_RELEASE));
        release(40);
    }
    let table = ic_table(IC_WPA_CB);
    if !table.is_null() {
        // SAFETY: wpa_funcs +20 is sta_rx_eapol (source, payload, length), called as the graded retail body does.
        let result = unsafe {
            let callback: RxCallback = core::mem::transmute(load32(table, WPA_STA_RX_EAPOL) as usize);
            callback(frame.wrapping_add(ETHER_SRC), eapol_frame(rx).wrapping_add(ETHER_HEADER), eapol_length(rx))
        };
        let message = if result == 0 { c"wpa_psk handle fail" } else { c"wpa_psk handle succeed" };
        // SAFETY: wifi_log takes a NUL-terminated format without arguments here.
        unsafe { wifi_log(1, 36, 5, message.as_ptr().cast()) };
    }
    1
}
