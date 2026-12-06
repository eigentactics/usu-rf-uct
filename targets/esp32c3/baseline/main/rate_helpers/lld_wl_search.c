/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uintptr_t (*wl_map_fn)(uint16_t);
typedef uint32_t (*wl_match_fn)(const uint8_t *, const uint8_t *);

uint32_t lld_wl_search(uint32_t address, uint32_t address_type)
{
    _Alignas(8) uint8_t entry_address[6];

    for (uint32_t i = 0; i < 12; ++i) {
        const uint32_t offset = i * 8u;
        uintptr_t base = ((wl_map_fn)r_plf_funcs_p[47])(0x0c00u);
        uint16_t flags = *(const volatile uint16_t *)(base + offset);

        if ((flags & 0x8000u) == 0)
            continue;

        uintptr_t source =
            ((wl_map_fn)r_plf_funcs_p[47])((uint16_t)(0x0c02u + offset));

        /* Keep the external memcpy call even when optimizing. */
        void *(*volatile copy_fn)(void *, const void *, size_t) = memcpy;
        copy_fn(entry_address, (const void *)source, sizeof entry_address);

        base = ((wl_map_fn)r_plf_funcs_p[47])(0x0c00u);
        flags = *(const volatile uint16_t *)(base + offset);

        if (((address_type ^ (flags >> 14)) & 1u) != 0)
            continue;

        if (((wl_match_fn)r_modules_funcs_p[0])(
                entry_address, (const uint8_t *)(uintptr_t)address) != 0)
            return i;
    }

    return 12u;
}
