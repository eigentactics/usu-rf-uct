/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
__asm__(
    ".pushsection .text.sar_receiver_get,\"ax\",@progbits\n"
    ".globl sar_receiver_get\n"
    ".type sar_receiver_get, @function\n"
    "sar_receiver_get:\n"
    "    tail send_sar_receiver_status\n"
    ".size sar_receiver_get, .-sar_receiver_get\n"
    ".popsection\n"
);
