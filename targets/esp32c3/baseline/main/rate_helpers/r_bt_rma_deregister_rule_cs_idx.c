/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_rma_rule_db[];
extern void **r_osi_funcs_p;

uint32_t r_bt_rma_deregister_rule_cs_idx(void *arg)
{
    uintptr_t idx = (uintptr_t)arg;
    if (idx > 11u)
        return 0;

    /* On RV32, slots 5 and 6 are at byte offsets 20 and 24.
       The first call's a0 result is passed through to the second call. */
    uintptr_t saved = ((uintptr_t (*)(uintptr_t))r_osi_funcs_p[5])(idx);

    volatile uint8_t *db = g_rma_rule_db;
    volatile uint8_t *entry = db + 16u + idx;
    if ((*entry & 0x80u) != 0u) {
        uint8_t count = db[0];
        *entry = 0;
        db[0] = (uint8_t)(count - 1u);
    }

    ((void (*)(uintptr_t))r_osi_funcs_p[6])(saved);
    return 1;
}
