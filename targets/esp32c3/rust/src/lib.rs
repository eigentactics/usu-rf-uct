// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

#![no_std]
#![deny(unsafe_op_in_unsafe_fn)]

#[cfg(rust_trace)]
use core::arch::asm;
#[cfg(any(
    port_name = "cipher_map_net80211_to_public_cipher",
    port_name = "chm_get_band_from_chan",
    port_name = "wifi_ant_to_ant_type",
    port_name = "ieee80211_parse_action",
    port_name = "is_non_esp_oui",
    port_name = "is_esp_manufacturer_oui",
))]
use core::ffi::c_int;
#[cfg(port_name = "ieee80211_parse_action")]
use core::ffi::c_void;
#[cfg(any(
    port_name = "ieee80211_parse_action",
    port_name = "rsn_cipher",
    port_name = "is_non_esp_oui",
    port_name = "is_esp_manufacturer_oui",
))]
use core::ptr;

#[cfg(rust_trace)]
unsafe extern "C" {
    fn __cyg_profile_func_enter(function: *const (), caller: *const ());
}

#[cfg(rust_trace)]
#[inline(always)]
unsafe fn trace_entry(function: *const ()) {
    let caller: usize;
    unsafe {
        asm!("mv {caller}, ra", caller = out(reg) caller, options(nomem, nostack));
        __cyg_profile_func_enter(function, caller as *const ());
    }
}

macro_rules! trace_entry {
    ($function:ident) => {
        #[cfg(rust_trace)]
        unsafe {
            trace_entry($function as *const ());
        }
    };
}

#[cfg(port_name = "rsn_cipher")]
unsafe extern "C" {
    static g_wifi_menuconfig: u8;
}

#[cfg(port_name = "ieee80211_parse_action")]
unsafe extern "C" {
    fn memcmp(left: *const c_void, right: *const c_void, count: usize) -> c_int;
}

#[cfg(port_name = "cipher_map_net80211_to_public_cipher")]
#[unsafe(no_mangle)]
pub extern "C" fn cipher_map_net80211_to_public_cipher(cipher: u32) -> c_int {
    trace_entry!(cipher_map_net80211_to_public_cipher);
    match cipher {
        0 => 0,
        1 => 3,
        2 => 12,
        3 => 4,
        4..=6 => 12,
        7 => 1,
        8 => 2,
        9 => 12,
        10 => 7,
        _ => 12,
    }
}

#[cfg(port_name = "cipher_type_map_public_to_internal")]
#[unsafe(no_mangle)]
pub extern "C" fn cipher_type_map_public_to_internal(cipher: u32) -> u8 {
    trace_entry!(cipher_type_map_public_to_internal);
    match cipher {
        0 => 0,
        1 => 7,
        2 => 8,
        3 => 1,
        4 => 3,
        5 => 32,
        6 => 9,
        7 => 10,
        8 => 11,
        9 => 12,
        10 => 13,
        11 => 14,
        _ => 32,
    }
}

#[cfg(port_name = "ieee80211_get_cipher_mic_len")]
#[unsafe(no_mangle)]
pub extern "C" fn ieee80211_get_cipher_mic_len(cipher: u8) -> u8 {
    trace_entry!(ieee80211_get_cipher_mic_len);
    match cipher {
        3 | 4 => 8,
        7..=9 => 16,
        _ => 0,
    }
}

#[cfg(port_name = "chm_get_band_from_chan")]
#[unsafe(no_mangle)]
pub extern "C" fn chm_get_band_from_chan(_channel: u8) -> c_int {
    trace_entry!(chm_get_band_from_chan);
    1
}

#[cfg(port_name = "wifi_ant_to_ant_type")]
#[unsafe(no_mangle)]
pub extern "C" fn wifi_ant_to_ant_type(antenna: c_int) -> c_int {
    trace_entry!(wifi_ant_to_ant_type);
    match antenna {
        0 => 0,
        1 => 1,
        _ => 2,
    }
}

#[cfg(port_name = "ftm_burst_dur_to_usec")]
#[unsafe(no_mangle)]
pub extern "C" fn ftm_burst_dur_to_usec(duration: u8) -> u32 {
    trace_entry!(ftm_burst_dur_to_usec);
    if (2..=11).contains(&duration) {
        125u32 << (duration - 1)
    } else {
        0
    }
}

#[cfg(port_name = "is_non_esp_oui")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn is_non_esp_oui(element: *const u8) -> c_int {
    trace_entry!(is_non_esp_oui);
    if unsafe { ptr::read(element.add(1)) } <= 3 {
        return 0;
    }
    let oui = u32::from(unsafe { ptr::read(element.add(2)) })
        | (u32::from(unsafe { ptr::read(element.add(3)) }) << 8)
        | (u32::from(unsafe { ptr::read(element.add(4)) }) << 16);
    i32::from(oui != 0x34fe18)
}

#[cfg(port_name = "is_esp_manufacturer_oui")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn is_esp_manufacturer_oui(element: *const u8) -> c_int {
    trace_entry!(is_esp_manufacturer_oui);
    if unsafe { ptr::read(element.add(1)) } <= 3 {
        return 0;
    }
    let value = u32::from(unsafe { ptr::read(element.add(2)) })
        | (u32::from(unsafe { ptr::read(element.add(3)) }) << 8)
        | (u32::from(unsafe { ptr::read(element.add(4)) }) << 16)
        | (u32::from(unsafe { ptr::read(element.add(5)) }) << 24);
    i32::from(value == 0xdd34fe18)
}

#[cfg(port_name = "ieee80211_parse_action")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn ieee80211_parse_action(
    node: *const u8,
    frame: *const u8,
    body: *const u8,
    end: *const u8,
) -> c_int {
    trace_entry!(ieee80211_parse_action);
    let len = (end as usize).wrapping_sub(body as usize) as u32;
    if len <= 1 {
        return -1;
    }

    let category = unsafe { ptr::read(body) };
    if category == 127 || category == 4 {
        return 0;
    }

    if !node.is_null() && unsafe { memcmp(frame.add(0x0a).cast(), node.add(0x04).cast(), 6) } != 0 {
        return -1;
    }

    let action = unsafe { ptr::read(body.add(1)) };
    match category {
        3 => match action {
            0 | 1 => i32::from(len < 9).wrapping_neg(),
            2 => i32::from(len < 6).wrapping_neg(),
            _ => 0,
        },
        7 => i32::from(action <= 1 && len == 2).wrapping_neg(),
        8 => i32::from(action <= 1 && len < 4).wrapping_neg(),
        _ => 0,
    }
}

#[cfg(port_name = "rsn_cipher")]
unsafe fn rsn_config_word() -> u32 {
    let base = &raw const g_wifi_menuconfig;
    unsafe { ptr::read_volatile(base.add(64).cast::<u32>()) }
}

#[cfg(port_name = "rsn_cipher")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rsn_cipher(selector: *const u8, output: *mut u8) -> u32 {
    trace_entry!(rsn_cipher);
    let suite = u32::from(unsafe { ptr::read(selector) })
        | (u32::from(unsafe { ptr::read(selector.add(1)) }) << 8)
        | (u32::from(unsafe { ptr::read(selector.add(2)) }) << 16)
        | (u32::from(unsafe { ptr::read(selector.add(3)) }) << 24);

    match suite {
        0x00ac_0f00 => 0,
        0x01ac_0f00 => {
            unsafe { ptr::write(output, 5) };
            6
        }
        0x02ac_0f00 => 1,
        0x03ac_0f00 => 2,
        0x04ac_0f00 => 3,
        0x05ac_0f00 => {
            unsafe { ptr::write(output, 13) };
            6
        }
        0x06ac_0f00 => 9,
        0x08ac_0f00 if unsafe { rsn_config_word() } & (1 << 4) != 0 => 11,
        0x08ac_0f00 | 0x09ac_0f00 => {
            if unsafe { rsn_config_word() } & (1 << 4) != 0 {
                12
            } else {
                2
            }
        }
        0x0bac_0f00 if unsafe { rsn_config_word() } & (1 << 5) != 0 => 13,
        0x0bac_0f00 | 0x0cac_0f00 => {
            if unsafe { rsn_config_word() } & (1 << 5) != 0 {
                14
            } else {
                32
            }
        }
        _ => 32,
    }
}
