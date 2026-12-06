/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_lld_res_list_local_rpa_get(uint32_t arg0, uint32_t arg1,
                                     uint32_t destination)
{
    typedef uint32_t (*lookup_fn)(uint32_t, uint32_t, uint32_t);
    typedef uintptr_t (*exchange_address_fn)(uint16_t);

    uint32_t index = ((lookup_fn)r_ip_funcs_p[152])(arg0, arg1, destination);
    if (index > 9u)
        return 2u;

    uint32_t offset = index * 52u;
    uintptr_t base = ((exchange_address_fn)r_plf_funcs_p[47])(0x0c60u);
    uint16_t flags = *(const volatile uint16_t *)(base + offset);
    if ((flags & 0x0080u) == 0u)
        return 2u;

    uintptr_t source =
        ((exchange_address_fn)r_plf_funcs_p[47])((uint16_t)(0x0c8eu + offset));

    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy((void *)(uintptr_t)destination, (const void *)source, 6u);
    return 0u;
}
