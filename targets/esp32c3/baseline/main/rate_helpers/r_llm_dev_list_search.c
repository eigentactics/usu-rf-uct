/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_modules_funcs_p;

uint32_t r_llm_dev_list_search(uint32_t address, uint32_t address_type)
{
    typedef uint32_t (*address_equal_fn)(const uint8_t *, const uint8_t *);

    for (uint32_t i = 0; i < 12; ++i) {
        const uint8_t *entry = (const uint8_t *)p_llm_env + 36 + 10 * i;

        if ((entry[9] & 1u) == 0 || (uint32_t)entry[8] != address_type)
            continue;

        address_equal_fn address_equal = (address_equal_fn)r_modules_funcs_p[0];
        if (address_equal(entry, (const uint8_t *)(uintptr_t)address) != 0)
            return i;
    }

    return 12;
}
