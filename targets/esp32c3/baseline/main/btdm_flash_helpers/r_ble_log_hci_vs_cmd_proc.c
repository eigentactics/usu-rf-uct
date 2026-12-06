/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * GNU C for ESP32-C3 (RV32IMC, little-endian ILP32).
 *
 * The tail jump preserves the caller's argument registers and stack, so
 * the callback's prototype need not be inferred from this disassembly.
 *
 * .LANCHOR2 must name the original storage slot. If it is local to
 * ble_log.o, assemble this replacement in the same object or expose that
 * slot under a link-visible alias and use the alias in both relocations.
 */

__asm__(
    ".pushsection .text.r_ble_log_hci_vs_cmd_proc,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_ble_log_hci_vs_cmd_proc\n"
    ".type r_ble_log_hci_vs_cmd_proc, @function\n"
    "r_ble_log_hci_vs_cmd_proc:\n"
    "    lui  a5, %hi(w59_ble_log_LANCHOR2)\n"
    "    lw   a5, %lo(w59_ble_log_LANCHOR2)(a5)\n"
    "    beqz a5, 1f\n"
    "    lw   a5, 12(a5)\n"
    "    beqz a5, 2f\n"
    "    jr   a5\n"
    "1:\n"
    "    li   a0, 12\n"
    "    ret\n"
    "2:\n"
    "    li   a0, 1\n"
    "    ret\n"
    ".size r_ble_log_hci_vs_cmd_proc, .-r_ble_log_hci_vs_cmd_proc\n"
    ".popsection\n"
);
