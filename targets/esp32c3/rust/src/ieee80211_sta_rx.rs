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
    static mut g_ic: [u8; crate::G_IC_BYTES];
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
    static mut g_hmac_cnt: u8;
    static mut gScanStruct: u8;
    static mut mesh_rxcb: *mut c_void;
    static mut sta_rxcb: *mut c_void;
    static esp_mesh_quick_funcs: u8;
    fn memcmp(first: *const c_void, second: *const c_void, length: usize) -> i32;
    fn ic_ebuf_recycle_rx(packet: *mut u8);
    fn check_bss_queue(bssid: *const u8) -> i32;
    fn ieee80211_gettid(frame: *const u8) -> u8;
    fn ieee80211_ampdu_reorder(node: *mut u8, receive: *mut u8) -> i32;
    fn ieee80211_crypto_decap(node: *mut u8, packet: *mut u8, header_length: i32) -> *mut c_void;
    fn ieee80211_decap(packet: *mut u8, header: *const u8, frame_len: u32, header_len: u32) -> *mut u8;
    fn ieee80211_decap_amsdu(vap: *mut u8, packet: *mut u8) -> *mut u8;
    fn pm_hmac_rx_data_process(data: *mut u8, length: u32);
    #[link_name = "sta_rx_eapol"]
    fn rx_eapol_external(vap: *mut u8, node: *mut u8, rx: *mut u8) -> i32;
    #[link_name = "sta_bip_check"]
    fn bip_check_external(receive: *mut u8) -> i32;
    #[link_name = "sta_recv_ctl"]
    fn recv_ctl_external(node: *mut u8, buffer: *mut u8, subtype: u32);
    #[link_name = "sta_recv_mgmt"]
    fn recv_mgmt_external(vap: *mut u8, buffer: *mut u8, subtype: u32, rssi: i32, channel: u32);
    fn ieee80211_find_ie(id: u8, elements: *const u8, length: i32) -> *const u8;
    #[link_name = "sta_assoc_comeback"]
    fn assoc_comeback_external();
    fn ieee80211_setup_rates(node: *mut u8, rates: *const u8, extended: *const u8, flags: u32) -> i32;
    fn ieee80211_parse_wmeparams(node: *mut u8, element: *const u8) -> i32;
    fn ieee80211_wme_updateparams(node: *mut c_void, params: *const u8);
    fn ieee80211_ht_node_init(node: *mut u8);
    fn ieee80211_ht_updateparams(node: *mut u8, htcap: *const u8, htinfo: *const u8);
    fn ieee80211_setup_htrates(node: *mut u8, element: *const u8, flags: u32) -> i32;
    fn ieee80211_setup_basic_htrates(node: *mut u8, element: *const u8);
    fn sta_is_bss_max_idle_enabled() -> u32;
    #[link_name = "ieee80211_set_bss_max_idle_period"]
    fn set_bss_max_idle_period_external(node: *mut u8, element: *const u8);
    #[link_name = "ieee80211_parse_obss_scan_param"]
    fn parse_obss_scan_param_external(node: *mut u8, element: *const u8);
    fn ieee80211_set_shortslottime(ic: *mut u8, enabled: i32);
    fn ic_update_sta_tsf(local: u32, bss_low: u32, bss_high: u32);
    fn ieee80211_setup_lr_rates(node: *mut u8, rates: *const u8, flags: u32);
    #[link_name = "ieee80211_is_lr_only"]
    fn is_lr_only_external(node: *const u8) -> i32;
    fn ieee80211_setup_phy_mode(node: *mut u8, ht: u32);
    fn wifi_set_rx_policy(policy: u32);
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
        let vap = load32((&raw const g_ic).cast::<u8>(), 16) as usize as *const u8;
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
    unsafe { sta_new_state_external((&raw const g_ic).cast::<u8>(), state, reason) }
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
        let table = load32((&raw const g_ic).cast::<u8>(), 0x1b4) as usize as *const u8;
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
    let vap = unsafe { load32((&raw const g_ic).cast::<u8>(), 16) as usize as *mut u8 };
    if unsafe { load32(vap, 228) } == 0 {
        return;
    }
    timer_stop(vap.wrapping_add(84));
    // SAFETY: argument-free retail query.
    let wpa3 = unsafe { wpa3_enabled_external() } != 0;
    // SAFETY: g_ic +508 is the station's 802.11 authentication mode byte (6 = SAE).
    if wpa3 && unsafe { load8((&raw const g_ic).cast::<u8>(), 508) } == 6 {
        // SAFETY: g_ic +436 is the WPA callback table; +100 clears the current PMKSA.
        unsafe {
            let table = load32((&raw const g_ic).cast::<u8>(), 436) as usize as *const u8;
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
        unsafe { store8((&raw mut g_ic).cast::<u8>(), IC_DOT11_AUTHMODE, 2) };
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
    let mode = unsafe { load8((&raw const g_ic).cast::<u8>(), IC_DOT11_AUTHMODE) };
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
    let mode = unsafe { load8((&raw const g_ic).cast::<u8>(), IC_AUTHMODE) };
    mode == AUTH_WPA2_ENT || mode == AUTH_WPA2_ENT_SHA256 || mode == AUTH_WPA2_ENT_SHA384_SUITE_B
}

/// The callback-table pointer at g_ic `offset`.
fn ic_table(offset: usize) -> *const u8 {
    // SAFETY: g_ic holds the WPA/WPA2/WPS/WAPI callback-table pointers at these offsets.
    unsafe { load32((&raw const g_ic).cast::<u8>(), offset) as usize as *const u8 }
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
        match unsafe { load32((&raw const g_ic).cast::<u8>(), IC_WPA2_ENT_STATE) } {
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
    if enterprise_mode() && unsafe { load32((&raw const g_ic).cast::<u8>(), IC_WPA2_ENT_STATE) } != WPA2_ENT_EAP_SUCCESS {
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

/// `sta_input`: receive-buffer (ebuf) fields beyond those above.
const EBUF_DATA: usize = 16;
const EBUF_HDR_LEN: usize = 20;
const EBUF_FLAGS: usize = 28;
const EBUF_TXDESC: usize = 44;
/// VAP fields.
const VAP_BEACON_TIMER: usize = 24;
const VAP_STATE: usize = 152;
const VAP_BSS: usize = 228;
const VAP_BCAST_NODE: usize = 232;
const VAP_LAST_RX_CHANNEL: usize = 304;
const STATE_RUN: u32 = 5;
/// Node fields: per-TID receive sequence numbers and their reset flags, receive antenna.
const NODE_RXSEQS: usize = 210;
const NODE_RXSEQ_RESET: usize = 246;
const NODE_ANT: usize = 696;
/// 802.11 header: frame control, addresses, sequence control; 24 bytes without QoS/HT control.
const FRAME_FC1: usize = 1;
const FRAME_ADDR1: usize = 4;
const FRAME_ADDR2: usize = 10;
const FRAME_ADDR3: usize = 16;
const FRAME_SEQ: usize = 22;
const FRAME_HEADER: u32 = 24;
const FC0_VERSION: u8 = 0x03;
const FC0_TYPE: u8 = 0x0c;
const FC0_SUBTYPE: u8 = 0xf0;
const TYPE_MGT: u8 = 0x00;
const TYPE_CTL: u8 = 0x04;
const TYPE_DATA: u8 = 0x08;
const SUBTYPE_QOS_DATA: u8 = 0x80;
const SUBTYPE_PROBE_RESP: u8 = 0x50;
const SUBTYPE_BEACON: u8 = 0x80;
const SUBTYPE_DISASSOC: u8 = 0xa0;
const SUBTYPE_AUTH_FRAME: u8 = 0xb0;
const SUBTYPE_DEAUTH: u8 = 0xc0;
const SUBTYPE_ACTION: u8 = 0xd0;
const FC1_DIR: u8 = 0x03;
const DIR_NODS: u8 = 0;
const DIR_FROMDS: u8 = 2;
const DIR_DSTODS: u8 = 3;
const FC1_RETRY: u8 = 0x08;
const FC1_PROTECTED: u8 = 0x40;
const FC1_ORDER: u8 = 0x80;
/// The management-frame TID slot (IEEE80211_RX_SEQ_SIZE - 1).
const MGMT_TID: u32 = 17;
/// g_ic: mesh enabled word, PMF configuration halfword.
const IC_MESH_ENABLED: usize = 116;
const IC_PMF_CONFIG: usize = 516;
/// gScanStruct +70: scan state, bit 0 running.
const SCAN_SS_STATE: usize = 70;
/// esp_mesh_quick_funcs slots: +28 peer lookup by address, +40 beacon interval (seconds).
const MESH_PEER_LOOKUP: usize = 28;
const MESH_BEACON_INTERVAL: usize = 40;
/// OSI +224 `_timer_arm`.
const OSI_TIMER_ARM: usize = 224;
/// The ESP-NOW vendor action category (127) and OUI.
const CATEGORY_VENDOR: u8 = 127;
static ESPNOW_OUI: [u8; 3] = [0x18, 0xfe, 0x34];
/// What sta_input returns when it hands a data frame on (IEEE80211_FC0_TYPE_DATA).
const INPUT_DATA: i32 = 8;

fn recycle(buffer: *mut u8, kind: u32) -> i32 {
    // SAFETY: the receive buffer goes back to the driver; retail returns the frame type.
    unsafe { ic_ebuf_recycle_rx(buffer) };
    kind as i32
}

fn bytes_equal(first: *const u8, second: *const u8, length: usize) -> bool {
    // SAFETY: callers compare addresses or an OUI inside the frame, node or a static; retail calls memcmp.
    unsafe { memcmp(first.cast(), second.cast(), length) == 0 }
}

/// The 802.11 header length: 24, 30 with four addresses, +2 for QoS data, +4 with an HT control.
fn header_length(frame: *const u8) -> u32 {
    // SAFETY: the frame holds its frame-control bytes.
    let (fc0, fc1) = unsafe { (load8(frame, 0), load8(frame, FRAME_FC1)) };
    let mut length = if fc1 & FC1_DIR == DIR_DSTODS { 30 } else { FRAME_HEADER };
    if fc0 & (FC0_TYPE | SUBTYPE_QOS_DATA) == TYPE_DATA | SUBTYPE_QOS_DATA {
        length = length.wrapping_add(2);
    }
    if fc1 & FC1_ORDER != 0 {
        length = length.wrapping_add(4);
    }
    length
}

fn hmac_count16(offset: usize) {
    // SAFETY: g_hmac_cnt is retail's receive statistics block; halfword counters at +10 and +18.
    unsafe {
        let base = &raw mut g_hmac_cnt;
        store16(base, offset, load16(base, offset).wrapping_add(1));
    }
}

fn hmac_count32(offset: usize) {
    // SAFETY: g_hmac_cnt is retail's receive statistics block; word counters at +0 and +4.
    unsafe {
        let base = &raw mut g_hmac_cnt;
        store32(base, offset, load32(base, offset).wrapping_add(1));
    }
}

fn mesh_enabled() -> bool {
    // SAFETY: g_ic +116 is the mesh-enabled word.
    unsafe { load32((&raw const g_ic).cast::<u8>(), IC_MESH_ENABLED) != 0 }
}

/// The function word at `slot` of esp_mesh_quick_funcs.
fn mesh_function(slot: usize) -> usize {
    // SAFETY: esp_mesh_quick_funcs is retail's mesh function table.
    unsafe { load32(&raw const esp_mesh_quick_funcs, slot) as usize }
}

struct Received {
    vap: *mut u8,
    buffer: *mut u8,
    node: *mut u8,
    frame: *mut u8,
    length: u32,
    header: u32,
    subtype: u8,
    direction: u8,
    same_address: bool,
}

/// From retail's `data_decap`: decrypt or skip the header, decapsulate, and hand the frame to the
/// EAPOL path, the mesh receive callback or the station receive callback.
fn data_decap(rx: Received) -> i32 {
    let Received { vap, mut buffer, node, frame, length, header, subtype, direction, same_address } = rx;
    if direction != DIR_FROMDS {
        return recycle(buffer, u32::from(TYPE_DATA));
    }
    let mut key: *mut c_void = ptr::null_mut();
    // SAFETY: the frame holds its frame-control bytes.
    if unsafe { load8(frame, FRAME_FC1) } & FC1_PROTECTED != 0 {
        // SAFETY: crypto_decap takes the node, the receive buffer and the header length.
        key = unsafe { ieee80211_crypto_decap(node, buffer, header as i32) };
        if key.is_null() {
            return recycle(buffer, u32::from(TYPE_DATA));
        }
    } else {
        // SAFETY: the buffer's descriptor (+4) holds the frame pointer at +4; skip the header (+20).
        unsafe {
            let descriptor = load32(buffer, EBUF_DESC) as usize as *mut u8;
            let payload = load32(descriptor, LLDESC_BUF);
            store32(descriptor, LLDESC_BUF, payload.wrapping_add(u32::from(load16(buffer, EBUF_HDR_LEN))));
        }
    }
    let qos = if subtype == SUBTYPE_QOS_DATA {
        // SAFETY: a QoS data header carries its QoS control after the 24-byte header.
        unsafe { load8(frame, FRAME_HEADER as usize) }
    } else {
        0
    };
    // SAFETY: decap takes the buffer, the 802.11 header, the frame length and the header length.
    buffer = unsafe { ieee80211_decap(buffer, frame, length, header) };
    if buffer.is_null() {
        return INPUT_DATA;
    }
    // SAFETY: the EAPOL path takes the VAP, the node and the decapsulated buffer.
    if unsafe { rx_eapol_external(vap, node, buffer) } == 1 {
        return recycle(buffer, u32::from(TYPE_DATA));
    }
    // SAFETY: g_ic +509 is the station's authentication mode byte (1 = open).
    if key.is_null() && unsafe { load8((&raw const g_ic).cast::<u8>(), IC_AUTHMODE) } != 1 {
        return recycle(buffer, u32::from(TYPE_DATA));
    }
    if qos & 0x80 != 0 {
        hmac_count16(18);
        // SAFETY: decap_amsdu takes the VAP and the buffer, and returns the first subframe or null.
        buffer = unsafe { ieee80211_decap_amsdu(vap, buffer) };
        if buffer.is_null() {
            return INPUT_DATA;
        }
    }
    // SAFETY: the buffer's flag word is at +28; bit 16 marks a mesh frame.
    if mesh_enabled() && unsafe { load32(buffer, EBUF_FLAGS) } & 0x10000 != 0 {
        // SAFETY: VAP +152 is its connection state.
        if unsafe { load32(vap, VAP_STATE) } == STATE_RUN {
            // SAFETY: the mesh table's +40 slot returns the beacon interval in seconds; OSI +224 is
            // _timer_arm(timer, ms, repeat) and VAP +24 the beacon timer.
            unsafe {
                let interval: unsafe extern "C" fn() -> u32 = core::mem::transmute(mesh_function(MESH_BEACON_INTERVAL));
                let delay = interval().wrapping_mul(1000);
                let arm: unsafe extern "C" fn(*mut u8, u32, u32) = core::mem::transmute(osi_word(OSI_TIMER_ARM));
                arm(vap.wrapping_add(VAP_BEACON_TIMER), delay, 0);
            }
        }
        // SAFETY: mesh_rxcb is the mesh receive callback or null.
        let receive = unsafe { ptr::read(&raw const mesh_rxcb) };
        if !receive.is_null() {
            let data = eapol_frame(buffer);
            // SAFETY: the mesh callback takes (0, frame, length, source address, flags).
            unsafe {
                let receive: unsafe extern "C" fn(u32, *mut u8, u32, *mut u8, u32) = core::mem::transmute(receive);
                receive(0, data, u32::from(load16(buffer, EBUF_LEN)), data.wrapping_add(ETHER_SRC), u32::from(load16(buffer, EBUF_FLAGS)));
            }
        }
        return recycle(buffer, u32::from(TYPE_DATA));
    }
    // SAFETY: sta_rxcb is the station receive callback or null.
    let receive = unsafe { ptr::read(&raw const sta_rxcb) };
    if receive.is_null() {
        return recycle(buffer, u32::from(TYPE_DATA));
    }
    // SAFETY: the buffer's length is at +22; the power-management hook takes the frame and length.
    unsafe { pm_hmac_rx_data_process(eapol_frame(buffer), u32::from(load16(buffer, EBUF_LEN))) };
    if same_address {
        return recycle(buffer, u32::from(TYPE_DATA));
    }
    // SAFETY: the station callback takes (frame, length, buffer) and owns the buffer from here.
    unsafe {
        let receive: unsafe extern "C" fn(*mut u8, u32, *mut u8) = core::mem::transmute(receive);
        receive(eapol_frame(buffer), u32::from(load16(buffer, EBUF_LEN)), buffer);
    }
    INPUT_DATA
}

/// From retail's `set_lengths`: record the lengths and dispatch control, management and data.
fn dispatch(rx: Received, kind: u8, rssi: u32, channel: u32) -> i32 {
    let header = header_length(rx.frame);
    // SAFETY: the receive buffer holds its payload length at +22 and header length at +20.
    unsafe {
        store16(rx.buffer, EBUF_LEN, rx.length.wrapping_sub(4).wrapping_sub(header) as u16);
        store16(rx.buffer, EBUF_HDR_LEN, header as u16);
    }
    let rx = Received { header, ..rx };
    if kind == TYPE_CTL {
        // SAFETY: the control path takes the node, the buffer and the subtype.
        unsafe { recv_ctl_external(rx.node, rx.buffer, u32::from(rx.subtype)) };
        return recycle(rx.buffer, u32::from(kind));
    }
    if kind == TYPE_MGT {
        hmac_count16(10);
        if rx.same_address {
            return recycle(rx.buffer, u32::from(kind));
        }
        if rx.direction != DIR_NODS {
            // SAFETY: wifi_log is variadic; retail passes the direction.
            unsafe { wifi_log(1, 36, 5, c"mgmt dir=%d not NODS".as_ptr().cast(), u32::from(rx.direction)) };
            return recycle(rx.buffer, u32::from(kind));
        }
        if rx.length <= 23 {
            return recycle(rx.buffer, u32::from(kind));
        }
        // SAFETY: g_ic +516 is the PMF configuration; the frame holds addr1; bip_check takes the buffer.
        let protected_group = unsafe {
            load16((&raw const g_ic).cast::<u8>(), IC_PMF_CONFIG) != 0
                && load8(rx.frame, FRAME_ADDR1) & 1 != 0
                && bip_check_external(rx.buffer) != 0
        };
        if protected_group {
            return recycle(rx.buffer, u32::from(kind));
        }
        // SAFETY: the management path takes the VAP, buffer, subtype, signed RSSI and channel.
        unsafe { recv_mgmt_external(rx.vap, rx.buffer, u32::from(rx.subtype), rssi as i32, channel) };
        return recycle(rx.buffer, u32::from(kind));
    }
    if kind != TYPE_DATA {
        return recycle(rx.buffer, u32::from(kind));
    }
    hmac_count32(4);
    // SAFETY: VAP +228 is its BSS node.
    let no_bss = unsafe { load32(rx.vap, VAP_BSS) } == 0;
    if no_bss || rx.length < header || (rx.direction != DIR_FROMDS && rx.direction != DIR_DSTODS) {
        return recycle(rx.buffer, u32::from(TYPE_DATA));
    }
    // SAFETY: reorder takes the node and the buffer; nonzero means it kept the buffer.
    if unsafe { ieee80211_ampdu_reorder(rx.node, rx.buffer) } != 0 {
        return INPUT_DATA;
    }
    data_decap(rx)
}

/// The duplicate check on a unicast data or management frame. `None` when it is a duplicate
/// (recycled), `Some(true)` to go on, `Some(false)` when the sequence bookkeeping is skipped.
fn sequence_check(rx: &Received, fc0: u8, kind: u8) -> Option<bool> {
    let frame = rx.frame;
    // SAFETY: gettid takes the frame; the frame holds its sequence control at +22.
    let (mut tid, sequence) = unsafe { (u32::from(ieee80211_gettid(frame)), load16(frame, FRAME_SEQ)) };
    let mut check_retry = true;
    // SAFETY: the receive buffer holds its flags halfword at +28.
    unsafe { store16(rx.buffer, EBUF_FLAGS, sequence >> 4) };
    if kind == TYPE_MGT {
        tid = MGMT_TID;
        if rx.subtype == SUBTYPE_ACTION {
            // SAFETY: the frame holds its frame-control bytes.
            let protected = unsafe { load8(frame, FRAME_FC1) } & FC1_PROTECTED != 0;
            let body_offset: u32 = if protected { 32 } else { FRAME_HEADER };
            let body = frame.wrapping_add(body_offset as usize);
            // SAFETY: reads the frame's category byte, matching the graded retail body.
            let vendor = unsafe { load8(body, 0) } == CATEGORY_VENDOR
                && bytes_equal(body.wrapping_add(1), ESPNOW_OUI.as_ptr(), ESPNOW_OUI.len());
            if vendor {
                return if rx.length < body_offset.wrapping_add(8) { None } else { Some(false) };
            }
        } else if rx.subtype == SUBTYPE_PROBE_RESP {
            let source = frame.wrapping_add(FRAME_ADDR2);
            // SAFETY: check_bss_queue takes a BSSID inside the frame.
            if unsafe { check_bss_queue(source) } != 0 {
                // SAFETY: the frame holds addr2; wifi_log is variadic with six byte arguments.
                unsafe {
                    wifi_log(
                        1,
                        36,
                        5,
                        c"probe ap already in q: %02x:%02x:%02x:%02x:%02x:%02x, discard".as_ptr().cast(),
                        u32::from(load8(source, 0)),
                        u32::from(load8(source, 1)),
                        u32::from(load8(source, 2)),
                        u32::from(load8(source, 3)),
                        u32::from(load8(source, 4)),
                        u32::from(load8(source, 5)),
                    )
                };
                return None;
            }
        } else if rx.subtype == SUBTYPE_AUTH_FRAME {
            check_retry = false;
        }
    } else if kind == TYPE_DATA && fc0 & 0xc0 == 0xc0 {
        return Some(false);
    }
    let slot_offset = NODE_RXSEQS.wrapping_add((tid as usize).wrapping_mul(2));
    let reset_offset = NODE_RXSEQ_RESET.wrapping_add(tid as usize);
    // SAFETY: the node holds 18 sequence slots at +210 and their reset flags at +246; tid <= 17
    // (gettid's range, or the management slot).
    unsafe {
        if load8(rx.node, reset_offset) != 0 {
            store8(rx.node, reset_offset, 0);
        } else if check_retry
            && load8(frame, FRAME_FC1) & FC1_RETRY != 0
            && load16(rx.node, slot_offset) == sequence
            && load32(rx.vap, VAP_BCAST_NODE) as usize != rx.node as usize
        {
            wifi_log(1, 36, 5, c"sta recv dup seq=%d tid=%d, discard".as_ptr().cast(), u32::from(sequence), tid);
            return None;
        }
        store16(rx.node, slot_offset, sequence);
    }
    Some(true)
}

#[cfg(port_name = "sta_input")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_input(vap: *mut u8, buffer: *mut u8, rssi: u32, channel: u32) -> i32 {
    trace_entry!(sta_input);
    // SAFETY: the receive buffer's +16 is its RX metadata; the frame length is the low 12 bits of +44.
    let meta = unsafe { load32(buffer, EBUF_DATA) } as usize as *const u8;
    // SAFETY: as above.
    let length = unsafe { load32(meta, 44) } & 0xfff;
    hmac_count32(0);
    if vap.is_null() {
        return recycle(buffer, 255);
    }
    // SAFETY: VAP +228 is its BSS node and +232 its broadcast node.
    let mut node = unsafe { load32(vap, VAP_BSS) } as usize as *mut u8;
    if node.is_null() {
        // SAFETY: as above.
        node = unsafe { load32(vap, VAP_BCAST_NODE) } as usize as *mut u8;
    }
    if node.is_null() {
        // SAFETY: wifi_log is variadic; retail logs its source file and line, then hangs.
        unsafe { wifi_log(1, 2048, 1, c"%s %d\n".as_ptr().cast(), c"ieee80211_sta.c".as_ptr(), 1067u32) };
        #[allow(clippy::empty_loop)]
        loop {}
    }
    // SAFETY: node +696 is its receive antenna; metadata bit 31 of +28 carries it.
    unsafe { store8(node, NODE_ANT, (load32(meta, 28) >> 31) as u8) };
    // SAFETY: the buffer's +44 is its TX descriptor; bit 5 of its first word marks a frame already
    // received through the A-MPDU reorder queue.
    let reordered = unsafe { load32(load32(buffer, EBUF_TXDESC) as usize as *const u8, 0) } & 0x20 != 0;
    if reordered {
        let frame = eapol_frame(buffer);
        // SAFETY: the frame holds its frame-control bytes.
        let direction = unsafe { load8(frame, FRAME_FC1) } & FC1_DIR;
        let header = header_length(frame);
        return data_decap(Received {
            vap,
            buffer,
            node,
            frame,
            length,
            header,
            subtype: SUBTYPE_QOS_DATA,
            direction,
            same_address: false,
        });
    }
    if length <= 15 {
        return recycle(buffer, 255);
    }
    let frame = eapol_frame(buffer);
    // SAFETY: the frame holds its frame-control bytes.
    let fc0 = unsafe { load8(frame, 0) };
    if fc0 & FC0_VERSION != 0 {
        return recycle(buffer, 255);
    }
    // SAFETY: as above.
    let fc1 = unsafe { load8(frame, FRAME_FC1) };
    let kind = fc0 & FC0_TYPE;
    let subtype = fc0 & FC0_SUBTYPE;
    let direction = fc1 & FC1_DIR;
    if fc1 & FC1_PROTECTED != 0 {
        if kind == TYPE_MGT && fc0 & 0xe0 != SUBTYPE_DEAUTH && subtype != SUBTYPE_DISASSOC {
            return recycle(buffer, u32::from(kind));
        }
        if kind == TYPE_DATA && fc0 & 0x70 == 0x40 {
            // SAFETY: the frame's second byte is writable frame control.
            unsafe { store8(frame, FRAME_FC1, fc1 & !FC1_PROTECTED) };
        }
    }
    let same_address =
        direction == DIR_FROMDS && bytes_equal(frame.wrapping_add(FRAME_ADDR1), frame.wrapping_add(FRAME_ADDR3), 6);
    let mut accepted = false;
    if mesh_enabled() && kind == TYPE_MGT && subtype == SUBTYPE_BEACON {
        // SAFETY: the mesh table's +28 slot looks a peer up by address (address, 0, rssi).
        let found = unsafe {
            let lookup: unsafe extern "C" fn(*const u8, u32, u32) -> u32 = core::mem::transmute(mesh_function(MESH_PEER_LOOKUP));
            lookup(frame.wrapping_add(FRAME_ADDR2), 0, rssi)
        };
        accepted = found.wrapping_sub(2) & !2 == 0;
    }
    if !accepted && !bytes_equal(frame.wrapping_add(FRAME_ADDR2), node.wrapping_add(NODE_MACADDR), 6) {
        // Retail's order: the scan state is read only after the action test, and mesh_enabled is
        // read again (the peer lookup may have changed it).
        let foreign_ok = (kind == TYPE_MGT && subtype == SUBTYPE_ACTION)
            // SAFETY: gScanStruct +70 is the scan state; bit 0 is set while a scan runs.
            || (unsafe { load8(&raw const gScanStruct, SCAN_SS_STATE) } & 1 != 0
                && kind == TYPE_MGT
                && (subtype == SUBTYPE_BEACON || subtype == SUBTYPE_PROBE_RESP))
            || (mesh_enabled() && kind == TYPE_MGT && subtype == SUBTYPE_BEACON);
        if !foreign_ok {
            return recycle(buffer, u32::from(kind));
        }
    }
    // SAFETY: VAP +304 is the channel of the last received frame.
    unsafe { store8(vap, VAP_LAST_RX_CHANNEL, channel as u8) };
    let rx = Received { vap, buffer, node, frame, length, header: 0, subtype, direction, same_address };
    // SAFETY: the frame holds addr1.
    if fc0 & TYPE_CTL == 0 && unsafe { load8(frame, FRAME_ADDR1) } & 1 == 0 && sequence_check(&rx, fc0, kind).is_none() {
        return recycle(buffer, u32::from(kind));
    }
    dispatch(rx, kind, rssi, channel)
}

/// `sta_recv_assoc`: association response body (after the 24-byte header): capability, status,
/// association ID, then elements.
const ASSOC_STATUS_REJECTED_TEMPORARILY: u16 = 30;
const ASSOC_STATUS_BASIC_RATE_MISMATCH: u16 = 18;
const STATUS_INVALID_PMKID: u32 = 53;
const REASON_COMEBACK_TIME_TOO_LONG: u32 = 208;
const SUBTYPE_ASSOC_RESP: u32 = 16;
const COMEBACK_MAX_TUS: u32 = 5000;
/// Element IDs the association response parser keeps.
const EID_RATES: u8 = 1;
const EID_HTCAP: u8 = 45;
const EID_RSN: u8 = 48;
const EID_XRATES: u8 = 50;
const EID_TIMEOUT: u8 = 56;
const EID_HTINFO: u8 = 61;
const EID_OBSS_SCAN: u8 = 74;
const EID_BSS_MAX_IDLE: u8 = 90;
const EID_EXTCAP: u8 = 127;
const EID_VENDOR: u8 = 221;
const EID_EXTENSION: u8 = 255;
const EXT_OWE_DH: u8 = 32;
/// Vendor element OUI+type words as loaded little-endian from element +2.
const VENDOR_WME: u32 = 0x02f2_5000;
const VENDOR_ESP_LR: u32 = 0x0734_fe18;
const VENDOR_ESP_MFR: u32 = 0xdd34_fe18;
const VENDOR_ESP_OUI: u32 = 0x0034_fe18;
const VENDOR_HT_CAP: u32 = 0x334c_9000;
const VENDOR_HT_INFO: u32 = 0x344c_9000;
/// Node fields used by the association response.
const NODE_BSS_TSF: usize = 24;
const NODE_LOCAL_TSF: usize = 32;
const NODE_ASSOCID: usize = 38;
const NODE_CAPINFO: usize = 42;
const NODE_ERP_INFO: usize = 44;
const NODE_PHY_MODE: usize = 50;
const NODE_WME_PARAM_COUNT: usize = 135;
const NODE_HT2040_COEX: usize = 744;
const NODE_COMEBACK_RETRIES: usize = 948;
const NODE_FLAG_QOS: u32 = 2;
/// VAP fields: timers, flags, association clock, HT flags.
const VAP_MLME_TIMER: usize = 4;
const VAP_COMEBACK_TIMER: usize = 84;
const VAP_FLAGS: usize = 0xa4;
const VAP_ASSOC_CLOCK: usize = 172;
const VAP_FLAGS_HT: usize = 324;
const VAP_FLAG_WME: u32 = 0x2000;
const FHT_HT: u32 = 0x0008_0000;
const FHT_VENDOR_HT: u32 = 0x1000_0000;
/// g_ic fields: connection manager, flags, callbacks, HT 20/40 flags, LoRa vendor IE.
const IC_CNX_MGR: usize = 0;
const IC_FLAGS: usize = 28;
const IC_USER_IE_MFR_RECV_CB: usize = 156;
const IC_VND_IE_CB: usize = 200;
const IC_VND_IE_CB_CTX: usize = 204;
const IC_HT2040_FLAGS: usize = 572;
const IC_VND_LORA_IE: usize = 680;
const IC_FLAG_USEPROT: u32 = 0x0010_0000;
const CAPINFO_SHORTSLOT: u16 = 0x0400;
const AUTH_WPA3_OWE: u8 = 15;
const CNX_CURRENT_BSS: usize = 4064;
const WPA_OWE_PROCESS_ASSOC_RESP: usize = 96;
const OSI_TIMER_SETFN: usize = 236;
const OSI_TIMER_ARM_US: usize = 240;
/// MMIO word read for the association clock.
const ASSOC_CLOCK_REGISTER: usize = 0x6003_5000;

#[derive(Default)]
struct AssocElements {
    rates: Option<*const u8>,
    extended_rates: Option<*const u8>,
    wme: Option<*const u8>,
    ht_cap: Option<*const u8>,
    ht_info: Option<*const u8>,
    rsn: Option<*const u8>,
    extension: Option<*const u8>,
    extension_length: u32,
    obss: Option<*const u8>,
    max_idle: Option<*const u8>,
    extended_cap: Option<*const u8>,
    mesh_first: Option<*const u8>,
    mesh_second: Option<*const u8>,
    mesh_extra: Option<*const u8>,
}

fn or_null(element: Option<*const u8>) -> *const u8 {
    element.unwrap_or(ptr::null())
}

/// The OUI+type word at element +2 (callers check the element is at least four bytes long).
fn vendor_word(element: *const u8) -> u32 {
    // SAFETY: the element has at least four bytes after its header (checked by the caller).
    unsafe { load32(element, 2) }
}

fn osi_timer(offset: usize, timer: *mut u8) {
    // SAFETY: OSI +228 is _timer_disarm and +232 _timer_done; both take the timer.
    unsafe {
        let call: unsafe extern "C" fn(*mut u8) = core::mem::transmute(osi_word(offset));
        call(timer);
    }
}

/// A refused association: the comeback timer for a temporary refusal, else back to INIT.
fn assoc_refused(node: *mut u8, owner: *mut u8, elements: *const u8, end: *const u8, status: u16) -> i32 {
    if status == ASSOC_STATUS_REJECTED_TEMPORARILY {
        let span = (end as usize).wrapping_sub(elements as usize) as i32;
        // SAFETY: find_ie searches the response's elements, up to the frame end.
        let timeout = unsafe { ieee80211_find_ie(EID_TIMEOUT, elements, span) };
        // SAFETY: the timeout element has seven bytes inside the frame (checked first).
        if !timeout.is_null()
            && end as usize >= (timeout as usize).wrapping_add(7)
            && unsafe { load8(timeout, 2) } == 3
        {
            // SAFETY: as above; the comeback time is the word at +3.
            let delay = unsafe { load32(timeout, 3) };
            if delay != 0 {
                if delay > COMEBACK_MAX_TUS {
                    // SAFETY: wifi_log is variadic; retail passes the comeback time.
                    unsafe {
                        wifi_log(
                            1,
                            4,
                            1,
                            c"Association refused temporarily, comeback time %lu (TUs) too long, max allowed 5000 (TUs)"
                                .as_ptr()
                                .cast(),
                            delay,
                        )
                    };
                } else {
                    // SAFETY: node +948 counts association comebacks.
                    let retries = unsafe { load8(node, NODE_COMEBACK_RETRIES) }.wrapping_add(1);
                    // SAFETY: as above.
                    unsafe { store8(node, NODE_COMEBACK_RETRIES, retries) };
                    if retries <= 1 {
                        let first = owner.wrapping_add(VAP_MLME_TIMER);
                        let comeback = owner.wrapping_add(VAP_COMEBACK_TIMER);
                        // SAFETY: wifi_log is variadic; retail passes the time and time + 100.
                        unsafe {
                            wifi_log(
                                1,
                                4,
                                3,
                                c"Association refused temporarily time %lu, comeback time %lu (TUs)".as_ptr().cast(),
                                delay,
                                delay.wrapping_add(100),
                            )
                        };
                        osi_timer(228, first);
                        osi_timer(232, first);
                        osi_timer(228, comeback);
                        osi_timer(232, comeback);
                        // SAFETY: OSI +236 is _timer_setfn(timer, fn, arg) and +240 _timer_arm_us(timer,
                        // us, repeat); retail re-reads the comeback time before arming.
                        unsafe {
                            let setfn: unsafe extern "C" fn(*mut u8, unsafe extern "C" fn(), *mut c_void) =
                                core::mem::transmute(osi_word(OSI_TIMER_SETFN));
                            setfn(comeback, assoc_comeback_external, ptr::null_mut());
                            let delay = load32(timeout, 3);
                            let arm: unsafe extern "C" fn(*mut u8, u32, u32) =
                                core::mem::transmute(osi_word(OSI_TIMER_ARM_US));
                            arm(comeback, delay.wrapping_add(100) << 10, 0);
                        }
                        return 0;
                    }
                    // SAFETY: wifi_log takes a NUL-terminated format without arguments here.
                    unsafe { wifi_log(1, 4, 1, c"Association refused too many times, max allowed 1".as_ptr().cast()) };
                }
                new_state(STATE_INIT, (REASON_COMEBACK_TIME_TOO_LONG << 8) | SUBTYPE_ASSOC_RESP);
                return 0;
            }
        }
    }
    if status == ASSOC_STATUS_BASIC_RATE_MISMATCH {
        // SAFETY: wifi_log is variadic; retail passes the status 18.
        unsafe {
            wifi_log(
                1,
                4,
                1,
                c"Set status to INIT, status:%d(Refused basic rates mismatch). maybe AP accept 11ax-only clients..."
                    .as_ptr()
                    .cast(),
                18u32,
            )
        };
    } else {
        // SAFETY: wifi_log takes a NUL-terminated format without arguments here.
        unsafe { wifi_log(1, 4, 1, c"Set status to INIT".as_ptr().cast()) };
    }
    new_state(STATE_INIT, (u32::from(status) << 8) | SUBTYPE_ASSOC_RESP);
    -1
}

/// A vendor element of an association response.
fn assoc_vendor(found: &mut AssocElements, node: *mut u8, owner: *const u8, peer: *const u8, element: *const u8, rssi: i32) {
    // SAFETY: the element's header is inside the frame (the caller's loop checked it).
    let length = unsafe { load8(element, 1) };
    if length >= 4 && vendor_word(element) == VENDOR_WME {
        found.wme = Some(element);
        return;
    }
    // SAFETY: g_ic +680 is the LoRa vendor-IE switch.
    if unsafe { load32((&raw const g_ic).cast::<u8>(), IC_VND_LORA_IE) } != 0 && length >= 4 && vendor_word(element) == VENDOR_ESP_LR {
        // SAFETY: setup_lr_rates and is_lr_only take the node; the rates follow the element's 5-byte header.
        unsafe {
            ieee80211_setup_lr_rates(node, element.wrapping_add(7), 0);
            if is_lr_only_external(node) != 0 {
                ieee80211_setup_phy_mode(node, 0);
            }
        }
        return;
    }
    // SAFETY: VAP +324 is its HT flag word.
    if unsafe { load32(owner, VAP_FLAGS_HT) } & FHT_VENDOR_HT != 0 {
        if length >= 4 {
            let kind = vendor_word(element);
            if (kind == VENDOR_HT_CAP && found.ht_cap.is_none()) || (kind == VENDOR_HT_INFO && found.ht_info.is_none()) {
                found.ht_cap = Some(element);
            }
        }
        return;
    }
    // SAFETY: the mesh table's +8 slot matches a vendor element against the peer address.
    if mesh_enabled() && unsafe {
        let matches: unsafe extern "C" fn(*const u8, *const u8) -> i32 = core::mem::transmute(mesh_function(8));
        matches(element, peer)
    } == 0
    {
        // SAFETY: the mesh table's +76, +80 and +104 slots test an element's kind.
        let test = |slot: usize| unsafe {
            let test: unsafe extern "C" fn(*const u8) -> i32 = core::mem::transmute(mesh_function(slot));
            test(element) != 0
        };
        if test(76) {
            found.mesh_first = Some(element);
        } else if test(80) {
            found.mesh_second = Some(element);
        } else if test(104) {
            found.mesh_extra = Some(element);
        }
        return;
    }
    // SAFETY: as above; retail reads the length again here.
    let length = unsafe { load8(element, 1) };
    if length >= 4 {
        let kind = vendor_word(element);
        if kind == VENDOR_ESP_MFR {
            // SAFETY: g_ic +156 is the user manufacturer-IE receive callback or null.
            let callback = unsafe { load32((&raw const g_ic).cast::<u8>(), IC_USER_IE_MFR_RECV_CB) } as usize;
            if callback != 0 {
                // SAFETY: the callback takes (4, peer, OUI, payload, payload length, rssi).
                unsafe {
                    let callback: unsafe extern "C" fn(u32, *const u8, *const u8, *const u8, u32, i32) =
                        core::mem::transmute(callback);
                    callback(4, peer, element.wrapping_add(7), element.wrapping_add(10), u32::from(length.wrapping_sub(8)), rssi);
                }
            }
        } else if kind & 0x00ff_ffff != VENDOR_ESP_OUI {
            // SAFETY: g_ic +200 is the vendor-IE callback or null, +204 its context.
            let callback = unsafe { load32((&raw const g_ic).cast::<u8>(), IC_VND_IE_CB) } as usize;
            if callback != 0 {
                // SAFETY: the callback takes (context, 4, peer, element, rssi).
                unsafe {
                    let context = load32((&raw const g_ic).cast::<u8>(), IC_VND_IE_CB_CTX) as usize as *mut c_void;
                    let callback: unsafe extern "C" fn(*mut c_void, u32, *const u8, *const u8, i32) =
                        core::mem::transmute(callback);
                    callback(context, 4, peer, element, rssi);
                }
            }
        }
    }
}

/// Walk the response's elements; `None` when one is truncated (retail returns -1).
fn assoc_elements(node: *mut u8, owner: *const u8, peer: *const u8, mut element: *const u8, end: *const u8, rssi: i32) -> Option<AssocElements> {
    let mut found = AssocElements::default();
    loop {
        let remaining = (end as usize).wrapping_sub(element as usize) as i32;
        if remaining <= 1 {
            break;
        }
        // SAFETY: two bytes of the element are inside the frame (remaining > 1).
        let (id, length) = unsafe { (load8(element, 0), load8(element, 1)) };
        if (u32::from(length).wrapping_add(1) as i32) >= remaining {
            return None;
        }
        match id {
            EID_RATES => found.rates = Some(element),
            EID_HTCAP => found.ht_cap = Some(element),
            EID_RSN => found.rsn = Some(element),
            EID_XRATES => found.extended_rates = Some(element),
            EID_HTINFO => found.ht_info = Some(element),
            EID_OBSS_SCAN => found.obss = Some(element),
            EID_BSS_MAX_IDLE => found.max_idle = Some(element),
            EID_EXTCAP => found.extended_cap = Some(element),
            EID_EXTENSION => {
                if length == 0 {
                    // SAFETY: wifi_log is variadic; retail passes the length.
                    unsafe { wifi_log(1, 4, 2, c"eid = 255, invalid length:%d".as_ptr().cast(), u32::from(length)) };
                // SAFETY: a nonzero length puts the extension ID inside the frame.
                } else if unsafe { load8(element, 2) } == EXT_OWE_DH {
                    found.extension = Some(element);
                    found.extension_length = u32::from(length);
                }
            }
            EID_VENDOR => assoc_vendor(&mut found, node, owner, peer, element, rssi),
            _ => {}
        }
        // SAFETY: as above; retail reads the length again to step.
        let step = usize::from(unsafe { load8(element, 1) }).wrapping_add(2);
        element = element.wrapping_add(step);
    }
    Some(found)
}

fn ic_flags_update(set: bool) {
    // SAFETY: g_ic +28 is its flag word.
    unsafe {
        let base = (&raw mut g_ic).cast::<u8>();
        let flags = load32(base, IC_FLAGS);
        store32(base, IC_FLAGS, if set { flags | IC_FLAG_USEPROT } else { flags & !IC_FLAG_USEPROT });
    }
}

#[cfg(port_name = "sta_recv_assoc")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn sta_recv_assoc(node: *mut u8, frame: *const u8, end: *const u8, argument: u32, rssi: i32) -> i32 {
    trace_entry!(sta_recv_assoc);
    // SAFETY: a node's VAP pointer is its first word.
    let owner = if node.is_null() { ptr::null_mut() } else { (unsafe { load32(node, 0) }) as usize as *mut u8 };
    if owner.is_null() {
        // SAFETY: wifi_log is variadic; retail logs its source file and line, then hangs.
        unsafe { wifi_log(1, 2048, 1, c"%s %d\n".as_ptr().cast(), c"ieee80211_sta.c".as_ptr(), 2911u32) };
        #[allow(clippy::empty_loop)]
        loop {}
    }
    let body = frame.wrapping_add(FRAME_HEADER as usize);
    // SAFETY: the response body's capability, status and association ID follow the header.
    let (capability, status, assoc_id) = unsafe { (load16(body, 0), load16(body, 2), load16(body, 4)) };
    let elements = body.wrapping_add(6);
    if status != 0 {
        return assoc_refused(node, owner, elements, end, status);
    }
    let peer = frame.wrapping_add(FRAME_ADDR2);
    let Some(found) = assoc_elements(node, owner, peer, elements, end, rssi) else {
        return -1;
    };
    let rates = or_null(found.rates);
    let extended_rates = or_null(found.extended_rates);
    // SAFETY: found elements have their length byte inside the frame.
    let rates_too_long = rates.is_null()
        || unsafe { load8(rates, 1) } > 15
        || (!extended_rates.is_null()
            && u32::from(unsafe { load8(rates, 1) }).wrapping_add(u32::from(unsafe { load8(extended_rates, 1) })) > 15);
    if rates_too_long {
        return -1;
    }
    // SAFETY: the node, its rate elements and the retail flag word 47, as retail passes them.
    unsafe { ieee80211_setup_rates(node, rates, extended_rates, 47) };
    // SAFETY: node +42 capability, +38 association ID; VAP +172 the association clock word, set
    // once from the MMIO counter at 0x60035000.
    unsafe {
        store16(node, NODE_CAPINFO, capability);
        store16(node, NODE_ASSOCID, assoc_id);
        if load32(owner, VAP_ASSOC_CLOCK) == 0 {
            store32(owner, VAP_ASSOC_CLOCK, ptr::read_volatile(ASSOC_CLOCK_REGISTER as *const u32));
        }
    }
    // SAFETY: VAP +0xa4 flags; node +12 flags; parse_wmeparams and wme_updateparams take the node
    // (and its WME parameter block at +135).
    unsafe {
        let wme = or_null(found.wme);
        if load32(owner, VAP_FLAGS) & VAP_FLAG_WME != 0 && !wme.is_null() && ieee80211_parse_wmeparams(node, wme) >= 0 {
            store32(node, NODE_FLAGS, load32(node, NODE_FLAGS) | NODE_FLAG_QOS);
            ieee80211_wme_updateparams(node.cast(), node.wrapping_add(NODE_WME_PARAM_COUNT));
        } else {
            store32(node, NODE_FLAGS, load32(node, NODE_FLAGS) & !NODE_FLAG_QOS);
        }
    }
    if let (Some(ht_cap), Some(ht_info)) = (found.ht_cap, found.ht_info) {
        // SAFETY: VAP +324 HT flags; the HT setup functions take the node and its HT elements.
        unsafe {
            if load32(owner, VAP_FLAGS_HT) & FHT_HT != 0 {
                ieee80211_ht_node_init(node);
                ieee80211_ht_updateparams(node, ht_cap, ht_info);
                ieee80211_setup_htrates(node, ht_cap, 48);
                ieee80211_setup_basic_htrates(node, ht_info);
            }
        }
    }
    if let Some(max_idle) = found.max_idle {
        // SAFETY: the BSS max idle setter takes the node and the element.
        unsafe {
            if sta_is_bss_max_idle_enabled() != 0 {
                set_bss_max_idle_period_external(node, max_idle);
            }
        }
    }
    if mesh_enabled() {
        // SAFETY: the mesh table's +4, +20 and +24 slots apply the mesh elements for the peer.
        unsafe {
            let apply: unsafe extern "C" fn(u32, *const u8, *const u8, i32) = core::mem::transmute(mesh_function(4));
            apply(argument, peer, or_null(found.mesh_first), rssi);
            let apply: unsafe extern "C" fn(*const u8, *const u8) = core::mem::transmute(mesh_function(20));
            apply(peer, or_null(found.mesh_second));
            let apply: unsafe extern "C" fn(u32, *const u8, *const u8, u32) = core::mem::transmute(mesh_function(24));
            apply(argument, peer, or_null(found.mesh_extra), 0);
        }
    }
    // SAFETY: g_ic +572 bit 0 enables 20/40 coexistence; node +744 records the AP's support.
    if unsafe { load32((&raw const g_ic).cast::<u8>(), IC_HT2040_FLAGS) } & 1 != 0 {
        unsafe { store32(node, NODE_HT2040_COEX, 0) };
        let extended_cap = or_null(found.extended_cap);
        // SAFETY: reads the element's first capability byte (+2), matching the graded retail body.
        if !extended_cap.is_null() && unsafe { load8(extended_cap, 2) } & 1 != 0 {
            // SAFETY: as above; wifi_log takes a NUL-terminated format without arguments here.
            unsafe {
                store32(node, NODE_HT2040_COEX, 1);
                wifi_log(1, 4, 4, c"ap support 2040 coexit".as_ptr().cast());
            }
        }
        // SAFETY: the OBSS parser takes the node and the element (or null).
        unsafe { parse_obss_scan_param_external(node, or_null(found.obss)) };
    }
    // SAFETY: set_shortslottime takes g_ic and the short-slot capability bit.
    unsafe { ieee80211_set_shortslottime((&raw mut g_ic).cast::<u8>(), i32::from(load16(node, NODE_CAPINFO) & CAPINFO_SHORTSLOT)) };
    // SAFETY: node +50 PHY mode, +44 ERP information.
    let protection = unsafe { load8(node, NODE_PHY_MODE).wrapping_sub(2) <= 1 && load16(node, NODE_ERP_INFO) & 2 != 0 };
    ic_flags_update(protection);
    // SAFETY: g_ic +0 is the connection manager, whose +4064 is the current BSS node; node +32 its
    // local TSF and +24 its BSS TSF (two words).
    unsafe {
        let device = load32((&raw const g_ic).cast::<u8>(), IC_CNX_MGR) as usize as *mut u8;
        let tsf0 = load32(node, NODE_LOCAL_TSF);
        let tsf1 = load32(node, NODE_BSS_TSF);
        let tsf2 = load32(node, NODE_BSS_TSF.wrapping_add(4));
        store32(device, CNX_CURRENT_BSS, node as usize as u32);
        ic_update_sta_tsf(tsf0, tsf1, tsf2);
    }
    // SAFETY: g_ic +509 is the station's authentication mode byte.
    if unsafe { load8((&raw const g_ic).cast::<u8>(), IC_AUTHMODE) } == AUTH_WPA3_OWE {
        let rsn = or_null(found.rsn);
        // SAFETY: wpa_funcs +96 is owe_process_assoc_resp (rsn, rsn length, DH element, its length);
        // called as the graded retail body does.
        let result = unsafe {
            let table = load32((&raw const g_ic).cast::<u8>(), IC_WPA_CB) as usize as *const u8;
            let check: unsafe extern "C" fn(*const u8, u32, *const u8, u32) -> i32 =
                core::mem::transmute(load32(table, WPA_OWE_PROCESS_ASSOC_RESP) as usize);
            let rsn_length = if rsn.is_null() { 0 } else { u32::from(load8(rsn, 1)) };
            check(rsn, rsn_length, or_null(found.extension), found.extension_length)
        };
        if result == -1 {
            // SAFETY: wifi_log takes a NUL-terminated format without arguments here.
            unsafe { wifi_log(1, 4, 1, c"Processing association response failed".as_ptr().cast()) };
            return -1;
        }
        if result == 1 {
            new_state(STATE_INIT, STATUS_INVALID_PMKID << 8);
            return -1;
        }
    }
    // SAFETY: wifi_log is variadic; retail passes the policy 6; set_rx_policy takes it.
    unsafe {
        wifi_log(1, 12, 4, c"filter: set rx policy=%d".as_ptr().cast(), 6u32);
        wifi_set_rx_policy(6);
    }
    new_state(STATE_RUN, argument);
    // SAFETY: node +948 counts association comebacks.
    unsafe { store8(node, NODE_COMEBACK_RETRIES, 0) };
    0
}
