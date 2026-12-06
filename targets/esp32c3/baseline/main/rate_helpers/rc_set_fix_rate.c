/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern uint32_t s_fix_rate_mask;
extern uint8_t s_fix_rate[8];
extern int rc_set_per_conn_fix_rate(uint8_t);

int rc_set_fix_rate(uint8_t ifx, uint8_t enabled, uint8_t rate)
{
    const uint32_t bit = UINT32_C(1) << (ifx & 31u);
    const uint32_t mask = s_fix_rate_mask;
    const uint32_t rate_word = rate;

    s_fix_rate_mask = enabled ? (mask | bit) : (mask & ~bit);
    memcpy(s_fix_rate + (size_t)ifx * sizeof(rate_word),
           &rate_word, sizeof(rate_word));

    if (ifx == 0) {
        (void)rc_set_per_conn_fix_rate(0);
        (void)rc_set_per_conn_fix_rate(17);
    } else if (ifx == 1) {
        for (uint8_t conn = 1; conn <= 16; ++conn)
            (void)rc_set_per_conn_fix_rate(conn);
        (void)rc_set_per_conn_fix_rate(18);
    }

    return 0;
}
