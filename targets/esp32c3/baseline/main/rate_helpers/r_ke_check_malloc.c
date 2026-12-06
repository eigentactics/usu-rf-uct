/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*critical_fn)(void);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static inline uint16_t load_u16(uintptr_t address)
{
    return *(const volatile alias_u16 *)address;
}

static inline uint32_t load_u32(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

uint32_t r_ke_check_malloc(uint32_t size, uint32_t heap)
{
    uint32_t needed = ((size + 3u) & ~UINT32_C(3)) + 4u;
    uintptr_t best = 0;

    if (needed < 12u)
        needed = 12u;

    ((critical_fn)r_osi_funcs_p[5])();

    for (uint32_t i = 0; i < 4u; ++i) {
        uint32_t index = (heap + i) & 3u;
        uintptr_t block = load_u32((uintptr_t)ke_env + 24u + 4u * index);

        if (block == 0)
            ((assert_fn)r_plf_funcs_p[2])(0u, "ke_mem.c", 189u);

        uint32_t split_min = needed + 12u;
        best = 0;

        while (block != 0) {
            if (load_u16(block) != 0xa55au)
                ((assert_fn)r_plf_funcs_p[2])(0u, "ke_mem.c", 194u);

            uint32_t block_size = load_u16(block + 2u);
            if (block_size >= needed &&
                (block_size >= split_min || load_u32(block + 8u) != 0u) &&
                (best == 0 || block_size < load_u16(best + 2u))) {
                best = block;
            }

            block = load_u32(block + 4u);
        }

        if (best != 0) {
            (void)load_u16(best + 2u);
            break;
        }
    }

    ((critical_fn)r_osi_funcs_p[6])();
    return best != 0;
}
