/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* The tail call preserves the incoming arguments and lets the callee
   return directly to the caller, without assuming a C signature. */
__asm__(
    ".pushsection .text.r_ble_log_deinit_simple,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_ble_log_deinit_simple\n"
    ".type r_ble_log_deinit_simple, @function\n"
    "r_ble_log_deinit_simple:\n"
    "    tail r_ble_log_simple_deinit\n"
    ".size r_ble_log_deinit_simple, .-r_ble_log_deinit_simple\n"
    ".popsection\n"
);
