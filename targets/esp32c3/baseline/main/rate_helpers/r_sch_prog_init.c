/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t sch_prog_env[];
extern uint8_t kick_delay[];
extern void **r_plf_funcs_p;

typedef uint32_t (*sch_prog_base_fn)(uint32_t);

uint32_t r_sch_prog_init(uint32_t arg)
{
    uint32_t result = arg - 1u;
    if (result > 1u)
        return result;

    void *(*volatile clear_env)(void *, int, size_t) = memset;
    clear_env(sch_prog_env, 0, 260);

    for (uint32_t offset = 0; offset < 256u; offset += 16u) {
        sch_prog_base_fn get_base = (sch_prog_base_fn)r_plf_funcs_p[47];
        uint32_t src = get_base(0) + offset;

        void **table = r_plf_funcs_p;
        uint16_t value = *(volatile uint16_t *)(uintptr_t)src;
        get_base = (sch_prog_base_fn)table[47];
        result = get_base(0) + offset;

        *(volatile uint16_t *)(uintptr_t)result =
            (uint16_t)((value & 0xffc7u) | 0x0018u);
    }

    kick_delay[0] = 0;
    return result;
}
