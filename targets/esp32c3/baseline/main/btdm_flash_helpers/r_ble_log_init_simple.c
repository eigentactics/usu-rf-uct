/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* The tail jump preserves the caller's arguments and the callee's return
   value without assuming a C prototype. */
__asm__(
    ".pushsection .text.r_ble_log_init_simple,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_ble_log_init_simple\n"
    ".type r_ble_log_init_simple,@function\n"
    "r_ble_log_init_simple:\n"
    "    tail r_ble_log_simple_init\n"
    ".size r_ble_log_init_simple, .-r_ble_log_init_simple\n"
    ".popsection\n"
);
