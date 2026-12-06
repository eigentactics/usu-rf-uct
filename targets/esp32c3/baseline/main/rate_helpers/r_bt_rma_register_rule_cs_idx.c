/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern uint8_t g_rma_rule_db[];

uint32_t r_bt_rma_register_rule_cs_idx(uint32_t index, uint32_t format,
                                       uint32_t value)
{
    if (index > 11u)
        return 0u;

    uint32_t state = ((uint32_t (*)(void))r_osi_funcs_p[5])();

    uint8_t *entry = &g_rma_rule_db[16u + index];
    if ((*entry & 0x80u) == 0u)
        g_rma_rule_db[0] = (uint8_t)(g_rma_rule_db[0] + 1u);

    *entry = (uint8_t)((format << 2) | value | 0x80u);

    ((void (*)(uint32_t))r_osi_funcs_p[6])(state);
    return 1u;
}
