/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

uint32_t llm_util_flush_list(uint32_t list)
{
    typedef uint32_t (*pop_fn)(uint32_t);
    typedef void (*release_fn)(uint32_t);

    if (list == 0)
        return 0;

    for (;;) {
        uint32_t entry = ((pop_fn)r_modules_funcs_p[16])(list);
        if (entry == 0)
            return entry;

        ((release_fn)r_modules_funcs_p[68])(entry);
    }
}
