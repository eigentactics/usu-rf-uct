/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
__asm__(
    ".pushsection .text.sar_transmitter_get,\"ax\",@progbits\n"
    ".globl sar_transmitter_get\n"
    ".type sar_transmitter_get, @function\n"
    "sar_transmitter_get:\n"
    "    tail send_sar_transmitter_status\n"
    ".size sar_transmitter_get, .-sar_transmitter_get\n"
    ".popsection\n"
);
