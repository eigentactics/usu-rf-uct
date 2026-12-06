/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_rtp_rule_db[];
extern void **r_osi_funcs_p;

uint32_t r_bt_rtp_deregister_rule_cs_idx(uint32_t cs_idx)
{
    if (cs_idx > 11u)
        return 0u;

    /* Preserve the RV32 a0 value across the two indirect calls. */
    uint32_t saved_a0 = ((uint32_t (*)(uint32_t))r_osi_funcs_p[5])(cs_idx);

    volatile uint8_t *db = g_rtp_rule_db;
    volatile uint8_t *entry = db + 16u + cs_idx;

    if ((*entry & 0x80u) != 0u) {
        uint8_t count = db[0];
        *entry = 0u;
        db[0] = (uint8_t)(count - 1u);
    }

    ((void (*)(uint32_t))r_osi_funcs_p[6])(saved_a0);
    return 1u;
}
