// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! Persistent net80211 configuration table, loader, and validators.

use core::{ffi::c_void, mem, ptr};

unsafe extern "C" {
    static mut g_wifi_nvs: *mut u8;
    static mut g_wifi_nvs_cfg: *mut u8;
    static mut g_osi_funcs_p: *mut u8;
    static g_wifi_menuconfig: u8;
    static mut g_ic: [u8; crate::G_IC_BYTES];
    static mut s_wifi_nvs: [u8; 1484];
    static mut net80211_funcs: *mut u8;

    fn memcpy(destination: *mut c_void, source: *const c_void, count: usize) -> *mut c_void;
    fn memset(destination: *mut c_void, value: i32, count: usize) -> *mut c_void;
    fn memcmp(first: *const c_void, second: *const c_void, count: usize) -> i32;
    fn wifi_log(first: u32, module: u32, level: u32, format: *const u8, ...);
    #[link_name = "wifi_nvs_cfg_item_init"]
    fn cfg_item_init_external(
        name: *const u8,
        index: u8,
        kind: u8,
        length: u16,
        minimum: i32,
        maximum: u16,
        default_value: u32,
        destination: *mut c_void,
    ) -> i32;
    #[link_name = "wifi_nvs_load"]
    fn nvs_load_external(reset: i32) -> i32;
    fn wifi_set_default_ssid();
    fn ieee80211_regdomain_check_ap_channel(channel: u8) -> i32;
    fn ieee80211_regdomain_ap_min_chan(band: u32) -> u8;
    fn wifi_nvs_set(index: u32, value: *mut c_void, to_flash: u32) -> i32;
    #[link_name = "wifi_nvs_validate_sta_sae_identifier"]
    fn validate_sta_sae_identifier_external() -> i32;
    #[link_name = "wifi_nvs_validate_sta_password"]
    fn validate_sta_password_external() -> i32;
    fn wifi_nvs_validate_sta_listen_interval() -> i32;
    #[link_name = "wifi_nvs_validate_country"]
    fn validate_country_external() -> i32;
    #[link_name = "wifi_nvs_validate_ap_ssid"]
    fn validate_ap_ssid_external() -> i32;
    #[link_name = "wifi_nvs_validate_ap_password"]
    fn validate_ap_password_external() -> i32;
    #[link_name = "wifi_nvs_validate_ap_chan"]
    fn validate_ap_chan_external() -> i32;
    fn wifi_nvs_validate_ap_num() -> i32;
    fn ieee80211_adjust_2nd_chan() -> i32;
    fn wifi_nvs_validate_lr_info() -> i32;
    fn wifi_nvs_commit() -> i32;
}

#[inline(always)]
unsafe fn load32(base: *const u8, offset: usize) -> u32 {
    unsafe { ptr::read_unaligned(base.add(offset).cast::<u32>()) }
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
unsafe fn nvs() -> *mut u8 {
    unsafe { ptr::read(&raw const g_wifi_nvs) }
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

#[derive(Clone, Copy)]
struct ConfigItem {
    key: [u8; 32],
    index: u8,
    kind: u8,
    length: u16,
    minimum: i32,
    maximum: u16,
    initial: u32,
    offset: u16,
}

const fn key(source: &[u8]) -> [u8; 32] {
    let mut result = [0u8; 32];
    let mut index = 0;
    while index < source.len() && index < 31 {
        result[index] = source[index];
        index += 1;
    }
    result
}

macro_rules! item {
    ($name:literal, $index:expr, $kind:expr, $length:expr, $minimum:expr, $maximum:expr, $initial:expr, $offset:expr) => {
        ConfigItem {
            key: key($name),
            index: $index,
            kind: $kind,
            length: $length,
            minimum: $minimum,
            maximum: $maximum,
            initial: $initial,
            offset: $offset,
        }
    };
}

static CONFIG_ITEMS: [ConfigItem; 90] = [
    item!(b"sta.ssid", 1, 7, 36, 0, 0, 0, 4),
    item!(b"sta.authmode", 2, 0, 1, 0, 17, 0, 46),
    item!(b"sta.pswd", 3, 6, 65, 0, 0, 0, 47),
    item!(b"sta.pmk", 4, 7, 32, 0, 0, 0, 112),
    item!(b"sta.chan", 5, 0, 1, 0, 14, 0, 144),
    item!(b"auto.conn", 6, 0, 1, 0, 1, 1, 145),
    item!(b"bssid.set", 7, 0, 1, 0, 1, 0, 146),
    item!(b"sta.bssid", 8, 7, 6, 0, 0, 0, 147),
    item!(b"sta.lis_intval", 9, 2, 2, 1, 65535, 3, 154),
    item!(b"sta.phym", 10, 0, 1, 1, 4, 3, 156),
    item!(b"sta.phybw", 11, 0, 1, 1, 2, 2, 157),
    item!(b"sta.apsw", 12, 7, 2, 0, 0, 0, 158),
    item!(b"sta.apinfo", 13, 7, 700, 0, 0, 0, 160),
    item!(b"sta.scan_method", 14, 0, 1, 0, 1, 0, 860),
    item!(b"sta.sort_method", 15, 0, 1, 0, 1, 0, 861),
    item!(b"sta.minrssi", 16, 1, 1, -127, 0, (-127i32) as u32, 862),
    item!(b"sta.minauth", 17, 0, 1, 0, 17, 0, 863),
    item!(b"sta.pmf_e", 18, 0, 1, 0, 1, 1, 864),
    item!(b"sta.pmf_r", 19, 0, 1, 0, 1, 0, 865),
    item!(b"sta.btm_e", 20, 0, 1, 0, 1, 0, 867),
    item!(b"sta.rrm_e", 21, 0, 1, 0, 1, 0, 866),
    item!(b"sta.mbo_e", 22, 0, 1, 0, 1, 0, 868),
    item!(b"sta.phym5g", 63, 0, 1, 3, 7, 7, 1182),
    item!(b"sta.phybw5g", 65, 0, 1, 1, 2, 1, 1183),
    item!(b"sta.lowrate", 71, 0, 1, 0, 1, 0, 1185),
    item!(b"ap.ssid", 23, 7, 36, 0, 0, 0, 872),
    item!(b"ap.passwd", 24, 6, 65, 0, 0, 0, 914),
    item!(b"ap.pmk", 25, 7, 32, 0, 0, 0, 979),
    item!(b"ap.chan", 26, 0, 1, 1, 14, 1, 1011),
    item!(b"ap.authmode", 27, 0, 1, 0, 17, 0, 1012),
    item!(b"ap.hidden", 28, 0, 1, 0, 1, 0, 1013),
    item!(b"ap.max.conn", 29, 0, 1, 1, 15, 10, 1014),
    item!(b"bcn.interval", 30, 2, 2, 10, 65535, 100, 1016),
    item!(b"ap.phym", 31, 0, 1, 1, 4, 3, 1018),
    item!(b"ap.phybw", 32, 0, 1, 1, 2, 2, 1019),
    item!(b"ap.sndchan", 33, 0, 1, 1, 2, 1, 1020),
    item!(b"ap.pmf_e", 34, 0, 1, 0, 1, 1, 1021),
    item!(b"ap.pmf_r", 35, 0, 1, 0, 1, 0, 1022),
    item!(b"ap.p_cipher", 36, 0, 1, 0, 11, 0, 1023),
    item!(b"ap.phym5g", 64, 0, 1, 3, 7, 3, 1333),
    item!(b"ap.phybw5g", 66, 0, 1, 1, 2, 2, 1334),
    item!(b"ap.chan5g", 68, 0, 1, 36, 177, 36, 1336),
    item!(b"ap.sndchan5g", 67, 0, 1, 1, 2, 1, 1335),
    item!(b"ap.chanisset", 69, 0, 1, 0, 1, 0, 1332),
    item!(b"ap.chan5gisset", 70, 0, 1, 0, 1, 0, 1337),
    item!(b"ap.csa_count", 74, 0, 1, 1, 30, 3, 1338),
    item!(b"ap.dtim_period", 75, 0, 1, 1, 10, 1, 1339),
    item!(b"ap.trans_d", 76, 0, 1, 0, 1, 0, 1340),
    item!(b"ap.bssmaxidle", 78, 2, 1, 1, 10000, 0, 1342),
    item!(b"ap.pro_keep_a", 79, 0, 1, 1, 1, 0, 1344),
    item!(b"ap.lowrate", 72, 0, 1, 0, 1, 0, 1341),
    item!(b"lorate", 37, 0, 1, 0, 1, 0, 1),
    item!(b"country", 38, 7, 12, 0, 0, 0, 1028),
    item!(b"band_mode", 62, 0, 1, 1, 1, 1, 1480),
    item!(b"sta.rssi_5g_adj", 73, 0, 1, 0, 255, 10, 1184),
    item!(b"ap.ftm_r", 39, 0, 1, 0, 1, 0, 1024),
    item!(b"sta.ft", 40, 0, 1, 0, 1, 0, 1044),
    item!(b"sta.owe", 41, 0, 1, 0, 1, 0, 1045),
    item!(b"sta.trans_d", 42, 0, 1, 0, 1, 0, 1046),
    item!(b"sta.sae_h2e", 43, 0, 1, 0, 4, 2, 1047),
    item!(b"sta.sae_pk_mode", 44, 0, 1, 0, 2, 0, 1048),
    item!(b"sta.bss_retry", 45, 0, 1, 0, 255, 0, 1140),
    item!(b"sta.owe_data", 46, 7, 88, 0, 0, 0, 1052),
    item!(b"sta.he_dcm", 47, 0, 1, 0, 1, 0, 1141),
    item!(b"sta.he_dcm_c_tx", 48, 0, 1, 0, 3, 3, 1142),
    item!(b"sta.he_dcm_c_rx", 49, 0, 1, 0, 3, 3, 1143),
    item!(b"sta.he_mcs9_d", 50, 0, 1, 0, 1, 0, 1144),
    item!(b"sta.he_su_b_d", 51, 0, 1, 0, 1, 0, 1145),
    item!(b"sta.he_su_b_f_d", 52, 0, 1, 0, 1, 0, 1146),
    item!(b"sta.he_mu_b_f_d", 53, 0, 1, 0, 1, 0, 1147),
    item!(b"sta.he_cqi_f_d", 54, 0, 1, 0, 1, 0, 1148),
    item!(b"ap.sae_h2e", 56, 0, 1, 0, 4, 2, 1196),
    item!(b"sta.sae_h2e_id", 55, 7, 32, 0, 0, 0, 1149),
    item!(b"ap.pmk_info", 57, 7, 132, 0, 0, 0, 1200),
    item!(b"nan.phym", 58, 0, 1, 1, 4, 3, 1352),
    item!(b"nan.own_nik", 59, 7, 16, 0, 0, 0, 1353),
    item!(b"nan.peer_creds", 60, 7, 108, 0, 0, 0, 1369),
    item!(b"sta.pwr_reset", 61, 0, 1, 0, 1, 0, 1181),
    item!(b"ap.sae_ext", 77, 0, 1, 0, 1, 0, 1025),
    item!(b"sta.vht_su_b_d", 81, 0, 1, 0, 1, 0, 1186),
    item!(b"sta.vht_mu_b_d", 82, 0, 1, 0, 1, 0, 1187),
    item!(b"sta.vht_mcs8_e", 83, 0, 1, 0, 1, 0, 1188),
    item!(b"ap.gtk_rekey", 80, 2, 2, 0, 65535, 0, 1026),
    item!(b"sta.ina_time", 85, 2, 2, 0, 65535, 6, 1190),
    item!(b"ap.ina_time", 86, 2, 2, 0, 65535, 300, 1346),
    item!(b"ap.wpa3_com", 88, 0, 1, 0, 1, 0, 1348),
    item!(b"sta.wpa3_com_d", 87, 0, 1, 0, 1, 0, 1192),
    item!(b"ap.owe_enabled", 84, 0, 1, 0, 1, 0, 1349),
    item!(b"sta.maxbw2g", 89, 0, 1, 0, 1, 0, 1193),
    item!(b"sta.maxbw5g", 90, 0, 1, 0, 1, 0, 1194),
];

static OPMODE_KEY: [u8; 32] = key(b"opmode");

#[cfg(port_name = "wifi_nvs_cfg_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_cfg_init() -> i32 {
    trace_entry!(wifi_nvs_cfg_init);
    if !unsafe { ptr::read(&raw const g_wifi_nvs_cfg) }.is_null() {
        unsafe { wifi_log(1, 1, 2, c"wifi nvs cfg already init".as_ptr().cast()) };
        return 0;
    }
    let zalloc: unsafe extern "C" fn(usize) -> *mut u8 = unsafe { osi_fn(372) };
    let table = unsafe { zalloc(91 * 52) };
    unsafe { ptr::write(&raw mut g_wifi_nvs_cfg, table) };
    if table.is_null() {
        unsafe { wifi_log(1, 1, 1, c"wifi nvs cfg alloc out of memory".as_ptr().cast()) };
        return 257;
    }
    let storage = (&raw mut s_wifi_nvs).cast::<u8>();
    unsafe { memset(storage.cast(), 0, 1484) };
    let mut result =
        unsafe { cfg_item_init_external(OPMODE_KEY.as_ptr(), 0, 0, 1, 0, 4, 2, storage.cast()) };
    if result != 0 {
        return result;
    }
    let functions = unsafe { ptr::read(&raw const net80211_funcs) };
    if unsafe { load32(functions, 132) } == 0 {
        result = unsafe {
            cfg_item_init_external(OPMODE_KEY.as_ptr(), 0, 0, 1, 0, 4, 1, storage.cast())
        };
        if result != 0 {
            return result;
        }
    }
    for config in &CONFIG_ITEMS {
        result = unsafe {
            cfg_item_init_external(
                config.key.as_ptr(),
                config.index,
                config.kind,
                config.length,
                config.minimum,
                config.maximum,
                config.initial,
                storage.add(usize::from(config.offset)).cast(),
            )
        };
        if result != 0 {
            return result;
        }
    }
    0
}

#[cfg(port_name = "wifi_nvs_load")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_load(reset: i32) -> i32 {
    trace_entry!(wifi_nvs_load);
    let malloc: unsafe extern "C" fn(usize) -> *mut u8 = unsafe { osi_fn(344) };
    let free: unsafe extern "C" fn(*mut c_void) = unsafe { osi_fn(176) };
    let scratch = unsafe { malloc(1024) };
    if scratch.is_null() {
        unsafe { wifi_log(1, 0x101, 2, c"wifi_nvs_load: no mem".as_ptr().cast()) };
        return 0x101;
    }
    unsafe { memset(scratch.cast(), 0xff, 1024) };

    let table = unsafe { ptr::read(&raw const g_wifi_nvs_cfg) };
    let storage = unsafe { nvs() };
    let enabled = unsafe { load32(&raw const g_wifi_menuconfig, 36) } != 0;
    let handle = unsafe { load32(storage, 1040) };

    let get_i8: unsafe extern "C" fn(u32, *const u8, *mut i8) -> i32 = unsafe { osi_fn(272) };
    let get_u8: unsafe extern "C" fn(u32, *const u8, *mut u8) -> i32 = unsafe { osi_fn(280) };
    let get_u16: unsafe extern "C" fn(u32, *const u8, *mut u16) -> i32 = unsafe { osi_fn(288) };
    let set_i8: unsafe extern "C" fn(u32, *const u8, i8) -> i32 = unsafe { osi_fn(268) };
    let set_u8: unsafe extern "C" fn(u32, *const u8, u8) -> i32 = unsafe { osi_fn(276) };
    let set_u16: unsafe extern "C" fn(u32, *const u8, u16) -> i32 = unsafe { osi_fn(284) };
    let set_blob: unsafe extern "C" fn(u32, *const u8, *mut c_void, usize) -> i32 =
        unsafe { osi_fn(304) };
    let get_blob: unsafe extern "C" fn(u32, *const u8, *mut c_void, *mut usize) -> i32 =
        unsafe { osi_fn(308) };

    let mut index = 0u32;
    while index < 91 {
        let item = unsafe { table.add((index as usize).wrapping_mul(52)) };
        if u32::from(unsafe { ptr::read(item.add(0x20)) }) != index {
            unsafe {
                wifi_log(
                    1,
                    0x102,
                    2,
                    c"wifi_nvs_load: index mismatch, i=%d index=%d\n"
                        .as_ptr()
                        .cast(),
                    index as i32,
                    i32::from(ptr::read(item.add(0x20))),
                )
            };
            unsafe { free(scratch.cast()) };
            return -1;
        }
        let kind = unsafe { ptr::read(item.add(0x21)) };
        let destination = unsafe { load32(item, 0x30) as usize as *mut u8 };
        let default_value = unsafe { load32(item, 0x2c) };
        if kind <= 2 {
            let mut loaded = false;
            if enabled && reset == 0 {
                let mut value = 0i32;
                let result = if kind == 0 {
                    let mut byte = 0u8;
                    let result = unsafe { get_u8(handle, item, &raw mut byte) };
                    value = i32::from(byte);
                    result
                } else if kind == 1 {
                    let mut byte = 0i8;
                    let result = unsafe { get_i8(handle, item, &raw mut byte) };
                    value = i32::from(byte);
                    result
                } else {
                    let mut word = 0u16;
                    let result = unsafe { get_u16(handle, item, &raw mut word) };
                    value = i32::from(word);
                    result
                };
                if result == 0 {
                    if kind == 2 {
                        unsafe { ptr::write_unaligned(destination.cast::<u16>(), value as u16) };
                    } else {
                        unsafe { ptr::write(destination, value as u8) };
                    }
                    let minimum = unsafe { load32(item, 0x24) as i32 };
                    let maximum =
                        i32::from(unsafe { ptr::read_unaligned(item.add(0x28).cast::<u16>()) });
                    loaded = value >= minimum && value <= maximum;
                }
            } else if enabled {
                let result = if kind == 0 {
                    unsafe { set_u8(handle, item, default_value as u8) }
                } else if kind == 1 {
                    unsafe { set_i8(handle, item, default_value as i8) }
                } else {
                    unsafe { set_u16(handle, item, default_value as u16) }
                };
                if result != 0 {
                    unsafe { free(scratch.cast()) };
                    return -1;
                }
            }
            if !loaded {
                if kind == 2 {
                    unsafe {
                        ptr::write_unaligned(destination.cast::<u16>(), default_value as u16)
                    };
                } else {
                    unsafe { ptr::write(destination, default_value as u8) };
                }
            }
        } else if kind == 6 || kind == 7 {
            let configured =
                usize::from(unsafe { ptr::read_unaligned(item.add(0x22).cast::<u16>()) });
            let mut length = configured;
            let mut loaded = false;
            if enabled {
                if reset != 0 {
                    if unsafe { set_blob(handle, item, scratch.cast(), length) } != 0 {
                        unsafe { free(scratch.cast()) };
                        return -1;
                    }
                } else if unsafe { get_blob(handle, item, destination.cast(), &raw mut length) }
                    == 0
                {
                    loaded = true;
                }
            }
            if !loaded {
                unsafe { memcpy(destination.cast(), scratch.cast(), configured) };
            }
        }
        index = index.wrapping_add(1);
    }

    unsafe {
        let _ = validate_sta_sae_identifier_external();
        let _ = validate_sta_password_external();
        let _ = wifi_nvs_validate_sta_listen_interval();
        let _ = validate_country_external();
        let _ = validate_ap_ssid_external();
        let _ = validate_ap_password_external();
        let _ = validate_ap_chan_external();
        let _ = wifi_nvs_validate_ap_num();
    }

    let sta_auth = unsafe { ptr::read(storage.add(863)) };
    if sta_auth == 11 || sta_auth == 12 {
        unsafe { ptr::write(storage.add(863), 6) };
    }
    let mut ap_auth = unsafe { ptr::read(storage.add(1012)) };
    if ap_auth == 11 || ap_auth == 12 {
        ap_auth = 6;
        unsafe { ptr::write(storage.add(1012), 6) };
    }
    if ap_auth <= 1 {
        unsafe { ptr::write(storage.add(1023), 0) };
    } else {
        let cipher = unsafe { ptr::read(storage.add(1023)) };
        if !(3..=5).contains(&cipher) && cipher != 8 && cipher != 9 {
            unsafe { ptr::write(storage.add(1023), 5) };
        }
    }
    unsafe {
        let _ = ieee80211_adjust_2nd_chan();
        let _ = wifi_nvs_validate_lr_info();
        if enabled {
            let _ = wifi_nvs_commit();
        }
        free(scratch.cast());
    }
    0
}

#[cfg(port_name = "wifi_nvs_cfg_item_init")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_cfg_item_init(
    name: *const u8,
    index: u8,
    kind: u8,
    length: u16,
    minimum: i32,
    maximum: u16,
    default_value: u32,
    destination: *mut c_void,
) -> i32 {
    trace_entry!(wifi_nvs_cfg_item_init);
    if index > 90 {
        unsafe {
            wifi_log(
                1,
                1,
                1,
                c"invalid wifi nvs key index %d".as_ptr().cast(),
                u32::from(index),
            )
        };
        return 258;
    }
    if i32::from(maximum) < minimum {
        unsafe {
            wifi_log(
                1,
                1,
                1,
                c"nvs invalid min %d max %d".as_ptr().cast(),
                minimum,
                i32::from(maximum),
            )
        };
        return 258;
    }
    let table = unsafe { ptr::read(&raw const g_wifi_nvs_cfg) };
    let item = unsafe { table.add(usize::from(index) * 52) };
    unsafe {
        memcpy(item.cast(), name.cast(), 32);
        ptr::write(item.add(0x20), index);
        ptr::write(item.add(0x21), kind);
        store16(item, 0x22, length);
        store32(item, 0x24, minimum as u32);
        store16(item, 0x28, maximum);
        store32(item, 0x2c, default_value);
        store32(item, 0x30, destination as usize as u32);
    }
    0
}

#[cfg(port_name = "wifi_nvs_restore")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_restore() -> i32 {
    trace_entry!(wifi_nvs_restore);
    let _ = unsafe { nvs_load_external(1) };
    0
}

#[cfg(port_name = "wifi_nvs_validate_ap_ssid")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_validate_ap_ssid() -> i32 {
    trace_entry!(wifi_nvs_validate_ap_ssid);
    let value = unsafe { load32(nvs(), 872) };
    if value == 0 || value == u32::MAX {
        unsafe { wifi_set_default_ssid() };
    }
    0
}

unsafe fn validate_erased(offset: usize, length: usize, terminate: bool) {
    let mut erased = [0xffu8; 64];
    let data = unsafe { nvs().add(offset) };
    if unsafe { memcmp(data.cast(), erased.as_ptr().cast(), length) } == 0 {
        unsafe { memset(data.cast(), 0, length) };
        if terminate {
            unsafe { ptr::write(data.add(length), 0) };
        }
    }
    // Preserve a real stack object and external libc calls, matching the retail validators.
    core::hint::black_box(&mut erased);
}

#[cfg(port_name = "wifi_nvs_validate_ap_password")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_validate_ap_password() -> i32 {
    trace_entry!(wifi_nvs_validate_ap_password);
    unsafe { validate_erased(914, 64, false) };
    0
}

#[cfg(port_name = "wifi_nvs_validate_sta_password")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_validate_sta_password() -> i32 {
    trace_entry!(wifi_nvs_validate_sta_password);
    unsafe { validate_erased(47, 64, true) };
    0
}

#[cfg(port_name = "wifi_nvs_validate_sta_sae_identifier")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_validate_sta_sae_identifier() -> i32 {
    trace_entry!(wifi_nvs_validate_sta_sae_identifier);
    let mut erased = [0xffu8; 32];
    let data = unsafe { nvs().add(1149) };
    if unsafe { memcmp(data.cast(), erased.as_ptr().cast(), 32) } == 0 {
        unsafe { memset(data.cast(), 0, 32) };
    }
    core::hint::black_box(&mut erased);
    0
}

#[cfg(port_name = "wifi_nvs_validate_country")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_validate_country() -> i32 {
    trace_entry!(wifi_nvs_validate_country);
    let country = unsafe { nvs().add(1028) };
    let start = unsafe { ptr::read(country.add(3)) };
    let count = unsafe { ptr::read(country.add(4)) };
    let policy = unsafe { load32(country, 8) };
    if start.wrapping_sub(1) <= 13 && count.wrapping_sub(1) <= 13 && policy <= 1 {
        return 0;
    }
    unsafe {
        ptr::copy_nonoverlapping(b"01 ".as_ptr(), country, 3);
        ptr::write(country.add(3), 1);
        ptr::write(country.add(4), 11);
        ptr::write(country.add(5), 20);
        store32(country, 8, 0);
    }
    0
}

#[cfg(port_name = "wifi_nvs_validate_ap_chan")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn wifi_nvs_validate_ap_chan() -> i32 {
    trace_entry!(wifi_nvs_validate_ap_chan);
    let channel = unsafe { ptr::read(nvs().add(1011)) };
    if unsafe { ieee80211_regdomain_check_ap_channel(channel) } == 0 {
        let minimum = unsafe { ieee80211_regdomain_ap_min_chan(1) };
        let to_flash = u32::from(unsafe { ptr::read((&raw const g_ic).cast::<u8>().add(0x215)) } == 0);
        let _ = unsafe { wifi_nvs_set(26, usize::from(minimum) as *mut c_void, to_flash) };
    }
    0
}
