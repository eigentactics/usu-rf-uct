/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_rtp_rule_db[];

uint32_t r_bt_rtp_register_rule_cs_fmt(uint32_t rule, uint32_t cs_fmt)
{
    typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);
    typedef void (*critical_fn)(void);

    uint32_t index = ((lookup_fn)r_modules_funcs_p[131])(rule, cs_fmt);
    if (index == 14u)
        return 0u;

    ((critical_fn)r_osi_funcs_p[5])();

    volatile uint8_t *db = g_rtp_rule_db;
    volatile uint8_t *entry = db + index + 2u;
    if ((*entry & 0x80u) == 0u)
        db[1] = (uint8_t)(db[1] + 1u);
    *entry = (uint8_t)(cs_fmt | 0x80u);

    ((critical_fn)r_osi_funcs_p[6])();
    return 1u;
}
