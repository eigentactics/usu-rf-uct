/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_rtp_rule_db[];

uint32_t r_bt_rtp_apply_rule_cs_idx(uint32_t cs_idx, uint32_t out_addr)
{
    if (cs_idx > 11u || g_rtp_rule_db[0] == 0u)
        return 0u;

    uint8_t rule = g_rtp_rule_db[16u + cs_idx];
    if ((rule & 0x80u) == 0u)
        return 0u;

    if (out_addr != 0u)
        *(uint8_t *)(uintptr_t)out_addr = (uint8_t)(rule & 0x7fu);

    return 1u;
}
