// SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: Apache-2.0
// Derived from Espressif ESP-IDF v6.1.1 prebuilt radio libraries; modified. See NOTICE.

//! HMAC diagnostic counters; raw global access is isolated in the load helpers.

#![deny(clippy::arithmetic_side_effects)]
#![deny(clippy::indexing_slicing)]
#![deny(clippy::unwrap_used)]

use core::{arch::global_asm, ptr};

// Stable Rust cannot define a C-variadic function. Keep this one ABI boundary as a small
// RV32 assembly body; the state machine and policy remain expressed in Rust-owned source.
#[cfg(port_name = "wifi_log")]
global_asm!(
    r#"
    .section .rodata.wifi_log.strings,"a",@progbits
    .balign 4
.Lwifi_log_empty:
    .asciz ""
    .balign 4
.Lwifi_log_prefix:
    .asciz "%c (%d) %s:"
    .balign 4
.Lwifi_log_newline:
    .asciz "\n"
    .balign 4
.Lwifi_log_string:
    .asciz "%s"
    .balign 4
.Lwifi_log_tag:
    .asciz "wifi"
    .balign 4
.Lwifi_log_letters:
    .ascii "NEWIDV\0\0"

    .section .text.wifi_log,"ax",@progbits
    .balign 2
    .globl wifi_log
    .type wifi_log,@function
wifi_log:
    addi sp,sp,-80
    sw s2,48(sp)
    lui s2,%hi(g_osi_funcs_p)
    sw a4,64(sp)
    lw a4,%lo(g_osi_funcs_p)(s2)
    sw ra,60(sp)
    sw s0,56(sp)
    sw s1,52(sp)
    sw s3,44(sp)
    sw s4,40(sp)
    sw a5,68(sp)
    sw a6,72(sp)
    sw a7,76(sp)
    beq a4,zero,.Lwifi_log_done
    lw a5,336(a4)
    beq a5,zero,.Lwifi_log_done
    lui a5,%hi(g_log_level)
    lw a5,%lo(g_log_level)(a5)
    bltu a5,a2,.Lwifi_log_done
    lui a5,%hi(.Lwifi_log_letters)
    addi a5,a5,%lo(.Lwifi_log_letters)
    add a5,a5,a2
    mv s4,a3
    lbu a3,0(a5)
    lw a5,340(a4)
    mv s0,a2
    sw a3,12(sp)
    lw s3,332(a4)
    jalr a5
    lui s1,%hi(.Lwifi_log_tag)
    lw a3,12(sp)
    addi a5,s1,%lo(.Lwifi_log_tag)
    lui a6,%hi(.Lwifi_log_empty)
    lui a2,%hi(.Lwifi_log_prefix)
    mv a4,a0
    mv a1,a5
    addi a6,a6,%lo(.Lwifi_log_empty)
    addi a2,a2,%lo(.Lwifi_log_prefix)
    mv a0,s0
    jalr s3
    lw a5,%lo(g_osi_funcs_p)(s2)
    addi a3,sp,64
    mv a2,s4
    lw a5,336(a5)
    addi a1,s1,%lo(.Lwifi_log_tag)
    mv a0,s0
    sw a3,28(sp)
    jalr a5
    lw a5,%lo(g_osi_funcs_p)(s2)
    lui a3,%hi(.Lwifi_log_newline)
    lui a2,%hi(.Lwifi_log_string)
    lw a5,332(a5)
    addi a3,a3,%lo(.Lwifi_log_newline)
    addi a2,a2,%lo(.Lwifi_log_string)
    addi a1,s1,%lo(.Lwifi_log_tag)
    mv a0,s0
    jalr a5
.Lwifi_log_done:
    lw ra,60(sp)
    lw s0,56(sp)
    lw s1,52(sp)
    lw s2,48(sp)
    lw s3,44(sp)
    lw s4,40(sp)
    addi sp,sp,80
    ret
    .size wifi_log,.-wifi_log
"#
);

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
