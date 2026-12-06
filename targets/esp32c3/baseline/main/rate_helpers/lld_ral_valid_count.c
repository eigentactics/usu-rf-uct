/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uintptr_t (*ral_address_fn)(uint32_t);

static uint16_t ral_read_flags(uint32_t offset)
{
    ral_address_fn address = (ral_address_fn)r_plf_funcs_p[47];
    uintptr_t base = address(0x0c60u);

    return *(const volatile uint16_t *)(base + offset);
}

uint32_t lld_ral_valid_count(void)
{
    uint32_t count = 0;

    for (uint32_t offset = 0; offset < 520u; offset += 52u) {
        if ((ral_read_flags(offset) & 0x8000u) != 0u) {
            if ((ral_read_flags(offset) & 0x0020u) != 0u ||
                (ral_read_flags(offset) & 0x0002u) != 0u) {
                ++count;
            }
        }
    }

    return count;
}
