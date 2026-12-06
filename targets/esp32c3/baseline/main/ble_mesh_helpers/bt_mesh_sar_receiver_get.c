/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
__asm__(
    ".pushsection .text.bt_mesh_sar_receiver_get,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl bt_mesh_sar_receiver_get\n"
    ".type bt_mesh_sar_receiver_get, @function\n"
    "bt_mesh_sar_receiver_get:\n"
    "    tail w60_sar_cli_send_msg_with_none\n"
    ".size bt_mesh_sar_receiver_get, .-bt_mesh_sar_receiver_get\n"
    ".popsection\n"
);
