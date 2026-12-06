/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
__asm__(
    ".pushsection .text.r_ble_log_deinit_async,\"ax\",@progbits\n"
    ".globl r_ble_log_deinit_async\n"
    ".type r_ble_log_deinit_async, @function\n"
    "r_ble_log_deinit_async:\n"
    "    tail r_ble_log_async_deinit\n"
    ".size r_ble_log_deinit_async, .-r_ble_log_deinit_async\n"
    ".popsection\n"
);
