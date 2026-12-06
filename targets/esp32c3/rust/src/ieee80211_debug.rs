// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! HMAC diagnostic counters; raw global access is isolated in the load helpers.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::ptr;

unsafe extern "C" {
    static g_hmac_cnt: u8;
    fn wifi_log(level0: u32, module: u32, level: u32, format: *const u8, ...);
    #[link_name = "dbg_hmac_rxtx_statis_dump"]
    fn rxtx_dump();
}

#[inline(always)]
unsafe fn cnt8(offset: usize) -> u32 {
    // SAFETY: the retail counter block contains at least 64 bytes.
    u32::from(unsafe { ptr::read((&raw const g_hmac_cnt).add(offset)) })
}

#[inline(always)]
unsafe fn cnt16(offset: usize) -> u32 {
    // SAFETY: all selected offsets leave two bytes inside the 64-byte counter block.
    unsafe {
        u32::from(ptr::read_unaligned(
            (&raw const g_hmac_cnt).add(offset).cast::<u16>(),
        ))
    }
}

#[inline(always)]
unsafe fn cnt32(offset: usize) -> u32 {
    // SAFETY: all selected offsets leave four bytes inside the 64-byte counter block.
    unsafe { ptr::read_unaligned((&raw const g_hmac_cnt).add(offset).cast::<u32>()) }
}

#[cfg(port_name = "dbg_hmac_statis_dump")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn dbg_hmac_statis_dump(flags: u32) {
    trace_entry!(dbg_hmac_statis_dump);
    if flags & 2 != 0 {
        // SAFETY: the linked debug member provides the no-argument dump callback.
        unsafe { rxtx_dump() };
    }
}

#[cfg(port_name = "dbg_hmac_rxtx_statis_dump")]
#[unsafe(no_mangle)]
pub unsafe extern "C" fn dbg_hmac_rxtx_statis_dump() {
    trace_entry!(dbg_hmac_rxtx_statis_dump);
    let empty = c"".as_ptr();
    let header = c" %-3s %-8s %-8s %-6s %-6s %-5s".as_ptr();
    let row = c" %-3s %-8u %-8u %-6u %-6u %-5u".as_ptr();
    // SAFETY: all C strings are static and every counter offset is within g_hmac_cnt[64].
    unsafe {
        wifi_log(1, 0x80000, 3, empty);
        wifi_log(1, 0x80000, 3, c" HMAC RX:".as_ptr());
        wifi_log(
            1,
            0x80000,
            3,
            header,
            c"ifx".as_ptr(),
            c"all".as_ptr(),
            c"data".as_ptr(),
            c"ctl".as_ptr(),
            c"mgmt".as_ptr(),
            c"bcn/probe".as_ptr(),
        );
        wifi_log(
            1,
            0x80000,
            3,
            row,
            c"sta".as_ptr(),
            cnt32(0),
            cnt32(4),
            cnt16(8),
            cnt16(10),
            cnt16(12),
        );
        wifi_log(
            1,
            0x80000,
            3,
            row,
            c"ap".as_ptr(),
            cnt32(20),
            cnt32(24),
            cnt16(28),
            cnt16(30),
            cnt16(32),
        );
        wifi_log(1, 0x80000, 3, empty);
        wifi_log(
            1,
            0x80000,
            3,
            header,
            c"ifx".as_ptr(),
            c"auth".as_ptr(),
            c"assoc".as_ptr(),
            c"deauth".as_ptr(),
            c"action".as_ptr(),
            c"amsdu".as_ptr(),
        );
        wifi_log(
            1,
            0x80000,
            3,
            row,
            c"sta".as_ptr(),
            cnt8(15),
            cnt8(14),
            cnt8(16),
            cnt8(17),
            cnt16(18),
        );
        wifi_log(
            1,
            0x80000,
            3,
            row,
            c"ap".as_ptr(),
            cnt8(34),
            cnt8(35),
            cnt8(36),
            cnt8(37),
            cnt16(38),
        );
        wifi_log(1, 0x80000, 3, empty);
        wifi_log(1, 0x80000, 3, c" HMAC TX:".as_ptr());
        wifi_log(
            1,
            0x80000,
            3,
            c" %-8s %-8s %-6s %-6s %-6s %-6s %-7s %-5s %-5s".as_ptr(),
            c"sta_tx".as_ptr(),
            c"ap_tx".as_ptr(),
            c"psq_tx".as_ptr(),
            c"psq_mc".as_ptr(),
            c"psq_uc".as_ptr(),
            c"ps_uc1".as_ptr(),
            c"reorder".as_ptr(),
            c"oos".as_ptr(),
            c"amsdu".as_ptr(),
        );
        wifi_log(
            1,
            0x80000,
            3,
            c" %-8u %-8u %-6u %-6u %-6u %-7u %-5u".as_ptr(),
            cnt32(44),
            cnt32(40),
            cnt16(48),
            cnt16(50),
            cnt16(52),
            cnt16(58),
            cnt16(54),
            cnt16(56),
            cnt16(60),
        );
    }
}
