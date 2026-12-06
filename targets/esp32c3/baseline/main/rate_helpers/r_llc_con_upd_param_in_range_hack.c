/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ble_con_interval_min[];

uint32_t r_llc_con_upd_param_in_range_hack(void *unused,
                                         uint32_t interval_max,
                                         uint32_t interval_min,
                                         uint32_t latency,
                                         uint32_t timeout)
{
    (void)unused;

    if (interval_max < interval_min || latency > 499u ||
        interval_max > 3200u)
        return 0;

    const uint32_t min_allowed = (uint32_t)g_ble_con_interval_min[0] |
                                 ((uint32_t)g_ble_con_interval_min[1] << 8);
    if (interval_min < min_allowed)
        return 0;

    if ((uint16_t)(timeout - 10u) > 3190u)
        return 0;

    const uint32_t lhs = timeout * 10u;
    const uint32_t rhs = ((interval_max * 5u) >> 1) * (latency + 1u);

    /* Flip the sign bit to reproduce the RV32 signed comparison. */
    return (lhs ^ UINT32_C(0x80000000)) >= (rhs ^ UINT32_C(0x80000000));
}
