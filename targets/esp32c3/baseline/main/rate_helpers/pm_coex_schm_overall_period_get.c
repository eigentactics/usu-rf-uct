/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"

/* The longer of the current and the flexible coexistence schedule period. */
uint8_t pm_coex_schm_overall_period_get(void)
{
    uint8_t current = g_osi_funcs_p->_coex_schm_curr_period_get();
    uint8_t flexible = g_osi_funcs_p->_coex_schm_flexible_period_get();

    return current < flexible ? flexible : current;
}
