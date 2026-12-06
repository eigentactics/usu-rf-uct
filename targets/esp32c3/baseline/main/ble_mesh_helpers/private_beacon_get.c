/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
__asm__(
    ".pushsection .text.private_beacon_get,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl private_beacon_get\n"
    ".type private_beacon_get, @function\n"
    "private_beacon_get:\n"
    "tail send_private_beacon_status\n"
    ".size private_beacon_get, .-private_beacon_get\n"
    ".popsection\n"
);
