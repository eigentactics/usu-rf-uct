/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_lld_con_update_terminte_info_init(uint32_t index)
{
    typedef uint32_t (*entry_fn)(uint32_t);
    entry_fn entry = (entry_fn)r_ip_funcs_p[583];
    uint32_t address = entry(index) + (index << 2);

    *(volatile uint32_t *)(uintptr_t)address = 0;
    return address;
}
