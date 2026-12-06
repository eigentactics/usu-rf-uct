/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef void (*ble_pkt_dur_error_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_co_ble_pkt_dur_in_us(uint32_t length, uint32_t rate)
{
    switch (rate) {
    case 0:
        return (length + 10u) << 3;
    case 1:
        return (length + 11u) << 2;
    case 2:
        return (length << 6) + 720u;
    case 3:
        return (length << 4) + 462u;
    default:
        ((ble_pkt_dur_error_fn)r_plf_funcs_p[3])(length, rate, "co_utils.c", 646u);
        return 0u;
    }
}
