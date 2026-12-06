/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
__asm__(
    ".pushsection .text.bt_mesh_rpr_scan_stop,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl bt_mesh_rpr_scan_stop\n"
    ".type bt_mesh_rpr_scan_stop, @function\n"
    "bt_mesh_rpr_scan_stop:\n"
    "    tail w60_rpr_cli_send_msg_with_none\n"
    ".size bt_mesh_rpr_scan_stop, .-bt_mesh_rpr_scan_stop\n"
    ".popsection\n"
);
