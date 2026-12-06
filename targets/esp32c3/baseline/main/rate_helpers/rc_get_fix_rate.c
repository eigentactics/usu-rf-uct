/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t s_fix_rate_mask;
extern uint8_t s_fix_rate[8];

/* rc_set_fix_rate()'s state for slot index: the rate (wifi_phy_rate_t) and
   whether it is enabled. */
int rc_get_fix_rate(uint8_t index, uint8_t *enabled, uint32_t *rate)
{
    memcpy(rate, s_fix_rate + 4u * index, sizeof *rate);
    *enabled = (uint8_t)((s_fix_rate_mask >> (index & 31u)) & 1u);
    return 0;
}
