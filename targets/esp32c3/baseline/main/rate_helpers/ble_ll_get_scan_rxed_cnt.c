/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t ble_ll_get_scan_rxed_cnt(void)
{
    typedef const void *(*get_scan_stats_fn)(void);
    get_scan_stats_fn get_scan_stats = (get_scan_stats_fn)r_ip_funcs_p[581];
    const unsigned char *stats = get_scan_stats();

    return *(const uint32_t *)(stats + 8);
}
