/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_lld_res_list_is_empty(void)
{
    typedef uintptr_t (*address_fn_t)(uint32_t);

    for (uint32_t i = 0; i < 10u; ++i) {
        address_fn_t get_address = (address_fn_t)r_plf_funcs_p[47];
        uintptr_t base = get_address(0x0c60u);
        const volatile uint16_t *entry =
            (const volatile uint16_t *)(base + 52u * i);

        if ((*entry & 0x8000u) != 0u)
            return 0u;
    }

    return 1u;
}
