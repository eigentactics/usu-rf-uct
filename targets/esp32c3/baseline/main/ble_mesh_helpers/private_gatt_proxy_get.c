/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* The tail call forwards the full incoming ABI state without assuming a
   C prototype for either symbol. */
__asm__(
    ".pushsection .text.private_gatt_proxy_get,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl private_gatt_proxy_get\n"
    ".type private_gatt_proxy_get, @function\n"
    "private_gatt_proxy_get:\n"
    "tail send_private_gatt_proxy_status\n"
    ".size private_gatt_proxy_get, .-private_gatt_proxy_get\n"
    ".popsection\n"
);
