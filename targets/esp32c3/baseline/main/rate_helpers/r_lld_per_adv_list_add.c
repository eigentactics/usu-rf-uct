/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void *p_lld_env;

typedef uint32_t (*map_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*find_fn)(uint32_t, uint32_t);

static inline map_fn get_mapper(void)
{
    return (map_fn)r_plf_funcs_p[188 / 4];
}

static inline volatile uint16_t *halfword_at(uint32_t address)
{
    return (volatile uint16_t *)(uintptr_t)address;
}

uint32_t r_lld_per_adv_list_add(uint32_t index, uint32_t address,
                                uint32_t address_type, uint32_t sid)
{
    const uint32_t offset = index << 3;
    const uint32_t type_bits = address_type << 14;
    uint32_t base = get_mapper()(0xc00u);
    map_fn map = get_mapper();
    uint16_t control = *halfword_at(base + offset);

    base = map(0xc00u);
    *halfword_at(base + offset) = (uint16_t)(control | 0x8000u);

    if ((type_bits & 0x003f8000u) != 0u)
        ((assert_fn)r_plf_funcs_p[8 / 4])(0u, "lld.c", 96u);

    base = get_mapper()(0xc00u);
    control = *halfword_at(base + offset);
    map = get_mapper();
    control = (uint16_t)((control & 0xbfffu) | type_bits);
    base = map(0xc00u);
    map = get_mapper();
    *halfword_at(base + offset) = control;

    base = map(0xc00u);
    map = get_mapper();
    control = *halfword_at(base + offset);
    base = map(0xc00u);
    map = get_mapper();
    *halfword_at(base + offset) = (uint16_t)(control | 1u);

    uint32_t destination = map((uint16_t)(0xc02u + offset));
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy((void *)(uintptr_t)destination, (const void *)(uintptr_t)address, 6u);

    uint32_t sid_address = (uint32_t)(uintptr_t)p_lld_env
                         + (index << 1) + 188u;
    volatile uint16_t *sid_mask = halfword_at(sid_address);
    *sid_mask = (uint16_t)(*sid_mask | (UINT32_C(1) << (sid & 31u)));

    uint32_t match = ((find_fn)r_ip_funcs_p[608 / 4])(address, address_type);
    if (match > 9u)
        return match;

    const uint32_t match_offset = match * 52u;
    base = get_mapper()(0xc60u);
    map = get_mapper();
    control = *halfword_at(base + match_offset);
    base = map(0xc60u);
    *halfword_at(base + match_offset) = (uint16_t)(control | 0x1000u);
    return base;
}
