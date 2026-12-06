/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t ble_ll_scan_aa_setting(uint32_t aa_lo, uint32_t aa_hi)
{
    typedef uintptr_t (*get_scan_addr_fn)(uint32_t, uint32_t);

    if (aa_lo == 0 || aa_hi == 0)
        return 1;

    get_scan_addr_fn get_scan_addr = (get_scan_addr_fn)r_ip_funcs_p[581];
    uintptr_t addr = get_scan_addr(1, aa_hi);

    *(volatile uint16_t *)(addr + 20u) = (uint16_t)aa_lo;
    *(volatile uint16_t *)(addr + 22u) = (uint16_t)aa_hi;

    return 0;
}
