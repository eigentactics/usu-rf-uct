/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_rtp_rule_db[];

uint32_t r_bt_rtp_deregister_rule_cs_fmt(uint32_t cs_fmt)
{
    /* r_modules_funcs_p[131] = r_rf_util_cs_fmt_convert(cs_fmt): retail forwards
       entry a0. */
    uint32_t offset = ((uint32_t (*)(uint32_t))r_modules_funcs_p[524 / 4])(cs_fmt);

    if (offset == 14u)
        return 0u;

    ((void (*)(void))r_osi_funcs_p[20 / 4])();

    volatile uint8_t *db = g_rtp_rule_db;
    volatile uint8_t *flags = db + offset + 2u;

    if ((*flags & 0x80u) != 0u) {
        uint8_t count = db[1];
        *flags = 0;
        db[1] = (uint8_t)(count - 1u);
    }

    ((void (*)(void))r_osi_funcs_p[24 / 4])();
    return 1u;
}
