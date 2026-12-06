/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*assert_fn)(int, const char *, int);

uint32_t r_ke_handler_search(uint32_t id, uint32_t table, uint32_t count,
                             uint32_t unused3, uint32_t unused4)
{
    (void)unused3;
    (void)unused4;

    while (count != 0) {
        uint32_t entry = table + (--count << 3);
        uint16_t entry_id = *(const volatile alias_u16 *)(uintptr_t)entry;

        if (entry_id == id || entry_id == UINT16_MAX) {
            const volatile alias_u32 *handler =
                (const volatile alias_u32 *)(uintptr_t)(entry + 4u);

            if (*handler == 0)
                ((assert_fn)r_plf_funcs_p[2])(0, "ke_task.c", 309);

            return *handler;
        }
    }

    return 0;
}
