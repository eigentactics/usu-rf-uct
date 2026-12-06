/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t read_ram_init_para(void *src, void *dst)
{
    uintptr_t in = (uintptr_t)src + 8u;
    uintptr_t end = (uintptr_t)src + 136u;
    uintptr_t out = (uintptr_t)dst;

    if (end >= in) {
        for (unsigned i = 0; i < 32u; ++i) {
            const volatile alias_u32 *word =
                (const volatile alias_u32 *)in;
            volatile uint8_t *bytes = (volatile uint8_t *)out;

            /* Reload before each store because src and dst may overlap. */
            bytes[0] = (uint8_t)*word;
            bytes[1] = (uint8_t)(*word >> 8);
            bytes[2] = (uint8_t)(*word >> 16);
            bytes[3] = (uint8_t)(*word >> 24);

            in += 4u;
            out += 4u;
        }
    }

    return (uint32_t)end;
}
