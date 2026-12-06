/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*map_fn)(uint32_t);
typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);

static void *volatile *plf_table(void)
{
    return *(void **volatile *)&r_plf_funcs_p;
}

static map_fn load_mapper(void)
{
    return (map_fn)plf_table()[188u / 4u];
}

static volatile uint16_t *entry_at(uint32_t base, uint32_t offset)
{
    return (volatile uint16_t *)(uintptr_t)(base + offset);
}

uint32_t r_lld_white_list_rem(uint32_t index, uint32_t address,
                             uint32_t address_type)
{
    if (address_type == 255u) {
        volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x60031000u;
        *reg = *reg | 0x400u;
        return index;
    }

    const uint32_t offset = index << 3;
    uint32_t base = load_mapper()(0xc00u);
    map_fn map = load_mapper();
    uint16_t flags = *entry_at(base, offset);

    base = map(0xc00u);
    map = load_mapper();
    *entry_at(base, offset) = (uint16_t)(flags & 0xfffdu);

    base = map(0xc00u);
    if ((*entry_at(base, offset) & 1u) == 0u) {
        base = load_mapper()(0xc00u);
        void *volatile *table = plf_table();
        flags = *entry_at(base, offset);
        map = (map_fn)table[188u / 4u];
        base = map(0xc00u);
        *entry_at(base, offset) = (uint16_t)(flags & 0x7fffu);
    }

    void *volatile *ip_table = *(void **volatile *)&r_ip_funcs_p;
    lookup_fn lookup = (lookup_fn)ip_table[608u / 4u];
    uint32_t match = lookup(address, address_type);
    if (match > 9u)
        return match;

    base = load_mapper()(0xc60u);
    const uint32_t resolving_offset = match * 52u;
    map = load_mapper();
    flags = *entry_at(base, resolving_offset);
    base = map(0xc60u);
    *entry_at(base, resolving_offset) = (uint16_t)(flags & 0xdfffu);
    return base;
}
