/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

/* Use a separate C identifier so GCC emits the external memcpy call. */
extern void *ral_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uintptr_t (*em_address_fn)(uint32_t);
typedef uint32_t (*address_compare_fn)(const uint8_t *, uint32_t);

uint32_t r_lld_ral_search(uint32_t address, uint32_t address_type)
{
    _Alignas(8) uint8_t entry_address[6];

    for (uint32_t i = 0; i < 10; ++i) {
        const uint32_t offset = i * 52u;
        uintptr_t base = ((em_address_fn)r_plf_funcs_p[47])(0x0c60u);
        uint16_t flags = *(const volatile uint16_t *)(base + offset);

        if ((flags & 0x8000u) == 0)
            continue;

        uintptr_t source = ((em_address_fn)r_plf_funcs_p[47])(
            (uint16_t)(0x0c78u + offset));
        ral_copy(entry_address, (const void *)source, sizeof entry_address);

        base = ((em_address_fn)r_plf_funcs_p[47])(0x0c60u);
        flags = *(const volatile uint16_t *)(base + offset);

        if (((flags ^ address_type) & 1u) != 0)
            continue;

        if (((address_compare_fn)r_modules_funcs_p[0])(entry_address, address) != 0)
            return i;
    }

    return 10u;
}
