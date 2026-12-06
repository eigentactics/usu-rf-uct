/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
/*
 * GNU C translation unit for ESP32-C3, RV32IMC, little-endian ILP32.
 *
 * BLE_LOG_ANCHOR must name the original .LANCHOR2 storage, whose first
 * word is the log-state pointer. If .LANCHOR2 is object-local, expose
 * a link-visible alias at that address and define BLE_LOG_ANCHOR to
 * the quoted assembler name of that alias. Do not allocate a new slot.
 *
 * Assembly preserves the register values passed to the indirect calls
 * without inferring C prototypes for those calls.
 */
#ifndef BLE_LOG_ANCHOR
#define BLE_LOG_ANCHOR "w59_ble_log_LANCHOR2"
#endif

__asm__(
    ".pushsection .text.r_ble_log_internal_x2,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_ble_log_internal_x2\n"
    ".type r_ble_log_internal_x2,@function\n"
    "r_ble_log_internal_x2:\n"
    "  addi sp, sp, -64\n"
    "  sw s0, 56(sp)\n"
    "  lui s0, %hi(" BLE_LOG_ANCHOR ")\n"
    "  addi a5, s0, %lo(" BLE_LOG_ANCHOR ")\n"
    "  lw a5, 0(a5)\n"
    "  sw ra, 60(sp)\n"
    "  sw s1, 52(sp)\n"
    "  sw s2, 48(sp)\n"
    "  sw s3, 44(sp)\n"
    "  beqz a5, 2f\n"

    "  lw a5, 16(a5)\n"
    "  mv s1, a0\n"
    "  mv s3, a1\n"
    "  mv s2, a2\n"
    "  jalr ra, 0(a5)\n"
    "  beqz a0, 2f\n"

    "  call lld_read_clock_us\n"
    "  lui a5, 0xe8000\n"
    "  addi a5, a5, -1\n"
    "  and s1, s1, a5\n"
    "  lui a5, %hi(r_osi_funcs_p)\n"
    "  lw a5, %lo(r_osi_funcs_p)(a5)\n"
    "  sw a0, 8(sp)\n"
    "  sw s1, 12(sp)\n"
    "  lw a5, 108(a5)\n"
    "  addi s0, s0, %lo(" BLE_LOG_ANCHOR ")\n"
    "  jalr ra, 0(a5)\n"
    "  beqz a0, 1f\n"

    "  lw a4, 0(s0)\n"
    "  lbu a5, 0(a4)\n"
    "  ori a5, a5, 2\n"
    "  sb a5, 0(a4)\n"
    "  lw a5, 12(sp)\n"
    "  lui a4, 0x8000\n"
    "  or a5, a5, a4\n"
    "  sw a5, 12(sp)\n"

    "1:\n"
    "  lw a5, 0(s0)\n"
    "  sw s3, 16(sp)\n"
    "  sw s2, 20(sp)\n"
    "  lw a5, 8(a5)\n"
    "  li a4, 0\n"
    "  li a3, 0\n"
    "  li a2, 0\n"
    "  addi a1, sp, 8\n"
    "  li a0, 16\n"
    "  jalr ra, 0(a5)\n"
    "  lw a5, 0(s0)\n"
    "  sb zero, 0(a5)\n"

    "2:\n"
    "  lw ra, 60(sp)\n"
    "  lw s0, 56(sp)\n"
    "  lw s1, 52(sp)\n"
    "  lw s2, 48(sp)\n"
    "  lw s3, 44(sp)\n"
    "  addi sp, sp, 64\n"
    "  ret\n"
    ".size r_ble_log_internal_x2, .-r_ble_log_internal_x2\n"
    ".popsection\n"
);
