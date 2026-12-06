/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uintptr_t (*map_fn)(uint32_t);
typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);

static volatile uint16_t *halfword_at(uintptr_t base, uint32_t offset)
{
    return (volatile uint16_t *)(base + offset);
}

uint32_t r_lld_per_adv_list_rem(uint32_t index, uint32_t addr_type,
                               uint32_t addr, uint32_t mask)
{
    volatile uint16_t *flags =
        halfword_at((uintptr_t)p_lld_env, UINT32_C(188) + index * 2u);
    uint16_t remaining = (uint16_t)(*flags & ~mask);
    *flags = remaining;
    if (remaining != 0)
        return index;

    uint32_t offset = index * 8u;
    uintptr_t base = ((map_fn)r_plf_funcs_p[47])(0xC00u);
    map_fn map = (map_fn)r_plf_funcs_p[47];
    uint16_t value = *halfword_at(base, offset);

    base = map(0xC00u);
    map = (map_fn)r_plf_funcs_p[47];
    *halfword_at(base, offset) = (uint16_t)(value & 0xFFFEu);

    base = map(0xC00u);
    if ((*halfword_at(base, offset) & 2u) == 0) {
        base = ((map_fn)r_plf_funcs_p[47])(0xC00u);
        void **table = r_plf_funcs_p;
        value = *halfword_at(base, offset);
        base = ((map_fn)table[47])(0xC00u);
        *halfword_at(base, offset) = (uint16_t)(value & 0x7FFFu);
    }

    uint32_t slot = ((lookup_fn)r_ip_funcs_p[152])(addr_type, addr);
    if (slot <= 9u) {
        base = ((map_fn)r_plf_funcs_p[47])(0xC60u);
        offset = slot * 52u;
        map = (map_fn)r_plf_funcs_p[47];
        value = *halfword_at(base, offset);
        base = map(0xC60u);
        *halfword_at(base, offset) = (uint16_t)(value & 0xEFFFu);
        /* Retail returns what is left in a0 here: the last mapped base. */
        return (uint32_t)base;
    }

    return slot;
}
