/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
__asm__(
    ".pushsection .text.bt_mesh_rpr_scan_caps_get,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl bt_mesh_rpr_scan_caps_get\n"
    ".type bt_mesh_rpr_scan_caps_get, @function\n"
    "bt_mesh_rpr_scan_caps_get:\n"
    "    tail w60_rpr_cli_send_msg_with_none\n"
    ".size bt_mesh_rpr_scan_caps_get, .-bt_mesh_rpr_scan_caps_get\n"
    ".popsection\n"
);
