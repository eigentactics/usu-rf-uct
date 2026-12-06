/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
__attribute__((naked))
void bt_mesh_pvnr_record_req(void)
{
    /* Leave all registers, including a0, unchanged. */
    __asm__("ret");
}
