/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_lld_res_list_priv_mode_update_hack(uint32_t arg0,
                                             uint32_t arg1,
                                             uint32_t mode)
{
    typedef uint32_t (*lookup_fn)(uint32_t, uint32_t, uint32_t);
    typedef uintptr_t (*map_fn)(uint32_t);

    uint32_t index = ((lookup_fn)r_ip_funcs_p[608 / 4])(arg0, arg1, mode);
    if (index > 9u)
        return 2u;

    uintptr_t offset = (uintptr_t)index * 52u;
    uintptr_t read_base = ((map_fn)r_plf_funcs_p[188 / 4])(0xc60u);
    uint16_t value = *(volatile uint16_t *)(read_base + offset);
    value = (uint16_t)((value & 0xf7ffu) | (mode == 1u ? 0x0800u : 0u));

    uintptr_t write_base = ((map_fn)r_plf_funcs_p[188 / 4])(0xc60u);
    *(volatile uint16_t *)(write_base + offset) = value;
    return 0u;
}
