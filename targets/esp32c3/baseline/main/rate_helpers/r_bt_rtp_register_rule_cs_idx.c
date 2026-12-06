/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_rtp_rule_db[];
extern void **r_osi_funcs_p;

uint32_t r_bt_rtp_register_rule_cs_idx(uint32_t rule, uint32_t cs_idx)
{
    typedef void (*osi_hook_t)(void);

    if (rule > 11u)
        return 0u;

    ((osi_hook_t)r_osi_funcs_p[5])();

    uint8_t *entry = &g_rtp_rule_db[16u + rule];
    if ((*entry & 0x80u) == 0u)
        g_rtp_rule_db[0] = (uint8_t)(g_rtp_rule_db[0] + 1u);

    *entry = (uint8_t)(cs_idx | 0x80u);

    ((osi_hook_t)r_osi_funcs_p[6])();

    return 1u;
}
