/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_rma_rule_db[];

uint32_t r_bt_rma_deregister_rule_cs_fmt(uint32_t cs_fmt)
{
    /* r_modules_funcs_p[131] = r_rf_util_cs_fmt_convert(cs_fmt): retail forwards
       entry a0. */
    typedef uint32_t (*get_rule_fn)(uint32_t);
    typedef void (*critical_fn)(void);

    uint32_t index = ((get_rule_fn)r_modules_funcs_p[131])(cs_fmt);
    if (index == 14u)
        return 0u;

    ((critical_fn)r_osi_funcs_p[5])();

    volatile uint8_t *db = g_rma_rule_db;
    volatile uint8_t *rule = db + index + 2u;
    if ((*rule & 0x80u) != 0u) {
        uint8_t count = db[1];
        *rule = 0u;
        db[1] = (uint8_t)(count - 1u);
    }

    ((critical_fn)r_osi_funcs_p[6])();
    return 1u;
}
