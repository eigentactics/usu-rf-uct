/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern void *wl_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*wl_map_fn)(uint32_t);
typedef void (*wl_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*wl_lookup_fn)(uint32_t, uint32_t);

static inline void *wl_slot(void **volatile *table, unsigned index)
{
    return ((void *volatile *)*table)[index];
}

static inline wl_map_fn wl_get_mapper(void)
{
    return (wl_map_fn)wl_slot(&r_plf_funcs_p, 188u / 4u);
}

static inline volatile uint16_t *wl_halfword(uint32_t base, uint32_t offset)
{
    return (volatile uint16_t *)(uintptr_t)(base + offset);
}

uint32_t r_lld_white_list_add(uint32_t index, uint32_t address,
                             uint32_t address_type)
{
    if (address_type == 255u) {
        volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x60031000u;
        *reg = *reg & ~0x400u;
        return index;
    }

    uint32_t offset = index << 3;
    uint32_t base = wl_get_mapper()(0x0c00u);
    wl_map_fn map = wl_get_mapper();
    uint16_t control = *wl_halfword(base, offset);
    base = map(0x0c00u);
    *wl_halfword(base, offset) = (uint16_t)(control | 0x8000u);

    uint32_t type_bits = address_type << 14;
    if ((type_bits & 0x003f8000u) != 0u) {
        wl_assert_fn report =
            (wl_assert_fn)wl_slot(&r_plf_funcs_p, 8u / 4u);
        report(0u, "lld.c", 96u);
    }

    base = wl_get_mapper()(0x0c00u);
    control = *wl_halfword(base, offset);
    control = (uint16_t)((control & ~0x4000u) | type_bits);
    base = wl_get_mapper()(0x0c00u);
    map = wl_get_mapper();
    *wl_halfword(base, offset) = control;

    base = map(0x0c00u);
    map = wl_get_mapper();
    control = *wl_halfword(base, offset);
    base = map(0x0c00u);
    map = wl_get_mapper();
    *wl_halfword(base, offset) = (uint16_t)(control | 0x0002u);

    uint32_t dest = map((uint16_t)(offset + 0x0c02u));
    wl_memcpy((void *)(uintptr_t)dest, (const void *)(uintptr_t)address, 6u);

    wl_lookup_fn lookup =
        (wl_lookup_fn)wl_slot(&r_ip_funcs_p, 608u / 4u);
    uint32_t match = lookup(address, address_type);
    if (match > 9u)
        return match;

    base = wl_get_mapper()(0x0c60u);
    offset = match * 52u;
    map = wl_get_mapper();
    control = *wl_halfword(base, offset);
    base = map(0x0c60u);
    *wl_halfword(base, offset) = (uint16_t)(control | 0x2000u);
    return base;
}
