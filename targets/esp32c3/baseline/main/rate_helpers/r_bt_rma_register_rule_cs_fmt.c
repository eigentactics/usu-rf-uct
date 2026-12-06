/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_rma_rule_db[];

uint32_t r_bt_rma_register_rule_cs_fmt(uint32_t format, uint32_t mode,
                                       uint32_t selection)
{
    typedef uint32_t (*lookup_fn)(uint32_t);
    typedef void (*critical_fn)(void);

    uint32_t index = ((lookup_fn)r_modules_funcs_p[131])(format);
    if (index == 14u)
        return 0u;

    ((critical_fn)r_osi_funcs_p[5])();

    uint8_t *entry = g_rma_rule_db + index + 2u;
    if ((*entry & 0x80u) == 0u)
        g_rma_rule_db[1] = (uint8_t)(g_rma_rule_db[1] + 1u);

    *entry = (uint8_t)((mode << 2) | selection | 0x80u);

    ((critical_fn)r_osi_funcs_p[6])();
    return 1u;
}
