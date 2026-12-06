/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Define the symbol without a C prototype so that a0 is left untouched. */
__asm__(
    ".pushsection .text.bt_mesh_prov_records_list,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl bt_mesh_prov_records_list\n"
    ".type bt_mesh_prov_records_list, @function\n"
    "bt_mesh_prov_records_list:\n"
    "    ret\n"
    ".size bt_mesh_prov_records_list, .-bt_mesh_prov_records_list\n"
    ".popsection\n"
);
