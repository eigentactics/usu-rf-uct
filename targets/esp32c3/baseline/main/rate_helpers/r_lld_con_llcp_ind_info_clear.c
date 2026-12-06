/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_lld_con_llcp_ind_info_clear(uint32_t index)
{
    typedef uint32_t (*lookup_fn)(uint32_t);
    lookup_fn lookup = (lookup_fn)r_ip_funcs_p[583];
    uint32_t offset = index << 1;
    uint32_t addr = lookup(index) + offset;

    *(volatile uint16_t *)(uintptr_t)(addr + 60u) = 0;
    return addr;
}
