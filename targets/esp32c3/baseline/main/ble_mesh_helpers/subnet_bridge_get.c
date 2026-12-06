/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Tail-forward all argument and return registers without assuming a C prototype. */
__asm__(
    ".pushsection .text.subnet_bridge_get,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl subnet_bridge_get\n"
    ".type subnet_bridge_get, @function\n"
    "subnet_bridge_get:\n"
    "    tail send_subnet_bridge_status\n"
    ".size subnet_bridge_get, .-subnet_bridge_get\n"
    ".popsection\n"
);
