/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_rtp_rule_db[];
extern void **r_modules_funcs_p;

uint32_t r_bt_rtp_apply_rule_cs_fmt(uint32_t arg, uint32_t out_addr)
{
    typedef uint32_t (*rule_lookup_fn)(uint32_t, uint32_t);

    if (g_rtp_rule_db[1] == 0)
        return 0;

    rule_lookup_fn lookup = (rule_lookup_fn)r_modules_funcs_p[131];
    uint32_t index = lookup(arg, out_addr);
    if (index == 14u)
        return 0;

    uint8_t rule = g_rtp_rule_db[index + 2u];
    if ((rule & 0x80u) == 0)
        return 0;

    *(uint8_t *)(uintptr_t)out_addr = (uint8_t)(rule & 0x7fu);
    return 1;
}
