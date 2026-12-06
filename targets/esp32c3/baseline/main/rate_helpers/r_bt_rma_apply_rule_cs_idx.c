/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_rma_rule_db[];

uint32_t r_bt_rma_apply_rule_cs_idx(uint32_t idx, void *out1, void *out2)
{
    if (idx > 11u || g_rma_rule_db[0] == 0u)
        return 0u;

    uint8_t rule = g_rma_rule_db[16u + idx];
    if ((rule & 0x80u) == 0u)
        return 0u;

    if (out1)
        *(unsigned char *)out1 = (rule >> 2) & 3u;
    if (out2)
        *(unsigned char *)out2 = rule & 3u;

    return 1u;
}
