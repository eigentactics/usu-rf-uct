/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;

typedef uint32_t (*cca_entry_fn)(uint8_t *);
typedef uint32_t (*cca_value_fn)(uint32_t);

static uint32_t load_u32(uint32_t addr)
{
    return *(const volatile uint32_t *)(uintptr_t)addr;
}

static uint16_t load_u16(uint32_t addr)
{
    return *(const volatile uint16_t *)(uintptr_t)addr;
}

uint32_t r_lld_cca_chan_avl_timeout_check(uint32_t channel, uint32_t now)
{
    uint32_t ctx = p_lld_cca;
    uint32_t result = channel * UINT32_C(12);
    uint32_t addr = load_u32(ctx + UINT32_C(40)) + result;
    uint8_t *entry = (uint8_t *)(uintptr_t)addr;
    volatile uint8_t *flags_byte = entry;

    if ((*flags_byte & 1u) == 0)
        return result;

    uint32_t stamp = load_u32(addr + UINT32_C(4));
    uint32_t limit = load_u16(ctx + UINT32_C(16));
    limit -= load_u16(ctx + UINT32_C(20));
    limit <<= 1;

    if (((now - stamp) & UINT32_C(0x0fffffff)) <= limit)
        return result;

    if ((load_u16(ctx + UINT32_C(4)) & 1u) != 0)
        result = ((cca_entry_fn)r_ip_funcs_p[614])(entry);

    uint8_t flags = *flags_byte;
    if ((flags & 2u) != 0) {
        result = ((cca_value_fn)r_ip_funcs_p[606])(UINT32_C(1));
        *flags_byte = (uint8_t)(*flags_byte | 0x10u);
        return result;
    }

    ctx = p_lld_cca;
    if ((load_u16(ctx + UINT32_C(4)) >> 12) == 4u)
        return ((cca_entry_fn)r_ip_funcs_p[608])(entry);

    *(volatile uint32_t *)(uintptr_t)(addr + UINT32_C(4)) = now;
    *flags_byte = (uint8_t)(flags & 0xf7u);
    return result;
}
