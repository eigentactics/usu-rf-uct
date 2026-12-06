/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* The original is a tail jump. Preserve the incoming ABI state without
   assuming a C prototype for either symbol. */
__asm__(
    ".pushsection .text.r_ble_log_init_async,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_ble_log_init_async\n"
    ".type r_ble_log_init_async, @function\n"
    "r_ble_log_init_async:\n"
    "tail r_ble_log_async_init\n"
    ".size r_ble_log_init_async, .-r_ble_log_init_async\n"
    ".popsection\n"
);
